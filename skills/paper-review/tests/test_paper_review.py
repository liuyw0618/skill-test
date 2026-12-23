"""Offline tests for the paper-review Skill. Run from the Skill folder:

    python3 -m unittest discover -s tests -v

Standard library only.
"""

import contextlib
import copy
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
EXAMPLES = os.path.join(SKILL, "examples")
PAPER = os.path.join(EXAMPLES, "synthetic-paper", "main.tex")
CONTROL = os.path.join(EXAMPLES, "synthetic-paper-control", "main.tex")
SAMPLE = os.path.join(EXAMPLES, "sample-review")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import check_review as cr  # noqa: E402
import scan_manuscript as sm  # noqa: E402

with open(os.path.join(EXAMPLES, "synthetic-paper", "answer-key.json")) as fh:
    KEY = json.load(fh)
with open(os.path.join(SAMPLE, "review.json")) as fh:
    REVIEW = json.load(fh)


def digest(folder):
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(folder)):
        for name in sorted(files):
            with open(os.path.join(root, name), "rb") as fh:
                h.update(name.encode() + fh.read())
    return h.hexdigest()


class TestAnswerKey(unittest.TestCase):
    def test_snippets_are_on_the_stated_lines(self):
        with open(PAPER) as fh:
            lines = fh.read().split("\n")
        for f in KEY["flaws"]:
            for loc in (f, f.get("related")):
                if loc and loc.get("line"):
                    self.assertIn(loc["snippet"], lines[loc["line"] - 1], f["id"])

    def test_eight_flaws_four_deterministic_five_axes(self):
        self.assertEqual(len(KEY["flaws"]), 8)
        self.assertEqual(sum(f["kind"] == "deterministic" for f in KEY["flaws"]), 4)
        self.assertEqual({f["axis"] for f in KEY["flaws"]}, {"A2", "A3", "A4", "A5", "A6"})


class TestScanner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scan = sm.scan(PAPER)

    def test_planted_deterministic_flaws_found_at_answer_key_locations(self):
        found = {(f["rule"], f["file"], f["line"]) for f in self.scan["findings"]
                 if f["kind"] == "deterministic"}
        expected = {(f["rule"], f["file"], f["line"]) for f in KEY["flaws"]
                    if f["kind"] == "deterministic"}
        self.assertEqual(found, expected)

    def test_strong_claims_are_candidates_not_problems(self):
        cands = [f for f in self.scan["findings"] if f["kind"] == "candidate"]
        self.assertEqual(sorted((f["line"], f["evidence"].split()[0]) for f in cands)[0][0], 93)
        self.assertEqual({f["rule"] for f in cands}, {"strong-claim-wording"})
        self.assertEqual(len(cands), 3)

    def test_quotes_are_verbatim_and_short(self):
        with open(PAPER) as fh:
            lines = fh.read().split("\n")
        for f in self.scan["findings"]:
            if f["line"]:
                self.assertIn(f["evidence"], " ".join(lines[f["line"] - 1].split()))
                self.assertLessEqual(len(f["evidence"].split()), 25)

    def test_control_is_silent(self):
        self.assertEqual(sm.scan(CONTROL)["findings"], [])
        self.assertEqual(sm.main([CONTROL, "--md", os.devnull]), 0)

    def test_number_matching_respects_token_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "m.tex")
            with open(p, "w") as fh:
                fh.write("\\begin{document}\n\\begin{abstract}\nError falls by 42\\% and "
                         "runs 15 times faster; R0 is 1.8.\n\\end{abstract}\n\\section{Results}\n"
                         "The rate is 0.42 per day, 15 times faster, with R0 = 1.8.\n"
                         "Seeds and code are available at the repository.\n\\end{document}\n")
            fs = sm.scan(p)["findings"]
        self.assertEqual([(f["rule"], f["line"]) for f in fs], [("claim-number-not-in-body", 3)])
        self.assertIn("42", fs[0]["message"])

    def test_read_only_and_refuses_to_write_into_manuscript_folder(self):
        before = digest(os.path.dirname(PAPER))
        with tempfile.TemporaryDirectory() as tmp:
            sm.main([PAPER, "--json", os.path.join(tmp, "s.json"), "--md", os.path.join(tmp, "s.md")])
        target = os.path.join(os.path.dirname(PAPER), "scan.md")
        self.assertEqual(sm.main([PAPER, "--md", target]), 2)
        self.assertFalse(os.path.exists(target))
        self.assertEqual(digest(os.path.dirname(PAPER)), before)


