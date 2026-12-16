"""Standalone WE rails must never be routed to the QW design."""
import importlib
from pathlib import Path
import unittest
from runtime import fieldtemplate

QW = importlib.import_module('vendors.hiwin.qw.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1]


class RailOwnership(unittest.TestCase):
    def test_wer_is_refused_by_checker_and_templates(self):
        packages = ROOT / 'vendors/hiwin/qw/guideway/parametric'
        templates = [fieldtemplate.load(p) for p in packages.iterdir() if p.is_dir()]
        for size in QW.RAILS:
            length = QW.RAILS[size]['standard_lengths'].split('|')[0]
            for accuracy in ('C', 'H', 'P'):
                for option in ('', '+RC'):
                    code = f'WER{size}R{length}{accuracy}{option}'
                    with self.subTest(code=code):
                        with self.assertRaisesRegex(ValueError, 'p.120: a WER rail is made by hiwin.we.guideway'):
                            QW.parse(code)
                        self.assertFalse(any(t.match(code) is not None for t in templates))
                        qwr = code.replace('WER', 'QWR', 1)
                        with self.assertRaisesRegex(ValueError, "p.120: the rail's ordering code is WER; a WER rail is made by hiwin.we.guideway"):
                            QW.parse(qwr)
                        self.assertFalse(any(t.match(qwr) is not None for t in templates))
