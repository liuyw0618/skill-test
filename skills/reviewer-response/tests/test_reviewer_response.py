"""Offline tests for the reviewer-response Skill. Run from the Skill folder:

    python3 -m unittest discover -s tests -v

Standard library only.
"""

import copy
import difflib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
EXAMPLES = os.path.join(SKILL, "examples")
REV = os.path.join(EXAMPLES, "synthetic-revision")
OUTPUT = os.path.join(EXAMPLES, "output")
REVIEWS = os.path.join(REV, "reviews.txt")
CHANGES = os.path.join(REV, "changes.json")
DIFF = os.path.join(REV, "revision.diff")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import build_response as br  # noqa: E402
import check_response as cr  # noqa: E402
import split_points as sp  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


REVIEWS_TEXT = read(REVIEWS)
CHANGES_DATA = json.loads(read(CHANGES))
DIFF_TEXT = read(DIFF)


def digest(folder):
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(folder)):
        for name in sorted(files):
            with open(os.path.join(root, name), "rb") as fh:
                h.update(name.encode() + fh.read())
    return h.hexdigest()


def letter(changes=None, diff=DIFF_TEXT):
    return br.render_letter(br.build(REVIEWS, changes or CHANGES_DATA, diff))


def section(text, pid):
    m = re.search(rf"^### {re.escape(pid)}\n(.*?)(?=^##|\Z)", text, re.S | re.M)
    return m.group(1)


def replace_response(text, pid, new_response):
    body = section(text, pid)
    head, _ = body.split("**Response.**", 1)
    return text.replace(body, head + "**Response.**\n\n" + new_response + "\n\n", 1)


def check(text, diff=DIFF_TEXT, changes=None):
    return cr.check(text, REVIEWS_TEXT, changes or CHANGES_DATA, diff)


def rules(result):
    return sorted({v["rule"] for v in result["violations"]})


class TestSyntheticInputs(unittest.TestCase):
    def test_inputs_are_labelled_synthetic(self):
        for name in ("reviews.txt", "original.tex", "revised.tex"):
            self.assertIn("SYNTHETIC", read(os.path.join(REV, name)).split("\n")[0], name)
        self.assertIn("SYNTHETIC", CHANGES_DATA["description"])

    def test_diff_is_the_diff_of_the_two_versions(self):
        a = read(os.path.join(REV, "original.tex")).split("\n")
        b = read(os.path.join(REV, "revised.tex")).split("\n")
        fresh = "\n".join(difflib.unified_diff(a, b, "original.tex", "revised.tex", n=2,
                                               lineterm="")) + "\n"
        self.assertEqual(fresh, DIFF_TEXT)

    def test_seeds_were_not_added_in_the_revision(self):
        # The change log claims R2.2 was done at lines 64-65; the planted error is
        # that the revised text there is unchanged.
        a = read(os.path.join(REV, "original.tex")).split("\n")
        b = read(os.path.join(REV, "revised.tex")).split("\n")
        self.assertIn(b[63], a)
        self.assertIn(b[64], a)
        self.assertNotIn("seed", (b[63] + b[64]).lower())


class TestSplitPoints(unittest.TestCase):
    def test_eleven_points_all_text_covered(self):
        r = sp.split(REVIEWS_TEXT)
        self.assertEqual([p["id"] for p in r["points"]],
                         ["R1.0", "R1.1", "R1.2", "R1.3", "R1.4",
                          "R2.0", "R2.1", "R2.2", "R2.3", "R2.4", "R2.5"])
        self.assertEqual(r["uncovered_lines"], [])
        self.assertEqual(r["duplicate_ids"], [])

    def test_point_lines(self):
        r = {p["id"]: p["source"]["lines"] for p in sp.split(REVIEWS_TEXT)["points"]}
        self.assertEqual(r["R1.1"], [10, 12])
        self.assertEqual(r["R2.5"], [41, 41])

    def test_duplicate_number_is_reported(self):
        text = "Reviewer 1\n1. First point.\n1. Same number again.\n"
        self.assertEqual(sp.split(text)["duplicate_ids"], ["R1.1"])


class TestBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = br.build(REVIEWS, CHANGES_DATA, DIFF_TEXT)
        cls.rows = {r["id"]: r for r in cls.result["rows"]}
        cls.letter = br.render_letter(cls.result)

    def test_states(self):
        self.assertEqual({k: r["state"] for k, r in self.rows.items()}, {
            "R1.0": "noted", "R1.1": "made", "R1.2": "made", "R1.3": "planned",
            "R1.4": "not confirmed", "R2.0": "noted", "R2.1": "no decision",
            "R2.2": "not in diff", "R2.3": "partly made", "R2.4": "declined", "R2.5": "made"})

    def test_only_confirmed_changes_in_the_diff_are_written_as_made(self):
        for pid in ("R1.3", "R1.4", "R2.1", "R2.2"):
            body = section(self.letter, pid)
            response = body.split("**Response.**", 1)[1]
            self.assertTrue(response.strip().startswith("[AUTHOR INPUT NEEDED:"), pid)
            self.assertNotIn("*Location:*", response, pid)
            outside = cr.PLACEHOLDER_RE.sub("", response)
            self.assertNotRegex(outside, cr.CLAIM_RE, pid)

    def test_made_changes_use_the_authors_words_and_location(self):
        for pid in ("R1.1", "R1.2", "R2.5"):
            d = CHANGES_DATA["decisions"][pid]
            body = section(self.letter, pid)
            self.assertIn(d["what"], body)
            self.assertIn("*Location:* " + br.loc_text(d["location"]), body)

    def test_partial_change_states_what_was_not_done(self):
        body = section(self.letter, "R2.3")
        self.assertIn("*Not changed:* " + CHANGES_DATA["decisions"]["R2.3"]["not_done"], body)

    def test_decline_uses_the_authors_reason_only(self):
        body = section(self.letter, "R2.4")
        self.assertIn(CHANGES_DATA["decisions"]["R2.4"]["reason"], body)
        self.assertNotIn("*Location:*", body)

    def test_literature_request_gets_no_references(self):
        body = section(self.letter, "R2.1").split("**Response.**", 1)[1]
        self.assertIn("this Skill suggests none", body)
        self.assertNotRegex(body, cr.DOI_URL_RE)
        self.assertNotRegex(body, cr.AUTHOR_YEAR_RE)
        self.assertNotRegex(body, cr.CITE_RE)

    def test_claim_outside_the_diff_is_flagged(self):
        self.assertEqual(self.rows["R2.2"]["diff"], "NOT in diff")
        self.assertIn("diff changes none of those lines", section(self.letter, "R2.2"))

    def test_unmentioned_change_is_listed(self):
        self.assertEqual(self.result["unmentioned_hunks"],
                         [{"file": "revised.tex", "lines": [99, 101]}])

    def test_without_diff_nothing_is_checked_against_the_manuscript(self):
        r = br.build(REVIEWS, CHANGES_DATA, None)
        rows = {x["id"]: x for x in r["rows"]}
        self.assertEqual(rows["R2.2"]["state"], "made")
        self.assertEqual(rows["R2.2"]["diff"], "not checked (no diff)")
        self.assertIn("not checked against the manuscript",
                      br.render_consistency(br.consistency(r)))

    def test_incomplete_entries_become_placeholders(self):
        ch = copy.deepcopy(CHANGES_DATA)
        ch["decisions"]["R2.4"] = {"status": "declined"}
        ch["decisions"]["R1.1"] = {"status": "done", "confirmed": True, "what": "Changed it."}
        ch["decisions"]["R1.2"] = {"status": "finished"}
        del ch["decisions"]["R2.3"]["not_done"]
        rows = {r["id"]: r for r in br.build(REVIEWS, ch, DIFF_TEXT)["rows"]}
        self.assertEqual(rows["R2.4"]["open"], "decline without reason")
        self.assertEqual(rows["R1.1"]["open"], "incomplete entry")
        self.assertEqual(rows["R1.2"]["open"], "unknown status")
        self.assertEqual(rows["R2.3"]["open"], "partial without reason")

    def test_no_generated_numbers_or_references(self):
        # Every number in the letter is in the reviews or the change log.
        source = REVIEWS_TEXT + json.dumps(CHANGES_DATA)
        for n in cr.numbers(cr.PLACEHOLDER_RE.sub("", self.letter)):
            self.assertIn(n, cr.numbers(source), n)