class TestSampleReview(unittest.TestCase):
    def test_sample_review_is_valid(self):
        self.assertEqual(cr.validate(REVIEW, PAPER), [])

    def test_sample_review_covers_every_planted_flaw_on_its_axis(self):
        def places(f):
            locs = [f["location"]] + f.get("related", [])
            out = set()
            for l in locs:
                if l.get("scope"):
                    out.add(("scope", l["scope"]))
                elif "lines" in l:
                    out.update(range(l["lines"][0], l["lines"][1] + 1))
                else:
                    out.add(l["line"])
            return out
        for flaw in KEY["flaws"]:
            target = ("scope", flaw["scope"]) if flaw.get("scope") else flaw["line"]
            hits = [f for f in REVIEW["findings"] if target in places(f) and f["axis"] == flaw["axis"]]
            self.assertTrue(hits, flaw["id"])
            self.assertEqual(hits[0]["kind"], flaw["kind"], flaw["id"])

    def test_committed_outputs_match_a_fresh_run(self):
        with open(os.path.join(SAMPLE, "review.md")) as fh:
            self.assertEqual(fh.read(), cr.render_md(REVIEW))
        for name, main in (("scan", PAPER), ("scan-control", CONTROL)):
            report = sm.scan(main)
            with open(os.path.join(SAMPLE, f"{name}.json")) as fh:
                self.assertEqual(json.load(fh), report, name)
            with open(os.path.join(SAMPLE, f"{name}.md")) as fh:
                self.assertEqual(fh.read(), sm.render_md(report), name)

    def test_rendered_review_has_no_outcome_and_keeps_limits(self):
        md = cr.render_md(REVIEW)
        self.assertIn("## Limits", md)
        self.assertIn("no prediction of any editorial decision", md)


