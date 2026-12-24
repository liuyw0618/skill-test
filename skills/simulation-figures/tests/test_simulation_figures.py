"""Offline tests for the simulation-figures Skill and its convergence example.

Run from the Skill folder:

    python3 -m unittest discover -s tests -v

Needs NumPy, Matplotlib, SciPy, h5py and pypdf. The LaTeX compile test runs
only if `pdflatex` is on PATH (it is reported as skipped otherwise).
"""

import contextlib
import io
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

MATLAB_SAVED = {  # saved by MATLAB R2025a from source.csv; see data/PROVENANCE.md
    "matlab_r2025a_v7.mat": ("mat-v7", b"MATLAB 5.0 MAT-file, Platform: PCWIN64",
                             "6a6af609cafcac389762653460a9d74c0404c378ed2c12718e1ac71b8a2658dd"),
    "matlab_r2025a_v73.mat": ("mat-v7.3", b"MATLAB 7.3 MAT-file, Platform: PCWIN64",
                              "6a8ba07263515532e6bb7cb0fdd1d9bec5c1f5fc08e4acbe9f743a99ef715c54"),
}
SOURCES = ["source.csv", "source_v7.mat", "source_v73.mat", "source.npz"] + list(MATLAB_SAVED)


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
                                "source_v73.mat": "mat-v7.3", "source.npz": "npz",
                                "matlab_r2025a_v7.mat": "mat-v7",
                                "matlab_r2025a_v73.mat": "mat-v7.3"})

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
        # np.exp may differ in its last bit between CPUs (NumPy picks AVX-512,
        # AVX2 or baseline code at run time), so allow a few rounding errors
        # of the solution values (order 1), not bit equality. NaN rows must match.
        tol = 4 * np.finfo(float).eps
        np.testing.assert_allclose(cols["error"], np.array([r[3] for r in rows]),
                                   rtol=tol, atol=tol, equal_nan=True)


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


class TestMatlabSavedFixtures(unittest.TestCase):
    """Files saved by MATLAB R2025a itself from source.csv (not written by Python)."""

    def test_fixtures_are_unchanged(self):
        for name, (_, _, digest) in MATLAB_SAVED.items():
            self.assertEqual(load_data.sha256(os.path.join(DATA, name)), digest, name)

    def test_headers_show_matlab_wrote_them(self):
        for name, (_, header, _) in MATLAB_SAVED.items():
            with open(os.path.join(DATA, name), "rb") as fh:
                self.assertTrue(fh.read(116).startswith(header), name)

    def test_every_value_is_bitwise_equal_to_the_csv(self):
        ref, _ = load_data.load_table(os.path.join(DATA, "source.csv"))
        for name in MATLAB_SAVED:
            cols, info = load_data.load_table(os.path.join(DATA, name))
            self.assertEqual(list(cols), list(ref), name)
            self.assertEqual(info["rows"], 24, name)
            for k, want in ref.items():
                got = cols[k]
                if want.dtype.kind == "f":
                    got = got.astype(np.float64)
                    nan = np.isnan(want)
                    np.testing.assert_array_equal(np.isnan(got), nan, err_msg=f"{name}:{k}")
                    np.testing.assert_array_equal(got[~nan].view(np.uint64),
                                                  want[~nan].view(np.uint64),
                                                  err_msg=f"{name}:{k}")
                else:
                    self.assertEqual(got.tolist(), want.tolist(), f"{name}:{k}")

    def test_struct_layout_and_types_are_logged(self):
        for name in MATLAB_SAVED:
            _, info = load_data.load_table(os.path.join(DATA, name))
            self.assertTrue(any("'data': 1-by-1 struct; fields read as columns" in n
                                for n in info["notes"]), name)
            self.assertTrue(any("'data.method': cell array" in n for n in info["notes"]), name)
        _, info = load_data.load_table(os.path.join(DATA, "matlab_r2025a_v7.mat"))
        self.assertIn("'data.n_steps': MATLAB integer class uint16 kept as integer",
                      info["notes"])

    def test_recomputation_is_identical_to_the_csv(self):
        ref = recompute.recompute(os.path.join(DATA, "source.csv"))
        for name in MATLAB_SAVED:
            self.assertEqual(recompute.recompute(os.path.join(DATA, name)), ref, name)

    def test_build_gives_identical_outputs(self):
        # Compared with a CSV build in the same environment: PDF bytes depend on
        # the Matplotlib version, so the committed after/ files are not used here.
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "csv")
            build.build(os.path.join(DATA, "source.csv"), ref)
            for name in MATLAB_SAVED:
                out = os.path.join(tmp, name)
                a = build.build(os.path.join(DATA, name), out)
                self.assertEqual(a["source"]["format"], MATLAB_SAVED[name][0])
                self.assertEqual(a["exclusions"]["n_excluded"], 2)
                for f in ("figure.pdf", "caption.tex", "table_values.json"):
                    with open(os.path.join(out, f), "rb") as x, \
                            open(os.path.join(ref, f), "rb") as y:
                        self.assertEqual(x.read(), y.read(), f"{name}: {f}")
                with open(os.path.join(out, "table.tex")) as x, \
                        open(os.path.join(ref, "table.tex")) as y:
                    got, want = x.read().splitlines(), y.read().splitlines()
                diff = [(g, w) for g, w in zip(got, want) if g != w]
                self.assertEqual(len(got), len(want))
                self.assertEqual(len(diff), 1, diff)
                self.assertTrue(diff[0][0].startswith(f"% Source: {name} (sha256 "), diff)
                self.assertEqual(table_cells(os.path.join(out, "table.tex")),
                                 table_cells(os.path.join(AFTER, "table.tex")), name)

    def test_bad_source_is_an_error_not_an_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "bad.csv")
            with open(src, "w") as fh:
                fh.write("method,h\neuler,0.5\n")
            with self.assertRaisesRegex(load_data.DataError, "missing column 'n_steps'"):
                build.build(src, os.path.join(tmp, "out"))
            self.assertEqual(build.main(["--source", src, "--out", os.path.join(tmp, "o")]), 2)