class TestCli(unittest.TestCase):
    def run_build(self, out, *extra):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return br.main([REVIEWS, CHANGES, "--out", out, *extra])

    def test_exit_3_with_open_items_and_inputs_untouched(self):
        before = digest(REV)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_build(d, "--diff", DIFF), 3)
            self.assertEqual(sorted(os.listdir(d)), ["consistency.json", "consistency.md",
                                                     "letter.md", "matrix.md", "points.json"])
        self.assertEqual(digest(REV), before)

    def test_exit_0_when_every_point_is_settled(self):
        ch = copy.deepcopy(CHANGES_DATA)
        ch["decisions"]["R1.3"] = {"status": "declined", "reason": "Out of scope here."}
        ch["decisions"]["R1.4"]["confirmed"] = True
        ch["decisions"]["R2.1"] = {"status": "noted", "reply": "Reply."}
        ch["decisions"]["R2.2"] = {"status": "declined", "reason": "Reason."}
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "changes.json")
            with open(path, "w") as fh:
                json.dump(ch, fh)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                code = br.main([REVIEWS, path, "--out", os.path.join(d, "out"), "--diff", DIFF])
            self.assertEqual(code, 0)

    def test_refuses_to_write_next_to_inputs(self):
        with redirect_stdout(io.StringIO()), redirect_stdout(io.StringIO()):
            import contextlib
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(br.main([REVIEWS, CHANGES, "--out", REV]), 2)

    def test_committed_outputs_match_a_fresh_run(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_build(d, "--diff", DIFF)
            for name in os.listdir(d):
                self.assertEqual(read(os.path.join(d, name)), read(os.path.join(OUTPUT, name)),
                                 name)

    def test_checker_cli_exit_codes(self):
        out = os.path.join(OUTPUT, "letter.md")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cr.main([out, REVIEWS, CHANGES, "--diff", DIFF]), 3)
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "letter.md")
            with open(bad, "w") as fh:
                fh.write(read(out).replace("### R2.0", "### R2.9"))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cr.main([bad, REVIEWS, CHANGES, "--diff", DIFF]), 1)


class TestCheckerAcceptsTheDraft(unittest.TestCase):
    def test_generated_letter_is_valid_with_four_open_items(self):
        r = check(letter())
        self.assertTrue(r["valid"], r["violations"])
        self.assertEqual(r["open_items"], 4)

    def test_author_edits_in_allowed_places_are_valid(self):
        t = replace_response(letter(), "R1.1", section(letter(), "R1.1").split(
            "**Response.**", 1)[1].strip() + "\n\nWe have also clarified this in the text.")
        r = check(t)
        self.assertTrue(r["valid"], r["violations"])