class TestCheckerRejects(unittest.TestCase):
    """Each tampered review must fail with the named rule."""

    def fails(self, mutate):
        r = copy.deepcopy(REVIEW)
        mutate(r)
        return cr.validate(r, PAPER)

    def assertRule(self, mutate, rule):
        fs = self.fails(mutate)
        self.assertTrue(any(f.startswith(rule + " ") for f in fs), (rule, fs))

    def f(self, r, fid):
        return next(x for x in r["findings"] if x["id"] == fid)

    def test_fabricated_quote(self):
        self.assertRule(lambda r: self.f(r, "F2").update(evidence="We assume an open population"), "R4")

    def test_quote_too_long(self):
        long = ("Figure~\\ref{fig:error} shows the forecast error by horizon. Averaged over "
                "all horizons, the reduced model lowers the mean absolute error by 31\\% "
                "relative to the full model. Calibration takes 0.8 seconds")
        self.assertRule(lambda r: self.f(r, "F7").update(
            location={"file": "main.tex", "lines": [85, 87]}, evidence=long), "R4")

    def test_quote_on_the_wrong_line(self):
        self.assertRule(lambda r: self.f(r, "F2")["location"].update(line=32), "R4")

    def test_line_that_does_not_exist(self):
        self.assertRule(lambda r: self.f(r, "F2")["location"].update(line=999), "R3")

    def test_judgement_passed_off_as_deterministic(self):
        self.assertRule(lambda r: self.f(r, "F2").update(kind="deterministic",
                                                       rule="claim-number-not-in-body"), "R5")

    def test_scanner_finding_dropped_silently(self):
        def drop(r):
            r["findings"] = [x for x in r["findings"] if x["id"] != "F8"]
            r["revisions"].remove("F8")
            r["axes"]["A6"] = {"status": "no issues found"}
        self.assertRule(drop, "R6")

    def test_scanner_finding_dismissed_with_reason_is_accepted(self):
        def dismiss(r):
            r["findings"] = [x for x in r["findings"] if x["id"] != "F8"]
            r["revisions"].remove("F8")
            r["axes"]["A6"] = {"status": "no issues found", "reason": "Figures read; only F8 "
                               "concerned them and it was dismissed."}
            r["dismissed"] = [{"rule": "float-not-referenced", "file": "main.tex", "line": 81,
                               "reason": "The author says the figure moves to the supplement."}]
        self.assertEqual(self.fails(dismiss), [])

    def test_missing_axis(self):
        self.assertRule(lambda r: r["axes"].pop("A1"), "R1")

    def test_axis_status_contradicts_findings(self):
        self.assertRule(lambda r: r["axes"].update(A5={"status": "no issues found"}), "R1")

    def test_could_not_assess_needs_reason(self):
        def m(r):
            r["axes"]["A1"] = {"status": "could not assess"}
        self.assertRule(m, "R1")

    def test_outcome_and_score_words(self):
        self.assertRule(lambda r: r.update(summary="The paper is likely to be accepted."), "R7")
        self.assertRule(lambda r: r.update(summary="Overall score: 7/10."), "R7")
        self.assertRule(lambda r: r.update(summary="I recommend minor revisions."), "R7")
        self.assertRule(lambda r: r.update(summary="Its chances of acceptance are good."), "R7")

    def test_ordinary_statistical_wording_is_allowed(self):
        self.assertEqual(self.fails(lambda r: self.f(r, "F4").update(
            request="State the probability of infection used for the initial draws and the seeds.")), [])

    def test_new_references(self):
        self.assertRule(lambda r: self.f(r, "F7").update(request="Compare with Smith et al. (2020)."), "R8")
        self.assertRule(lambda r: self.f(r, "F7").update(request="See doi 10.1000/xyz123."), "R8")
        self.assertRule(lambda r: self.f(r, "F7").update(request="See https://example.org/paper."), "R8")
        self.assertRule(lambda r: self.f(r, "F7").update(request="Compare with \\cite{newwork2021}."), "R8")

    def test_citing_the_manuscripts_own_key_is_allowed(self):
        self.assertEqual(self.fails(lambda r: self.f(r, "F7").update(
            request="Compare with the method of \\cite{baseline2019} on the same season.")), [])

    def test_no_rewriting(self):
        self.assertRule(lambda r: self.f(r, "F6").update(request=" ".join(["word"] * 61)), "R9")
        self.assertRule(lambda r: self.f(r, "F6").update(rewrite="Our results suggest ..."), "R9")

    def test_too_many_revisions_or_unknown_id(self):
        self.assertRule(lambda r: r.update(revisions=REVIEW["revisions"] + ["F1"] * 3), "R10")
        self.assertRule(lambda r: r["revisions"].append("F99"), "R10")

    def test_standing_and_coverage_required(self):
        self.assertRule(lambda r: r.pop("standing"), "R11")
        self.assertRule(lambda r: r.pop("coverage"), "R11")

    def test_cli_writes_nothing_when_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = copy.deepcopy(REVIEW)
            bad["summary"] = "Accept."
            rp, md = os.path.join(tmp, "r.json"), os.path.join(tmp, "r.md")
            with open(rp, "w") as fh:
                json.dump(bad, fh)
            self.assertEqual(cr.main([rp, PAPER, "--md", md]), 1)
            self.assertFalse(os.path.exists(md))
            self.assertEqual(cr.main([os.path.join(SAMPLE, "review.json"), PAPER, "--md", md]), 0)
            self.assertTrue(os.path.exists(md))