class TestMatLayoutsTheLoaderRefuses(unittest.TestCase):
    """Layouts the loader does not support must stop with an error, not be guessed."""

    def _v7(self, tmp, **variables):
        from scipy.io import savemat
        path = os.path.join(tmp, "t.mat")
        savemat(path, variables)
        return path

    def test_struct_array_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = np.zeros((1, 2), dtype=[("a", object)])
            s[0, 0]["a"], s[0, 1]["a"] = np.arange(3.0), np.arange(3.0)
            with self.assertRaisesRegex(load_data.DataError, "struct array"):
                load_data.load_table(self._v7(tmp, data=s))

    def test_nested_struct_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._v7(tmp, data={"a": np.arange(3.0), "inner": {"b": np.arange(3.0)}})
            with self.assertRaisesRegex(load_data.DataError, "nested struct"):
                load_data.load_table(path)

    def test_name_clash_between_variable_and_field_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._v7(tmp, a=np.arange(3.0), data={"a": np.arange(3.0)})
            with self.assertRaisesRegex(load_data.DataError, "appears twice"):
                load_data.load_table(path)

    def test_empty_cell_is_read_as_empty_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            cell = np.empty((3, 1), dtype=object)
            cell[0, 0], cell[1, 0], cell[2, 0] = "ok", "", "diverged"
            cols, _ = load_data.load_table(self._v7(tmp, data={"status": cell}))
            self.assertEqual(cols["status"].tolist(), ["ok", "", "diverged"])

    def test_v73_string_object_is_refused(self):
        import h5py
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.mat")
            with h5py.File(path, "w", userblock_size=512) as f:
                ds = f.create_dataset("labels", data=np.zeros((1, 6), dtype=np.uint32))
                ds.attrs["MATLAB_class"] = np.bytes_(b"string")
                ds.attrs["MATLAB_object_decode"] = np.int32(3)
            with open(path, "r+b") as fh:
                fh.write(b"MATLAB 7.3 MAT-file")
            with self.assertRaisesRegex(load_data.DataError, "MATLAB string"):
                load_data.load_table(path)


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

    SPECIAL_WORDING = "Exclude runs with error > 1e3 & is_bad = 1 (top 5% #2, ~x^2) {a} <b> \\"

    def special_note(self):
        rule = {"column": "status", "op": "==", "value": "bad", "stated_by": "user",
                "wording": self.SPECIAL_WORDING}
        _, log = exclusions.apply_rule(self.cols, rule, ["id"])
        return exclusions.caption_note(log, lambda r: r["id"])

    def test_rule_wording_is_escaped_for_latex(self):
        note = self.special_note()
        for raw, escaped in [("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"),
                             (">", r"\textgreater{}"), ("<", r"\textless{}"),
                             ("{a}", r"\{a\}"), ("~", r"\textasciitilde{}"),
                             ("^", r"\textasciicircum{}"), ("\\", r"\textbackslash{}")]:
            self.assertIn(escaped, note, raw)
        unescaped = re.sub(r"\\(?:[&%_#{}]|text\w+\{\})", "", note)
        for ch in "&%_#<>~^":
            self.assertNotIn(ch, unescaped, ch)

    def test_latex_escape_leaves_plain_text_alone(self):
        self.assertEqual(exclusions.latex_escape("status = diverged (RK4)"),
                         "status = diverged (RK4)")

    @unittest.skipUnless(shutil.which("pdflatex"), "pdflatex not installed")
    def test_escaped_note_compiles_and_prints_as_typed(self):
        doc = ("\\documentclass{article}\\usepackage[T1]{fontenc}\\begin{document}\n"
               "\\begin{figure}\\caption{" + self.special_note() + "}\\end{figure}\n"
               "\\end{document}\n")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "note.tex"), "w") as fh:
                fh.write(doc)
            r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                                "note.tex"], cwd=tmp, capture_output=True, text=True,
                               timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout[-2000:])
            if shutil.which("pdftotext"):
                subprocess.run(["pdftotext", "note.pdf", "note.txt"], cwd=tmp, check=True)
                with open(os.path.join(tmp, "note.txt")) as fh:
                    text = " ".join(fh.read().split())
                self.assertIn("error > 1e3 & is_bad = 1 (top 5% #2", text)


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