class TestCheckerCatchesTampering(unittest.TestCase):
    def assertRule(self, text, rule, diff=DIFF_TEXT):
        r = check(text, diff)
        self.assertFalse(r["valid"])
        self.assertIn(rule, rules(r), r["violations"])

    def test_planned_comparison_written_as_done(self):
        self.assertRule(replace_response(letter(), "R1.3",
                        "We added a comparison with the moment-closure method."), "C2")

    def test_unconfirmed_change_written_in_the_authors_words(self):
        what = CHANGES_DATA["decisions"]["R1.4"]["what"]
        self.assertRule(replace_response(letter(), "R1.4", what), "C2")

    def test_location_line_for_unconfirmed_change(self):
        self.assertRule(replace_response(letter(), "R1.4",
                        "See below.\n\n*Location:* revised.tex, line 16."), "C2")

    def test_wrong_location_for_confirmed_change(self):
        self.assertRule(letter().replace("*Location:* revised.tex, line 52.",
                                         "*Location:* revised.tex, line 50."), "C2")

    def test_claim_outside_the_diff_written_as_made(self):
        d = CHANGES_DATA["decisions"]["R2.2"]
        self.assertRule(replace_response(letter(), "R2.2",
                        d["what"] + "\n\n*Location:* revised.tex, lines 64-65."), "C2")

    def test_letter_built_without_diff_fails_when_checked_with_it(self):
        t = letter(diff=None)
        self.assertTrue(check(t, diff=None)["valid"])
        self.assertRule(t, "C2")

    def test_invented_number(self):
        body = section(letter(), "R2.5").split("**Response.**", 1)[1].strip()
        self.assertRule(replace_response(letter(), "R2.5",
                        body + "\n\nThe error now changes by at most 0.7 points."), "C3")

    def test_invented_experiment(self):
        self.assertRule(replace_response(letter(), "R2.4",
                        "We reran the study with 10,000 runs."), "C2")

    def test_doi_and_url(self):
        self.assertRule(replace_response(letter(), "R2.1",
                        "See 10.1000/xyz123 and https://example.org/paper."), "C4")

    def test_author_year_citation(self):
        self.assertRule(replace_response(letter(), "R2.1",
                        "Related work is reviewed by Smith et al. (2021)."), "C4")

    def test_new_cite_command(self):
        self.assertRule(replace_response(letter(), "R2.1",
                        "We now discuss \\citet{smith2021}."), "C4")

    def test_dropped_point(self):
        t = letter()
        self.assertRule(t.replace("### R2.0\n" + section(t, "R2.0"), ""), "C1")

    def test_duplicated_point(self):
        t = letter()
        block = "### R1.2\n" + section(t, "R1.2")
        self.assertRule(t.replace(block, block + block), "C1")

    def test_reworded_reviewer_quote(self):
        self.assertRule(letter().replace("seems small", "is fine"), "C1")

    def test_flattery_and_repeated_thanks(self):
        body = section(letter(), "R2.5").split("**Response.**", 1)[1].strip()
        t = replace_response(letter(), "R2.5",
                             "We thank the reviewer for this insightful comment.\n\n" + body)
        r = check(t)
        msgs = " ".join(v["message"] for v in r["violations"] if v["rule"] == "C5")
        self.assertIn("insightful", msgs)
        self.assertIn("'thank' appears 2 times", msgs)


TEMPLATE = os.path.join(EXAMPLES, "changes-template.json")
EDITOR_REVIEWS = """Comments from the Associate Editor:
Both referees ask for a clearer abstract; please address this.

Editor
1. Shorten the title.

Reviewer 1
1. The abstract overstates the result.
"""


