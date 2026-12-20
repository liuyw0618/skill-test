"""Offline tests for verify_refs.py. Run from the skill folder:

    python3 -m unittest discover -s tests -v

No network access is used: registry responses are replayed from
tests/fixtures/demo-responses.json, which was recorded from a live run.
"""

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import verify_refs as vr  # noqa: E402

DEMO_BIB = os.path.join(SKILL, "examples", "demo.bib")
DEMO_REPORT = os.path.join(SKILL, "examples", "demo-report.md")
DEMO_RESULTS = os.path.join(SKILL, "examples", "demo-results.json")
FIXTURE = os.path.join(HERE, "fixtures", "demo-responses.json")

EXPECTED_STATUS = {
    "he2016resnet": "VERIFIED",
    "hochreiter1997lstm": "MATCHED",
    "wakefield1998": "VERIFIED",
    "shannon1948": "VERIFIED",
    "hinton2015speech": "MISMATCH",
    "shannon1949wrongyear": "MISMATCH",
    "li2021fractional": "DOI_NOT_FOUND",
    "zhang2019adaptive": "NOT_FOUND",
}


def replay_client():
    with open(FIXTURE, encoding="utf-8") as fh:
        return vr.HttpClient("test", replay=json.load(fh)["responses"], pause=0)


class OfflineClient(vr.HttpClient):
    """Simulates having no network at all."""

    def __init__(self):
        super().__init__("test", pause=0)

    def get_json(self, url, accept="application/json"):
        raise vr.NetworkError("simulated: network unreachable")


