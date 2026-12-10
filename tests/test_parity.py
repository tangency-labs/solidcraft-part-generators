"""Reader parity without SolidCraft: generated codes and synthetic reader replies."""
from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import patch

from runtime import parity
from runtime.registry import Generator
from runtime.parity_codes import misumi_hfs_extrusion as maker

ROOT = Path(__file__).resolve().parent.parent


class Codes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gen = Generator(ROOT / "vendors/misumi/hfs/extrusion")

    def test_valid_and_invalid(self):
        for code, kind in maker.codes(self.gen, 2):
            if kind == "valid":
                with self.subTest(code=code):
                    self.gen.parse(code)
            elif kind.startswith("invalid"):
                with self.subTest(code=code):
                    with self.assertRaises(ValueError):
                        self.gen.parse(code)

    def test_counts_and_determinism(self):
        codes = maker.codes(self.gen, 2)
        self.assertEqual(codes, maker.codes(self.gen, 2))
        self.assertEqual(len(codes), len({c for c, _ in codes}))
        self.assertEqual(Counter(k.split(":")[0] for _, k in codes),
                         {'valid': 1026, 'invalid': 4072, 'candidate': 15601})
        self.assertEqual(len(maker.codes(self.gen, 0)), 20283)
        self.assertNotEqual(codes, maker.codes(self.gen, 2, seed=7))
        self.assertEqual(maker.codes(self.gen, 2, seed=7),
                         maker.codes(self.gen, 2, seed=7))

    def test_negative_n(self):
        with self.assertRaises(ValueError):
            maker.codes(self.gen, -1)


class Comparison(unittest.TestCase):
    def result(self, **kwargs):
        r = parity.Result("example", "candidate", **kwargs)
        parity.compare(r)
        return r

    def reply(self):
        return {"configuration": "2020", "parameters": {"length": 500, "fixed": "0"},
                "properties": {"material": "aluminium"}}

    def test_agree_with_numeric_normalisation_and_aliases(self):
        py = self.reply()
        rhai = {"row": "2020", "params": {"length": "500 mm", "fixed": False},
                "properties": {"material": "aluminium"}}
        r = self.result(rhai=rhai, py=py)
        self.assertEqual(r.verdict, "agree")
        self.assertEqual(r.detail, [])

    def test_differing_and_missing_values(self):
        for field, key in (("parameters", "length"), ("properties", "material")):
            for missing in (False, True):
                rhai = self.reply()
                if missing:
                    del rhai[field][key]
                else:
                    rhai[field][key] = "different"
                r = self.result(rhai=rhai, py=self.reply())
                self.assertEqual(r.verdict, "params-differ")
                self.assertTrue(any(field + "." + key in d for d in r.detail))
        for key in ("configuration", "parameters", "properties"):
            rhai = self.reply()
            del rhai[key]
            self.assertEqual(self.result(rhai=rhai, py=self.reply()).verdict, "params-differ")
        rhai = self.reply()
        rhai["configuration"] = "4040"
        self.assertEqual(self.result(rhai=rhai, py=self.reply()).verdict, "params-differ")
        rhai = self.reply()
        rhai["parameters"]["extra"] = 1
        self.assertEqual(self.result(rhai=rhai, py=self.reply()).verdict, "params-differ")

    def test_accept_refuse_splits(self):
        for kwargs, verdict in (
            ({"rhai": self.reply(), "py_msg": "invalid"}, "rhai-accepts-python-refuses"),
            ({"py": self.reply(), "rhai_msg": "invalid"}, "python-accepts-rhai-refuses"),
        ):
            r = self.result(**kwargs)
            self.assertEqual(r.verdict, verdict)
            self.assertIn(r.verdict, parity.BAD)

    def test_refusals_and_failures(self):
        for rh, py, verdict in (
            ("invalid", "invalid", "both-refuse"),
            ("invalid", "unsupported", "both-refuse-text-differs"),
            ("generator script: broken", "invalid", "reader-failed"),
            ("Syntax error", "invalid", "reader-failed"),
            ("reader execution failed: no reply", "invalid", "reader-failed"),
            ("invalid", "CRASH RuntimeError: broken", "reader-failed"),
            (None, None, "both-refuse"),
        ):
            with self.subTest(rhai=rh, python=py):
                r = self.result(rhai_msg=rh, py_msg=py)
                self.assertEqual(r.verdict, verdict)
                self.assertEqual(r.verdict in parity.BAD, verdict == "reader-failed")

    def test_template_refusal(self):
        message = "`" + parity.model.NO_MATCH + "`: no matching template"
        r = self.result(rhai_msg=message, py_msg="malformed code")
        self.assertEqual(r.verdict, "both-refuse")

    def test_malformed_reply_is_a_failure(self):
        with patch.object(parity.model, "_run", return_value=([42], None)):
            reply, message = parity._parse_batch(ROOT, ["bad"])["bad"]
        self.assertEqual(self.result(rhai=reply, rhai_msg=message, py_msg="invalid").verdict,
                         "reader-failed")

    def test_failed_batch_is_a_failure_even_if_python_refuses(self):
        with patch.object(parity.model, "_run", return_value=(None, "process died")):
            reply, message = parity._parse_batch(ROOT, ["bad"])["bad"]
        self.assertEqual(self.result(rhai=reply, rhai_msg=message, py_msg="invalid").verdict,
                         "reader-failed")

    def test_run_and_report_without_solidcraft(self):
        gen = Generator(ROOT / "vendors/misumi/hfs/extrusion")
        with patch.object(parity, "rhai_side", return_value={}) as rhai:
            with self.assertRaisesRegex(ValueError, "no codes"):
                parity.run(gen, only="nonexistent-kind")
            rhai.assert_not_called()
        r = self.result(rhai=self.reply(), py=self.reply())
        report = parity.report(gen, [r], "test")
        self.assertIn("| agree | 1 |", report)
        self.assertIn("1 boundary/alteration probes", report)


if __name__ == "__main__":
    unittest.main()