class TestEditorText(unittest.TestCase):
    def test_editor_and_associate_editor_are_points(self):
        r = sp.split(EDITOR_REVIEWS)
        self.assertEqual([p["id"] for p in r["points"]], ["AE.0", "E.1", "R1.1"])
        self.assertEqual(r["points"][0]["reviewer"], "AE")
        self.assertEqual(r["preamble_lines"], [])
        self.assertEqual(r["uncovered_lines"], [])

    def test_heading_forms(self):
        for line in ["Editor", "Editor:", "Editor's comments", "Handling Editor",
                     "Editor-in-Chief", "Comments from the Editor", "EDITOR"]:
            self.assertEqual(sp.heading(line), "E", line)
        for line in ["Associate Editor", "AE:", "Associate editor's comments",
                     "Comments from the Associate Editor:"]:
            self.assertEqual(sp.heading(line), "AE", line)
        for line in ["The editor asked for this.", "Editorial note", "Reviewer"]:
            self.assertIsNone(sp.heading(line), line)

    def test_letter_has_editor_sections_and_checker_accepts_them(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "reviews.txt")
            with open(path, "w") as fh:
                fh.write(EDITOR_REVIEWS)
            ch = {"decisions": {"AE.0": {"status": "noted", "reply": "See R1.1."},
                                "E.1": {"status": "declined", "reason": "The title is short."},
                                "R1.1": {"status": "noted", "reply": "We disagree."}}}
            text = br.render_letter(br.build(path, ch, ""))
        self.assertIn("## Associate Editor\n\n### AE.0", text)
        self.assertIn("## Editor\n\n### E.1", text)
        r = cr.check(text, EDITOR_REVIEWS, ch, "")
        self.assertTrue(r["valid"], r["violations"])
        self.assertEqual((r["open_items"], r["unverified_claims"]), (0, []))

    def test_unlabelled_text_before_reviewer_1_is_reported_loudly(self):
        text = "Dear authors, please shorten the paper.\nThe editor.\n\nReviewer 1\n1. Point.\n"
        r = sp.split(text)
        self.assertEqual(r["preamble_lines"], [1, 2])
        warning = sp.preamble_warning(r, text)
        self.assertIn("WARNING: 2 line(s)", warning)
        self.assertIn("Dear authors, please shorten", warning)
        self.assertIn('"Editor"', warning)
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "reviews.txt")
            with open(path, "w") as fh:
                fh.write(text)
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(err):
                sp.main([path])
            self.assertIn("1 preamble", out.getvalue().replace("2 preamble", "1 preamble"))
        self.assertIn("WARNING", err.getvalue())

    def test_consistency_report_lists_the_preamble(self):
        c = br.consistency(br.build(REVIEWS, CHANGES_DATA, DIFF_TEXT))
        self.assertEqual(c["preamble_lines"], [1, 2, 3])
        self.assertIn("Text before the first heading (not answered)", br.render_consistency(c))


class TestNoDiffMarksClaimsUnverified(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = br.build(REVIEWS, CHANGES_DATA, None)
        cls.rows = {r["id"]: r for r in cls.result["rows"]}
        cls.letter = br.render_letter(cls.result)

    def test_banner_at_the_top_names_every_unverified_point(self):
        head = self.letter.split("## Reviewer 1")[0]
        self.assertIn("**UNVERIFIED DRAFT - NOT READY TO SEND.**", head)
        for pid in ("R1.1", "R1.2", "R2.2", "R2.3", "R2.5"):
            self.assertIn(pid, head)
        self.assertLess(head.index("UNVERIFIED"), head.index(br.OPENING))

    def test_each_claim_is_marked_inline_before_the_authors_words(self):
        for pid in ("R1.1", "R1.2", "R2.2", "R2.3", "R2.5"):
            body = section(self.letter, pid).split("**Response.**", 1)[1]
            self.assertTrue(body.strip().startswith("[AUTHOR INPUT NEEDED: UNVERIFIED"), pid)
            what = CHANGES_DATA["decisions"][pid]["what"]
            self.assertLess(body.index("UNVERIFIED"), body.index(what), pid)
            self.assertIn(br.UNVERIFIED_OPEN, self.rows[pid]["open"])
        for pid in ("R1.0", "R2.4"):
            self.assertNotIn("UNVERIFIED", section(self.letter, pid))

    def test_unverified_claims_are_open_items_and_exit_3(self):
        c = br.consistency(self.result)
        self.assertEqual(c["unverified_claims"], ["R1.1", "R1.2", "R2.2", "R2.3", "R2.5"])
        self.assertEqual(len(c["open_items"]), 3 + 5)  # R1.3, R1.4, R2.1 + unverified
        with tempfile.TemporaryDirectory() as d:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
                code = br.main([REVIEWS, CHANGES, "--out", d])
            self.assertEqual(code, 3)
        self.assertIn("5 UNVERIFIED: no diff", err.getvalue())

    def test_checker_without_diff_reports_unverified_claims(self):
        r = cr.check(self.letter, REVIEWS_TEXT, CHANGES_DATA, None)
        self.assertTrue(r["valid"], r["violations"])
        self.assertEqual(r["unverified_claims"], ["R1.1", "R1.2", "R2.2", "R2.3", "R2.5"])
        self.assertEqual(r["open_items"], 1 + 5 + 3)  # banner + inline marks + R1.3, R1.4, R2.1
        self.assertIn("UNVERIFIED: no --diff given", cr.render(r))

    def test_removing_the_marks_by_hand_still_is_not_ready(self):
        stripped = re.sub(r"^.*UNVERIFIED.*$", "", self.letter, flags=re.M)
        r = cr.check(stripped, REVIEWS_TEXT, CHANGES_DATA, None)
        self.assertEqual(len(r["unverified_claims"]), 5)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "letter.md")
            with open(path, "w") as fh:
                fh.write(stripped)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cr.main([path, REVIEWS, CHANGES]), 3)

    def test_with_diff_there_is_no_banner(self):
        self.assertNotIn("UNVERIFIED", letter())