class TestBibtexParsing(unittest.TestCase):
    def test_demo_file_parses_all_entries(self):
        refs = vr.load_references(DEMO_BIB)
        self.assertEqual([r["id"] for r in refs], list(EXPECTED_STATUS))

    def test_nested_braces_quotes_and_bare_values(self):
        text = ('@comment{ignore me}\n@string{jcp = "J. Comput. Phys."}\n'
                '@article{k1, title = {The {Navier--Stokes} equations}, '
                'author = "M{\\"u}ller, Anna and Smith, Bo", year = 2020}')
        [entry] = vr.parse_bibtex(text)
        self.assertEqual(entry["key"], "k1")
        self.assertEqual(entry["fields"]["title"], "The {Navier--Stokes} equations")
        self.assertEqual(entry["fields"]["year"], "2020")
        ref = vr.bib_to_reference(entry)
        self.assertEqual(ref["authors"], ['M{\\"u}ller, Anna', "Smith, Bo"])
        self.assertEqual(vr.surname(ref["authors"][0]), "muller")

    def test_doi_taken_from_url_field(self):
        [entry] = vr.parse_bibtex("@misc{x, url={https://doi.org/10.1000/abc.1}}")
        self.assertEqual(vr.bib_to_reference(entry)["doi"], "10.1000/abc.1")

    def test_json_input(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump([{"title": "T", "authors": "A, B and C, D", "year": 2001}], fh)
        try:
            [ref] = vr.load_references(fh.name)
        finally:
            os.unlink(fh.name)
        self.assertEqual(ref["id"], "ref1")
        self.assertEqual(ref["authors"], ["A, B", "C, D"])
        self.assertEqual(ref["year"], "2001")

    def test_empty_input_is_an_error(self):
        with tempfile.NamedTemporaryFile("w", suffix=".bib", delete=False) as fh:
            fh.write("no entries here")
        try:
            self.assertEqual(vr.main([fh.name]), 2)
        finally:
            os.unlink(fh.name)


class TestNormalisation(unittest.TestCase):
    def test_clean_doi_forms(self):
        for raw in ["10.1/x", "doi:10.1/x", "https://doi.org/10.1/x",
                    "http://dx.doi.org/10.1/x", " 10.1/x. "]:
            self.assertEqual(vr.clean_doi(raw), "10.1/x")

    def test_title_ignores_case_latex_markup_and_notice_prefix(self):
        self.assertEqual(vr.title_similarity(
            "Long {Short-Term} Memory", "<i>Long</i> short-term memory"), 1.0)
        self.assertEqual(vr.title_similarity(
            "A study", "RETRACTED: A study"), 1.0)

    def test_omitted_subtitle_is_accepted(self):
        ok, _, note = vr.titles_agree(
            "Deep learning for partial differential equations",
            ["Deep learning for partial differential equations: a review of methods"])
        self.assertTrue(ok)
        self.assertIn("subtitle", note)

    def test_different_title_is_rejected(self):
        ok, score, _ = vr.titles_agree("Deep learning", ["Deep belief networks"])
        self.assertFalse(ok)
        self.assertLess(score, vr.TITLE_THRESHOLD)

    def test_surnames(self):
        self.assertEqual(vr.surname("Johannes van der Waals"), "vanderwaals")
        self.assertEqual(vr.surname("van der Waals, J."), "vanderwaals")
        self.assertEqual(vr.surname("Schmidhuber, J{\\\"u}rgen"), "schmidhuber")
        self.assertTrue(vr.surnames_agree("vanderwaals", "waals"))
        self.assertFalse(vr.surnames_agree("hinton", "lecun"))


class TestCompare(unittest.TestCase):
    record = {"title": ["Deep learning"], "author": [
        {"given": "Yann", "family": "LeCun", "sequence": "first"}],
        "issued": {"date-parts": [[2015, 5, 27]]}}

    def ref(self, **kw):
        base = {"id": "x", "title": "Deep learning", "authors": ["LeCun, Yann"],
                "year": "2015", "doi": "", "container": "", "type": ""}
        base.update(kw)
        return base

    def test_agreeing_record(self):
        self.assertEqual(vr.compare(self.ref(), self.record)["problems"], [])

    def test_each_field_disagreement_is_reported(self):
        self.assertEqual(vr.compare(self.ref(year="2016"), self.record)["problems"], ["year"])
        self.assertEqual(vr.compare(self.ref(authors=["Hinton, G."]), self.record)["problems"],
                         ["first_author"])
        self.assertEqual(vr.compare(self.ref(title="Deep belief nets"), self.record)["problems"],
                         ["title"])

    def test_missing_fields_are_noted_not_passed_silently(self):
        cmp_ = vr.compare(self.ref(authors=[], year=""), self.record)
        self.assertEqual(cmp_["problems"], [])
        self.assertEqual(len(cmp_["notes"]), 2)

    def test_flags_from_updated_by(self):
        rec = dict(self.record, **{"updated-by": [
            {"type": "retraction", "DOI": "10.1/r", "updated": {"date-parts": [[2020]]}}]})
        [flag] = vr.record_flags(rec)
        self.assertEqual(flag["flag"], "retracted")
        self.assertEqual(flag["year"], 2020)


class TestDemoReplay(unittest.TestCase):
    """The committed demo must be reproducible from the recorded responses."""

    def setUp(self):
        self.results = vr.verify_all(replay_client(), vr.load_references(DEMO_BIB))
        self.by_id = {r["id"]: r for r in self.results}

    def test_expected_statuses(self):
        self.assertEqual({k: v["status"] for k, v in self.by_id.items()}, EXPECTED_STATUS)

    def test_retraction_is_flagged(self):
        flags = {f["flag"] for f in self.by_id["wakefield1998"]["flags"]}
        self.assertIn("retracted", flags)
        self.assertTrue(vr.needs_attention(self.by_id["wakefield1998"]))

    def test_matched_entry_suggests_the_registry_doi(self):
        self.assertEqual(self.by_id["hochreiter1997lstm"]["suggested_doi"].lower(),
                         "10.1162/neco.1997.9.8.1735")

    def test_mismatch_names_the_fields(self):
        self.assertEqual(self.by_id["hinton2015speech"]["comparison"]["problems"],
                         ["title", "first_author"])
        self.assertEqual(self.by_id["shannon1949wrongyear"]["comparison"]["problems"],
                         ["year"])

    def test_every_verified_entry_cites_evidence(self):
        for r in self.results:
            if r["status"] in ("VERIFIED", "MATCHED", "MISMATCH", "DOI_NOT_FOUND"):
                self.assertTrue(r["evidence"], r["id"])

    def test_committed_report_and_results_are_reproducible(self):
        with open(DEMO_RESULTS, encoding="utf-8") as fh:
            committed = json.load(fh)
        with tempfile.TemporaryDirectory() as tmp:
            md, js = os.path.join(tmp, "r.md"), os.path.join(tmp, "r.json")
            code = vr.main([DEMO_BIB, "--replay", FIXTURE, "--md", md, "--json", js,
                            "--checked-at", committed["checked_at"]])
            self.assertEqual(code, 1)
            with open(md, encoding="utf-8") as a, open(DEMO_REPORT, encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read())
            with open(js, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), committed)


class TestFailSafe(unittest.TestCase):
    def test_no_network_never_yields_verified(self):
        results = vr.verify_all(OfflineClient(), vr.load_references(DEMO_BIB))
        self.assertEqual({r["status"] for r in results}, {"UNCHECKED"})
        for r in results:
            self.assertIn("network", r["reason"])

    def test_entry_without_title_or_doi_is_unchecked(self):
        ref = {"id": "x", "title": "", "authors": ["A, B"], "year": "2000",
               "doi": "", "container": "", "type": ""}
        self.assertEqual(vr.verify_reference(OfflineClient(), ref)["status"], "UNCHECKED")

    def test_all_clear_exit_code_is_zero(self):
        refs = [r for r in vr.load_references(DEMO_BIB) if r["id"] == "he2016resnet"]
        self.assertFalse(any(vr.needs_attention(r) for r in vr.verify_all(replay_client(), refs)))


if __name__ == "__main__":
    unittest.main()
