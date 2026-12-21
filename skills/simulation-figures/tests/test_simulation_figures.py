"""Offline tests for the simulation-figures Skill and its convergence example.

Run from the Skill folder:

    python3 -m unittest discover -s tests -v

Needs NumPy, Matplotlib, SciPy, h5py and pypdf. The LaTeX compile test runs
only if `pdflatex` is on PATH (it is reported as skipped otherwise).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
EXAMPLE = os.path.join(SKILL, "examples", "convergence")
DATA = os.path.join(EXAMPLE, "data")
AFTER = os.path.join(EXAMPLE, "after")
BEFORE = os.path.join(EXAMPLE, "before")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, EXAMPLE)

import audit_pdf  # noqa: E402
import build  # noqa: E402
import exclusions  # noqa: E402
import generate_source_data  # noqa: E402
import load_data  # noqa: E402
import recompute  # noqa: E402
import table_tools as tt  # noqa: E402

SOURCES = ["source.csv", "source_v7.mat", "source_v73.mat", "source.npz"]


def table_cells(path):
    with open(path, encoding="utf-8") as fh:
        return tt.parse_booktabs_body(fh.read())


class TestLoaders(unittest.TestCase):
    def test_all_formats_load_identical_columns(self):
        ref, _ = load_data.load_table(os.path.join(DATA, "source.csv"))
        for name in SOURCES[1:]:
            cols, info = load_data.load_table(os.path.join(DATA, name))
            self.assertEqual(sorted(cols), sorted(ref), name)
            for k in ref:
                if ref[k].dtype.kind == "f":
                    np.testing.assert_array_equal(cols[k].astype(float), ref[k], err_msg=f"{name}:{k}")
                else:
                    self.assertEqual(cols[k].tolist(), ref[k].tolist(), f"{name}:{k}")

    def test_format_detection(self):
        fmts = {n: load_data.load_table(os.path.join(DATA, n))[1]["format"] for n in SOURCES}
        self.assertEqual(fmts, {"source.csv": "csv", "source_v7.mat": "mat-v7",
                                "source_v73.mat": "mat-v7.3", "source.npz": "npz"})

    def test_empty_csv_fields_are_kept_as_nan_and_logged(self):
        cols, info = load_data.load_table(os.path.join(DATA, "source.csv"))
        self.assertEqual(int(np.isnan(cols["error"]).sum()), 2)
        self.assertTrue(any("empty field" in n for n in info["notes"]))

    def test_unsupported_type_is_an_error(self):
        with self.assertRaises(load_data.DataError):
            load_data.load_table("results.xlsx")

    def test_source_data_is_what_the_generator_computes(self):
        rows = generate_source_data.build()
        cols, _ = load_data.load_table(os.path.join(DATA, "source.csv"))
        self.assertEqual(cols["method"].tolist(), [r[0] for r in rows])
        np.testing.assert_array_equal(cols["error"], np.array([r[3] for r in rows]))


class TestTableIsRecomputedFromSource(unittest.TestCase):
    """Every table number must equal an independent recomputation from the data."""

    def test_table_numbers_match_independent_recomputation_for_every_format(self):
        cells = table_cells(os.path.join(AFTER, "table.tex"))
        with open(os.path.join(AFTER, "table_values.json")) as fh:
            rules = {c["key"]: c["rule"] for c in json.load(fh)["cells"] if c["rule"]}
        cols = ["runs_used", "runs_excluded", "order", "error_finest"]
        for name in SOURCES:
            values = recompute.recompute(os.path.join(DATA, name))
            for row, method in zip(cells, recompute.METHODS):
                for text, col in zip(row[1:], cols):
                    key = f"{method}/{col}"
                    self.assertEqual(text, tt.format_value(values[key], rules[key]),
                                     f"{name}: {key}")

    def test_checker_passes_with_recomputation(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in SOURCES:
                rc = os.path.join(tmp, "rc.json")
                with open(rc, "w") as fh:
                    json.dump(recompute.recompute(os.path.join(DATA, name)), fh)
                self.assertEqual(tt.check(os.path.join(AFTER, "table.tex"),
                                          os.path.join(AFTER, "table_values.json"), rc), [])

    def test_expected_values(self):
        v = recompute.recompute(os.path.join(DATA, "source.csv"))
        self.assertEqual([v[f"{m}/runs_excluded"] for m in recompute.METHODS], [0, 1, 1])
        self.assertAlmostEqual(v["euler/order"], 0.97, delta=0.005)
        self.assertAlmostEqual(v["heun/order"], 1.86, delta=0.005)
        self.assertAlmostEqual(v["rk4/order"], 3.83, delta=0.005)


class TestHandTypedValuesFail(unittest.TestCase):
    def _check_modified(self, transform):
        with tempfile.TemporaryDirectory() as tmp:
            tex = os.path.join(tmp, "table.tex")
            with open(os.path.join(AFTER, "table.tex")) as fh:
                src = fh.read()
            with open(tex, "w") as fh:
                fh.write(transform(src))
            return tt.check(tex, os.path.join(AFTER, "table_values.json"))

    def test_edited_number_fails(self):
        failures = self._check_modified(lambda s: s.replace("1.86", "1.90"))
        self.assertTrue(any("heun/order" in f for f in failures), failures)

    def test_edited_exponent_fails(self):
        failures = self._check_modified(lambda s: s.replace("10^{-8}", "10^{-9}"))
        self.assertTrue(any("rk4/error_finest" in f for f in failures), failures)

    def test_added_row_fails(self):
        failures = self._check_modified(
            lambda s: s.replace("\\bottomrule", "Extra & 1 & 0 & 2.00 & $1.00\\times10^{-3}$ \\\\\n\\bottomrule"))
        self.assertTrue(failures)

    def test_value_record_inconsistent_with_its_text_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(AFTER, "table_values.json")) as fh:
                data = json.load(fh)
            for c in data["cells"]:
                if c["key"] == "euler/order":
                    c["value"] = 1.234
            vals = os.path.join(tmp, "v.json")
            with open(vals, "w") as fh:
                json.dump(data, fh)
            failures = tt.check(os.path.join(AFTER, "table.tex"), vals)
        self.assertTrue(any("euler/order" in f for f in failures), failures)


class TestFormatting(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(tt.format_value(0.00027936, "sci:3"), "$2.79\\times10^{-4}$")
        self.assertEqual(tt.format_value(1.8564, "fixed:2"), "1.86")
        self.assertEqual(tt.format_value(7.0, "int"), "7")
        with self.assertRaises(ValueError):
            tt.format_value(7.5, "int")


class TestExclusions(unittest.TestCase):
    cols = {"id": np.array(["a", "b", "c"]), "status": np.array(["ok", "bad", "ok"])}

    def test_no_rule_excludes_nothing(self):
        keep, log = exclusions.apply_rule(self.cols, None, ["id"])
        self.assertTrue(keep.all())
        self.assertEqual(log["n_excluded"], 0)

    def test_rule_must_be_stated_by_user(self):
        with self.assertRaises(ValueError):
            exclusions.apply_rule(self.cols, {"column": "status", "op": "==", "value": "bad",
                                              "stated_by": "assistant", "wording": "x"}, ["id"])
        with self.assertRaises(ValueError):
            exclusions.apply_rule(self.cols, {"column": "status", "op": "==", "value": "bad",
                                              "stated_by": "user"}, ["id"])

    def test_excluded_rows_are_listed_and_noted(self):
        rule = {"column": "status", "op": "==", "value": "bad", "stated_by": "user",
                "wording": "Drop bad runs"}
        keep, log = exclusions.apply_rule(self.cols, rule, ["id"])
        self.assertEqual(keep.tolist(), [True, False, True])
        self.assertEqual(log["excluded"], [{"id": "b", "status": "bad"}])
        note = exclusions.caption_note(log, lambda r: r["id"])
        self.assertIn("Drop bad runs", note)
        self.assertIn("One run was excluded", note)


class TestBuildOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.audits = {}
        for name in SOURCES:
            out = os.path.join(cls.tmp, name)
            cls.audits[name] = build.build(os.path.join(DATA, name), out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_every_format_gives_the_committed_table(self):
        committed = table_cells(os.path.join(AFTER, "table.tex"))
        for name in SOURCES:
            self.assertEqual(table_cells(os.path.join(self.tmp, name, "table.tex")), committed, name)

    def test_figure_measurements(self):
        for name, a in self.audits.items():
            f = a["figure"]
            self.assertTrue(f["width_ok"], name)
            self.assertAlmostEqual(f["measured_width_mm"], 88.9, delta=0.5)
            self.assertGreaterEqual(f["measured_min_font_pt"], 7.0 - 1e-6)
            self.assertTrue(all(x["embedded"] for x in f["fonts"]))
            self.assertNotIn("Type3", {x["subtype"] for x in f["fonts"]})

    def test_exclusions_are_logged_and_in_the_caption(self):
        a = self.audits["source.csv"]
        self.assertEqual(a["exclusions"]["n_excluded"], 2)
        self.assertEqual(sorted((e["method"], e["n_steps"]) for e in a["exclusions"]["excluded"]),
                         [("heun", 4.0), ("rk4", 4.0)])
        self.assertEqual(a["axes"]["points_not_plotted"], 2)
        with open(os.path.join(self.tmp, "source.csv", "caption.tex")) as fh:
            caption = fh.read()
        self.assertEqual(caption.count("Exclude runs whose solver diverged"), 2)

    def test_audit_records_rounding_axes_and_source(self):
        a = self.audits["source_v73.mat"]
        self.assertEqual(set(a["rounding"]), {"runs_used", "runs_excluded", "order", "error_finest"})
        self.assertEqual(a["axes"]["x"]["limits"], [0.001, 1.0])
        self.assertEqual(a["axes"]["y"]["limits"], [1e-08, 100.0])
        self.assertEqual(a["source"]["format"], "mat-v7.3")
        self.assertEqual(a["table"]["self_check_failures"], [])

    def test_build_is_deterministic(self):
        out = os.path.join(self.tmp, "again")
        build.build(os.path.join(DATA, "source.csv"), out)
        for f in ("figure.pdf", "table.tex", "caption.tex", "table_values.json"):
            with open(os.path.join(out, f), "rb") as a, \
                    open(os.path.join(self.tmp, "source.csv", f), "rb") as b:
                self.assertEqual(a.read(), b.read(), f)

    def test_committed_audit_matches_a_fresh_build(self):
        with open(os.path.join(AFTER, "audit.json")) as fh:
            committed = json.load(fh)
        fresh = self.audits["source.csv"]
        for k in ("exclusions", "rounding", "axes", "caption_note"):
            self.assertEqual(json.loads(json.dumps(fresh[k])), committed[k], k)
        self.assertEqual(fresh["figure"]["measured_width_mm"], committed["figure"]["measured_width_mm"])
        self.assertEqual(fresh["figure"]["measured_min_font_pt"],
                         committed["figure"]["measured_min_font_pt"])


class TestBeforeSample(unittest.TestCase):
    def test_before_figure_measurements(self):
        a = audit_pdf.audit(os.path.join(BEFORE, "figure.pdf"))
        self.assertAlmostEqual(a["width_mm"], 162.56, delta=0.01)
        self.assertLess(a["min_font_pt"] * 88.9 / a["width_mm"], 7.0)
        self.assertIn("Type3", {f["subtype"] for f in a["fonts"]})

    def test_before_table_is_a_raw_dump(self):
        with open(os.path.join(BEFORE, "table.tex")) as fh:
            tex = fh.read()
        self.assertIn("\\hline", tex)
        self.assertNotIn("\\toprule", tex)
        self.assertEqual(len(re.findall(r"\\\\$", tex, re.M)), 25)


@unittest.skipUnless(shutil.which("pdflatex"), "pdflatex not installed")
class TestLatexCompile(unittest.TestCase):
    def test_preview_compiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                                f"-output-directory={tmp}", "preview.tex"],
                               cwd=EXAMPLE, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout[-2000:])
            with open(os.path.join(tmp, "preview.log"), errors="replace") as fh:
                log = fh.read()
            self.assertNotIn("Overfull", log)


if __name__ == "__main__":
    unittest.main()
