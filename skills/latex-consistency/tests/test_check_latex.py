"""Offline tests for check_latex.py. Run from the Skill folder:

    python3 -m unittest discover -s tests -v

Standard library only. The pdflatex cross-check runs only if `pdflatex` is
on PATH (reported as skipped otherwise).
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
EXAMPLES = os.path.join(SKILL, "examples")
PLANTED = os.path.join(EXAMPLES, "planted", "main.tex")
CLEAN = os.path.join(EXAMPLES, "clean", "main.tex")
MISSING = os.path.join(EXAMPLES, "missing-input", "main.tex")
CIT_PLANTED = os.path.join(EXAMPLES, "citations-planted", "main.tex")
CIT_CLEAN = os.path.join(EXAMPLES, "citations-clean", "main.tex")
ALL_PROJECTS = (PLANTED, CLEAN, MISSING, CIT_PLANTED, CIT_CLEAN)
CITATION_RULES = {"undefined-citation", "citation-key-case", "citation-key-space",
                  "duplicate-bib-entry", "unused-bib-entry", "missing-bibliography"}
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import check_latex as cl  # noqa: E402

with open(os.path.join(EXAMPLES, "planted", "expected.json")) as fh:
    EXPECTED = json.load(fh)
with open(os.path.join(EXAMPLES, "citations-planted", "expected.json")) as fh:
    CIT_EXPECTED = json.load(fh)


def tree_digest(folder):
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(folder)):
        for name in sorted(files):
            p = os.path.join(root, name)
            h.update(p.encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def keyset(findings):
    return {(f["rule"], f["file"], f["line"]) for f in findings}


class TestAnswerKeyIsHonest(unittest.TestCase):
    """Every answer-key line must contain the planted text it describes."""

    def test_snippets_are_on_the_stated_lines(self):
        for e in EXPECTED["deterministic"] + EXPECTED["judgement"]:
            with open(os.path.join(EXAMPLES, "planted", e["file"])) as fh:
                line = fh.read().split("\n")[e["line"] - 1]
            self.assertIn(e["snippet"], line, e)


class TestPlantedProject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = cl.check(PLANTED)
        cls.det = [f for f in cls.report["findings"] if f["kind"] == "deterministic"]
        cls.jud = [f for f in cls.report["findings"] if f["kind"] == "judgement"]

    def test_all_planted_deterministic_errors_found_at_correct_file_line(self):
        expected = {(e["rule"], e["file"], e["line"]) for e in EXPECTED["deterministic"]}
        self.assertEqual(expected - keyset(self.det), set(), "missed planted errors")

    def test_no_deterministic_false_positives(self):
        expected = {(e["rule"], e["file"], e["line"]) for e in EXPECTED["deterministic"]}
        self.assertEqual(keyset(self.det) - expected, set(), "unexpected findings")

    def test_each_required_rule_is_exercised(self):
        rules = {f["rule"] for f in self.det}
        for r in ("undefined-label", "duplicate-label", "unused-label", "hard-coded-reference",
                  "mixed-equation-refs", "theorem-counter-shared", "theorem-counter-within"):
            self.assertIn(r, rules)

    def test_duplicate_label_cites_first_definition(self):
        [dup] = [f for f in self.det if f["rule"] == "duplicate-label"]
        self.assertEqual(dup["related"], [{"file": "sections/model.tex", "line": 8}])

    def test_at_least_three_of_four_notation_conflicts_as_judgement_with_both_locations(self):
        found = 0
        for e in EXPECTED["judgement"]:
            rf, rl = e["related"].split(":")
            for f in self.jud:
                if (f["rule"], f["file"], f["line"]) == (e["rule"], e["file"], e["line"]) and \
                        {"file": rf, "line": int(rl)} in f["related"]:
                    found += 1
                    break
        self.assertGreaterEqual(found, 3)
        self.assertEqual(found, 4, "the current version finds all four; a drop is a regression")

    def test_notation_findings_are_labelled_judgement(self):
        for f in self.report["findings"]:
            if f["rule"].startswith("notation-"):
                self.assertEqual(f["kind"], "judgement")
            else:
                self.assertEqual(f["kind"], "deterministic")

    def test_no_unexpected_judgement_findings(self):
        expected = {(e["rule"], e["file"], e["line"]) for e in EXPECTED["judgement"]}
        self.assertEqual(keyset(self.jud) - expected, set())

    def test_traps_in_comments_verbatim_and_citations_are_ignored(self):
        lines = {(f["file"], f["line"]) for f in self.report["findings"]}
        for line in (10, 11, 12, 13, 14, 15):
            self.assertNotIn(("sections/intro.tex", line), lines)
        messages = " ".join(f["message"] for f in self.report["findings"])
        for word in ("eq:missing", "nowhere", "Theorem 4", "Theorem 5", "Lemma 2"):
            self.assertNotIn(word, messages)

    def test_report_never_claims_mathematical_correctness(self):
        md = cl.render_md(self.report)
        self.assertIn("It does not check whether any mathematics is correct", md)
        for phrase in ("is correct.", "proof is valid", "mathematically correct", "no errors"):
            self.assertNotIn(phrase, md.replace(
                "It does not check whether any mathematics is correct", ""))


class TestCitationAnswerKeyIsHonest(unittest.TestCase):
    def test_snippets_are_on_the_stated_lines(self):
        for e in CIT_EXPECTED["deterministic"]:
            with open(os.path.join(EXAMPLES, "citations-planted", e["file"])) as fh:
                line = fh.read().split("\n")[e["line"] - 1]
            self.assertIn(e["snippet"], line, e)


class TestCitationsPlanted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = cl.check(CIT_PLANTED)

    def test_every_planted_citation_error_found_at_correct_file_line(self):
        expected = {(e["rule"], e["file"], e["line"]) for e in CIT_EXPECTED["deterministic"]}
        self.assertEqual(keyset(self.report["findings"]), expected)

    def test_each_citation_rule_is_exercised(self):
        rules = {f["rule"] for f in self.report["findings"]}
        self.assertEqual(rules, CITATION_RULES - {"missing-bibliography"})

    def test_duplicates_cite_the_first_entry(self):
        dups = {(f["file"], f["line"]): f["related"] for f in self.report["findings"]
                if f["rule"] == "duplicate-bib-entry"}
        for e in CIT_EXPECTED["deterministic"]:
            if e["rule"] == "duplicate-bib-entry":
                f, n = e["related"].split(":")
                self.assertEqual(dups[(e["file"], e["line"])], [{"file": f, "line": int(n)}])

    def test_traps_are_not_reported(self):
        text = json.dumps(self.report)
        for ghost in ("ghost2000", "ghost2001", "ghost2002", "ghost2003", "jpc", "example.org"):
            self.assertNotIn(ghost, text)
        self.assertNotIn("hard-coded-reference", {f["rule"] for f in self.report["findings"]})


class TestCitationsClean(unittest.TestCase):
    def test_clean_control_is_silent(self):
        self.assertEqual(cl.check(CIT_CLEAN)["findings"], [])
        self.assertEqual(cl.main([CIT_CLEAN, "--md", os.devnull]), 0)


class TestCitationUnits(unittest.TestCase):
    def _check(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                with open(os.path.join(tmp, name), "w") as fh:
                    fh.write(text)
            return cl.check(os.path.join(tmp, "m.tex"))["findings"]

    def test_parse_bib_skips_strings_comments_and_field_at_signs(self):
        bib = ("% @article{c1, title={x}}\n@string{j = {J}}\n@article{a1,\n note = {x@y.org},\n"
               " title = {{Nested} (1)}\n}\n@comment{@article{c2,}}\n@Book(b1, title = {T (2nd ed.)})\n")
        self.assertEqual(cl.parse_bib(bib), [("a1", 3), ("b1", 8)])

    def test_nocite_star_marks_all_entries_used(self):
        fs = self._check({"m.tex": "\\nocite{*}\n\\bibliography{r}\n",
                          "r.bib": "@misc{a,}\n@misc{b,}\n"})
        self.assertEqual(fs, [])

    def test_thebibliography_items_are_entries(self):
        fs = self._check({"m.tex": "\\cite{a} \\cite{z}\n\\begin{thebibliography}{9}\n"
                                   "\\bibitem{a} A.\n\\bibitem{b} B.\n\\bibitem{a} A again.\n"
                                   "\\end{thebibliography}\n"})
        self.assertEqual(sorted((f["rule"], f["line"]) for f in fs),
                         [("duplicate-bib-entry", 5), ("undefined-citation", 1),
                          ("unused-bib-entry", 4)])

    def test_missing_bib_file_suppresses_undefined_citations(self):
        fs = self._check({"m.tex": "\\cite{a,q}\n\\bibliography{r,gone}\n",
                          "r.bib": "@misc{a,}\n"})
        self.assertEqual([(f["rule"], f["line"]) for f in fs], [("missing-bibliography", 2)])
        self.assertIn("gone", fs[0]["message"])

    def test_missing_input_suppresses_undefined_and_unused_citations(self):
        fs = self._check({"m.tex": "\\cite{q}\n\\input{gone}\n\\bibliography{r}\n",
                          "r.bib": "@misc{a,}\n"})
        self.assertEqual([f["rule"] for f in fs], ["missing-input"])

    def test_biblatex_resources_and_optional_arguments(self):
        fs = self._check({"m.tex": "\\addbibresource{r.bib}\n\\parencite[see][12]{a}"
                                   " \\textcite{b} \\autocite*{c}\n",
                          "r.bib": "@misc{a,}\n@misc{b,}\n"})
        self.assertEqual([(f["rule"], f["message"]) for f in fs],
                         [("undefined-citation", "\\autocite{c} cites a key with no bibliography entry")])

    def test_leading_space_after_comma_is_fine(self):
        fs = self._check({"m.tex": "\\cite{a, b}\n\\bibliography{r}\n",
                          "r.bib": "@misc{a,}\n@misc{b,}\n"})
        self.assertEqual(fs, [])


@unittest.skipUnless(shutil.which("pdflatex") and shutil.which("bibtex"), "pdflatex/bibtex not installed")
class TestCitationsAgreeWithBibtex(unittest.TestCase):
    def _run(self, main):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.dirname(main), tmp, dirs_exist_ok=True)
            run = lambda *c: subprocess.run(c, cwd=tmp, capture_output=True, text=True)
            run("pdflatex", "-interaction=nonstopmode", "main")
            bib = run("bibtex", "main")
            run("pdflatex", "-interaction=nonstopmode", "main")
            run("pdflatex", "-interaction=nonstopmode", "main")
            with open(os.path.join(tmp, "main.log"), errors="replace") as fh:
                log = fh.read()
            return bib.returncode, bib.stdout, log

    def test_bibtex_confirms_the_planted_errors(self):
        _, out, log = self._run(CIT_PLANTED)
        for e in CIT_EXPECTED["deterministic"]:
            if e["bibtex"].startswith(("I didn't", "White space", "Repeated")):
                self.assertIn(e["bibtex"].split(";")[0], out, e)
        self.assertIn("Citation `alpha2019 ' on page 1 undefined", log)
        self.assertNotIn("Epsilon2017' on page", log)  # BibTeX resolves the case variant

    def test_clean_control_has_no_bibtex_or_citation_warnings(self):
        code, out, log = self._run(CIT_CLEAN)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Warning--", out)
        self.assertNotIn("undefined", log)


class TestCleanControl(unittest.TestCase):
    def test_clean_project_is_silent(self):
        report = cl.check(CLEAN)
        self.assertEqual(report["findings"], [])
        self.assertEqual(cl.main([CLEAN, "--md", os.devnull]), 0)


class TestReadOnly(unittest.TestCase):
    def test_source_files_unchanged_after_runs(self):
        before = {p: tree_digest(os.path.dirname(p)) for p in ALL_PROJECTS}
        with tempfile.TemporaryDirectory() as tmp:
            for p in ALL_PROJECTS:
                cl.main([p, "--json", os.path.join(tmp, "r.json"), "--md", os.path.join(tmp, "r.md")])
                subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "check_latex.py"), p],
                               capture_output=True)
        after = {p: tree_digest(os.path.dirname(p)) for p in ALL_PROJECTS}
        self.assertEqual(before, after)

    def test_refuses_to_write_report_into_project(self):
        target = os.path.join(EXAMPLES, "clean", "report.md")
        self.assertEqual(cl.main([CLEAN, "--md", target]), 2)
        self.assertFalse(os.path.exists(target))


class TestMissingInput(unittest.TestCase):
    def test_labels_possibly_in_missing_file_are_not_reported_undefined(self):
        report = cl.check(MISSING)
        rules = [f["rule"] for f in report["findings"]]
        self.assertNotIn("undefined-label", rules)
        self.assertNotIn("unused-label", rules)
        self.assertEqual(rules, ["missing-input"])
        [f] = report["findings"]
        self.assertEqual((f["file"], f["line"]), ("main.tex", 9))
        self.assertIn("lem:aux", f["message"])


class TestUnits(unittest.TestCase):
    def test_comment_stripping_respects_escaped_percent(self):
        self.assertEqual(cl.clean_lines(r"50\% done % comment")[0], r"50\% done ")
        self.assertEqual(cl.clean_lines(r"a\\% comment")[0], "a\\\\")

    def test_verbatim_blocks_keep_line_numbers(self):
        out = cl.clean_lines("a\n\\begin{verbatim}\n\\label{x}\n\\end{verbatim}\nb")
        self.assertEqual(len(out), 5)
        self.assertNotIn("label", "".join(out))
        self.assertEqual(out[4], "b")

    def test_verb_is_ignored(self):
        self.assertNotIn("ref", cl.clean_lines(r"use \verb|\ref{x}| here")[0])

    def test_hard_coded_skips_citations(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "m.tex")
            with open(p, "w") as fh:
                fh.write("\\cite[Theorem 2.1]{a}, Lemma 4 of \\cite{a}, Theorem~5 in \\cite{b}.\n"
                         "See Section 3 and Eq.~(4).\n")
            findings = cl.check(p)["findings"]
        rules = [(f["rule"], f["line"]) for f in findings if f["rule"] == "hard-coded-reference"]
        self.assertEqual(rules, [("hard-coded-reference", 2), ("hard-coded-reference", 2)])
        # The snippet cites works but has no bibliography: reported once, not per key.
        self.assertEqual([f["rule"] for f in findings].count("missing-bibliography"), 1)


@unittest.skipUnless(shutil.which("pdflatex"), "pdflatex not installed")
class TestAgreesWithLatex(unittest.TestCase):
    def _latex_warnings(self, main):
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(2):
                subprocess.run(["pdflatex", "-interaction=nonstopmode", f"-output-directory={tmp}",
                                os.path.basename(main)], cwd=os.path.dirname(main),
                               capture_output=True)
            with open(os.path.join(tmp, "main.log"), errors="replace") as fh:
                return [ln for ln in fh.read().splitlines()
                        if ln.startswith("LaTeX Warning: Reference")
                        or ln.startswith("LaTeX Warning: Label")
                        or ln.startswith("LaTeX Warning: There were")]

    def test_clean_control_compiles_without_reference_warnings(self):
        self.assertEqual(self._latex_warnings(CLEAN), [])

    def test_latex_reports_the_same_undefined_and_duplicate_labels(self):
        warnings = " ".join(self._latex_warnings(PLANTED))
        self.assertIn("Reference `thm:stability'", warnings)
        self.assertIn("Label `eq:model' multiply defined", warnings)



class TestCommittedReports(unittest.TestCase):
    def test_committed_reports_match_a_fresh_run(self):
        for name, main in (("planted", PLANTED), ("clean", CLEAN), ("missing-input", MISSING),
                           ("citations-planted", CIT_PLANTED), ("citations-clean", CIT_CLEAN)):
            report = cl.check(main)
            with open(os.path.join(EXAMPLES, "reports", f"{name}.json")) as fh:
                self.assertEqual(json.load(fh), json.loads(json.dumps(report)), name)
            with open(os.path.join(EXAMPLES, "reports", f"{name}.md")) as fh:
                self.assertEqual(fh.read(), cl.render_md(report), name)



class TestSummaryLine(unittest.TestCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cl.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_findings_to_files_still_print_one_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = os.path.join(tmp, "r.md"), os.path.join(tmp, "r.json")
            code, out, err = self.run_main([PLANTED, "--md", md, "--json", js])
            with open(js) as fh:
                n = len(json.load(fh)["findings"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        [line] = err.strip().splitlines()
        self.assertTrue(line.startswith(f"Check complete: {n} finding(s) ("), line)
        self.assertIn(md, line)
        self.assertIn(js, line)
        self.assertIn("Exit code 1", line)

    def test_clean_project(self):
        code, _, err = self.run_main([CLEAN, "--md", os.devnull])
        self.assertEqual(code, 0)
        self.assertEqual(err.strip(), f"Check complete: 0 finding(s). Markdown: {os.devnull}.")

    def test_report_on_stdout_stays_clean(self):
        code, out, err = self.run_main([CLEAN])
        self.assertNotIn("Check complete", out)
        self.assertIn("Markdown: standard output", err)

if __name__ == "__main__":
    unittest.main()