class TestNewUserMessages(unittest.TestCase):
    """Whole-manuscript findings, coverage lists and the summary line."""

    def validate(self, mutate):
        r = copy.deepcopy(REVIEW)
        mutate(r)
        return cr.validate(r, PAPER)

    def f(self, r, fid):
        return next(x for x in r["findings"] if x["id"] == fid)

    def test_null_line_error_says_how_to_fix_it(self):
        def judgement_about_whole_paper(r):
            self.f(r, "F7")["location"] = {"file": "main.tex", "line": None}
        [msg] = [m for m in self.validate(judgement_about_whole_paper) if m.startswith("R3 F7")]
        self.assertIn('"line": null', msg)            # JSON, not a Python repr
        self.assertNotIn("None", msg)
        self.assertIn('"scope": "manuscript"', msg)
        self.assertIn("no-availability-statement", msg)
        self.assertIn('"lines": [40, 43]', msg)

    def test_other_malformed_locations_name_the_problem(self):
        cases = {"lines": [87, 85], "line": "42"}
        msgs = self.validate(lambda r: self.f(r, "F7").update(
            location={"file": "main.tex", "lines": [87, 85]}))
        self.assertTrue(any("runs backwards" in m for m in msgs), msgs)
        msgs = self.validate(lambda r: self.f(r, "F7").update(
            location={"file": "main.tex", "lines": [20, 40]}))
        self.assertTrue(any("spans 21 lines (max 10)" in m for m in msgs), msgs)
        msgs = self.validate(lambda r: self.f(r, "F2")["location"].update(line="42"))
        self.assertTrue(any("must be a whole number" in m for m in msgs), msgs)
        self.assertTrue(cases)

    def test_manuscript_scope_stays_valid_for_the_absence_rule(self):
        self.assertEqual(cr.validate(copy.deepcopy(REVIEW), PAPER), [])
        self.assertEqual(self.f(REVIEW, "F5")["location"], {"file": "main.tex", "scope": "manuscript"})

    def test_coverage_list_is_accepted_and_rendered_as_text(self):
        def as_list(r):
            r["coverage"]["read"] = ["abstract", "sections 1-5", "bibliography"]
            r["coverage"]["not_read"] = ["figure contents"]
        r = copy.deepcopy(REVIEW)
        as_list(r)
        self.assertEqual(cr.validate(r, PAPER), [])
        md = cr.render_md(r)
        self.assertIn("- Read: abstract; sections 1-5; bibliography", md)
        self.assertIn("- Not read: figure contents", md)
        self.assertNotIn("['", md)

    def test_coverage_list_items_are_checked_like_text(self):
        msgs = self.validate(lambda r: r["coverage"].update(
            read=["all sections", "verdict: accept"]))
        self.assertTrue(any(m.startswith("R7 coverage.read") for m in msgs), msgs)

    def test_empty_coverage_list_is_missing(self):
        msgs = self.validate(lambda r: r["coverage"].update(read=[]))
        self.assertTrue(any("R11 'coverage.read' is missing" in m for m in msgs), msgs)

    def test_sample_review_md_has_no_python_repr(self):
        with open(os.path.join(SAMPLE, "review.md"), encoding="utf-8") as fh:
            md = fh.read()
        self.assertNotIn("['", md)
        self.assertEqual(md, cr.render_md(REVIEW))

    def run_main(self, fn, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fn(argv)
        return code, out.getvalue(), err.getvalue()

    def test_scanner_prints_a_summary_when_reports_go_to_files(self):
        with tempfile.TemporaryDirectory() as d:
            md, js = os.path.join(d, "scan.md"), os.path.join(d, "scan.json")
            code, out, err = self.run_main(sm.main, [PAPER, "--md", md, "--json", js])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        [line] = err.strip().splitlines()
        self.assertTrue(line.startswith("Scan complete: 4 deterministic finding(s), "
                                        "3 candidate(s)"), line)
        self.assertIn(md, line)
        self.assertIn(js, line)
        self.assertIn("Exit code 1", line)

    def test_checker_summary_valid_and_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            md = os.path.join(d, "review.md")
            code, out, _ = self.run_main(cr.main, [os.path.join(SAMPLE, "review.json"), PAPER,
                                                   "--md", md])
            self.assertEqual(code, 0)
            self.assertEqual(out.strip().splitlines()[-1],
                             f"Check complete: review is valid, 8 finding(s). Markdown written to {md}.")
            bad = copy.deepcopy(REVIEW)
            self.f(bad, "F7")["location"] = {"file": "main.tex", "line": None}
            path = os.path.join(d, "bad.json")
            with open(path, "w") as fh:
                json.dump(bad, fh)
            code, out, _ = self.run_main(cr.main, [path, PAPER, "--md", md + "2"])
            self.assertEqual(code, 1)
            self.assertTrue(out.strip().splitlines()[-1].startswith(
                "Check complete: review is INVALID (1 problem(s)"), out)
            self.assertFalse(os.path.exists(md + "2"))

if __name__ == "__main__":
    unittest.main()