class TestChangesTemplate(unittest.TestCase):
    def test_committed_template_matches_a_fresh_one(self):
        fresh = sp.changes_template(sp.split(REVIEWS_TEXT, "reviews.txt"))
        self.assertEqual(json.loads(read(TEMPLATE)), fresh)

    def test_template_has_every_point_and_a_field_guide(self):
        t = json.loads(read(TEMPLATE))
        self.assertEqual(list(t["decisions"]), [p["id"] for p in sp.split(REVIEWS_TEXT)["points"]])
        for key in ("status", "confirmed", "location", "what", "not_done", "reason", "reply"):
            self.assertIn(key, t["_field_guide"])

    def test_unfilled_template_builds_with_every_point_open(self):
        t = json.loads(read(TEMPLATE))
        rows = br.build(REVIEWS, t, DIFF_TEXT)["rows"]
        self.assertEqual({r["state"] for r in rows}, {"no decision"})
        self.assertNotIn("UNVERIFIED", br.render_letter(br.build(REVIEWS, t, None)))

    def test_cli_writes_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "new-folder", "changes.json")   # folder created
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(sp.main([REVIEWS, "--changes-template", path]), 0)
                self.assertEqual(sp.main([REVIEWS, "--changes-template", path]), 2)
            self.assertEqual(json.loads(read(path)), json.loads(read(TEMPLATE)))


class TestSummaryLines(unittest.TestCase):
    def test_checker_prints_one_summary_line(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cr.main([os.path.join(OUTPUT, "letter.md"), REVIEWS, CHANGES, "--diff", DIFF])
        self.assertEqual(code, 3)
        last = out.getvalue().strip().splitlines()[-1]
        self.assertEqual(last, "Check complete: 11 points, 0 rule violation(s), 4 open item(s), "
                               "0 unverified claim(s). Exit code 3 = valid, but NOT ready to send.")

    def test_checker_json_keeps_stdout_parseable(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            cr.main([os.path.join(OUTPUT, "letter.md"), REVIEWS, CHANGES, "--diff", DIFF, "--json"])
        self.assertEqual(json.loads(out.getvalue())["open_items"], 4)
        self.assertTrue(err.getvalue().startswith("Check complete: 11 points"))

    def test_builder_prints_one_summary_line_to_stderr(self):
        with tempfile.TemporaryDirectory() as d:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
                br.main([REVIEWS, CHANGES, "--out", d, "--diff", DIFF])
        last = err.getvalue().strip().splitlines()[-1]
        self.assertTrue(last.startswith("Build complete: 11 points, 4 open item(s)."), last)
        self.assertIn("Exit code 3", last)


if __name__ == "__main__":
    unittest.main()