class TestFreshOutputChecks(unittest.TestCase):
    """New-user acceptance: the checks read freshly generated files, handle
    PowerShell's UTF-16 output, and refuse to pass on files that are missing."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "check-v73")
        with contextlib.redirect_stdout(io.StringIO()):
            cls.build_code = build.main(["--source", os.path.join(DATA, "source_v73.mat"),
                                         "--out", cls.out])
        with contextlib.redirect_stderr(io.StringIO()):
            cls.recompute_code = recompute.main([os.path.join(DATA, "source.npz"), "--out",
                                                 os.path.join(cls.out, "recomputed.json")])
            cls.recompute_new_folder = recompute.main([os.path.join(DATA, "source.npz"), "--out",
                                                       os.path.join(cls.tmp, "new", "r.json")])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def quiet(self, fn, argv):
        with contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            code = fn(argv)
        return code, out.getvalue() + err.getvalue()

    def test_readme_chain_passes_on_fresh_output(self):
        self.assertEqual((self.build_code, self.recompute_code, self.recompute_new_folder),
                         (0, 0, 0))
        code, text = self.quiet(tt.main, ["check", os.path.join(self.out, "table.tex"),
                                          os.path.join(self.out, "table_values.json"),
                                          "--recomputed", os.path.join(self.out, "recomputed.json")])
        self.assertEqual(code, 0, text)
        self.assertIn("independent recomputation", text)
        code, text = self.quiet(audit_pdf.main, [os.path.join(self.out, "figure.pdf"),
                                                 "--width-mm", "88.9", "--min-font", "7"])
        self.assertEqual(code, 0, text)

    def test_missing_outputs_do_not_pass(self):
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty, exist_ok=True)
        code, text = self.quiet(tt.main, ["check", os.path.join(empty, "table.tex"),
                                          os.path.join(empty, "table_values.json")])
        self.assertEqual(code, 2)
        self.assertIn("TABLE CHECK NOT RUN", text)
        self.assertNotIn("PASSED", text)
        code, text = self.quiet(audit_pdf.main, [os.path.join(empty, "figure.pdf")])
        self.assertEqual(code, 2)
        self.assertIn("PDF AUDIT NOT RUN", text)

    def test_utf16_recomputed_json_is_read(self):
        with open(os.path.join(self.out, "recomputed.json"), encoding="utf-8") as fh:
            values = json.load(fh)
        path = os.path.join(self.tmp, "recomputed-utf16.json")
        with open(path, "w", encoding="utf-16") as fh:   # what PowerShell 5 `>` writes
            json.dump(values, fh)
        self.assertEqual(tt.load_json(path), values)
        self.assertEqual(tt.check(os.path.join(self.out, "table.tex"),
                                  os.path.join(self.out, "table_values.json"), path), [])

    def test_unreadable_json_gives_a_clear_error(self):
        path = os.path.join(self.tmp, "bad.json")
        with open(path, "wb") as fh:
            fh.write(b"\xfa\xfb not json")
        with self.assertRaises(ValueError):
            tt.load_json(path)

    def test_readme_checks_read_the_fresh_output_folder(self):
        with open(os.path.join(SKILL, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        run = readme.split("## Run", 1)[1].split("\n## ", 1)[0]
        checks = [l for l in run.splitlines()
                  if "table_tools.py check" in l or "audit_pdf.py" in l]
        self.assertGreaterEqual(len(checks), 4)   # bash and PowerShell
        for line in checks:
            self.assertIn("$OUT", line, line)
            self.assertNotIn("after", line, line)
        self.assertNotIn("/tmp", run)
        self.assertNotIn("> ", "\n".join(l for l in run.splitlines() if "recompute.py" in l))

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
