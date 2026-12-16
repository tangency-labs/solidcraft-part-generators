"""Verdicts use directional evidence, with synthetic strokes and no catalog PDF."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtime.proof import compare, page, public, section

ROOT = Path(__file__).resolve().parents[1]


class VerdictTest(unittest.TestCase):
    def test_synthetic_strokes(self):
        corners = [(0, 0), (10, 0), (10, 10), (0, 10)]
        loop = [section.Edge(a, b) for a, b in zip(corners, corners[1:] + corners[:1])]
        segments = [('l', [a, b]) for a, b in zip(corners, corners[1:] + corners[:1])]
        cmpd = compare.outline_distance(
            dict(segments=segments + [('l', [(30, 0), (30, 10)])], stroke_mm=.29),
            dict(loops=[loop]))
        self.assertTrue(compare.outline_ok(cmpd))
        self.assertGreater(cmpd['max_kept'], 15)
        self.assertAlmostEqual(cmpd['reverse_max'], 0)

    def test_verdicts_in_both_formats(self):
        cases = [
            ('match', .1, .1, {}, [], [], False, ''),
            ('extra lines', .277, 15, {}, [], [], False, 'Catalog lines not modeled: max 15.000'),
            ('borrowed', 5, 21, dict(borrowed_drawing=dict(
                vendor='HIWIN', drawn='W35', requested='W21', page=130)),
             [], [], False, 'HIWIN prints the W35 drawing for W21; the overlay is not to scale'),
            ('borrowed spec failure', 5, 21, dict(borrowed_drawing=dict(
                vendor='HIWIN', drawn='W35', requested='W21', page=130)),
             [[False, 'mounting width', '', '', '', '']], [], True, 'mounting width'),
            ('outline', .4, 21, {}, [], [], True, 'outline distance 0.400'),
            ('spec', .1, 15, {}, [[False, 'mounting width', '', '', '', '']], [],
             True, 'mounting width'),
            ('conflict', .1, 15, {}, [['CONFLICT', 'printed area', '', '', '', '']], [],
             False, 'Declared source conflicts'),
            ('independent conflict', .1, 15, {}, [], [
                dict(item='area', published=100, ours=120, tol_pct=1, conflict='printed totals disagree')],
             False, 'Declared source conflicts'),
            ('schematic', 5, 21, dict(schematic=True), [], [], False, 'information only'),
        ]
        for label, ours, source, meta, spec, independent, failed, expected in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory(dir=ROOT / '.lane') as tmp:
                out = Path(tmp)
                build = dict(code='SYNTHETIC', generator='test.proof', generator_version='0.1.0',
                             solidcraft='test', inserted_by='test', spec_rows=spec)
                props = dict(loops=[], area=1, Iu=1, Iv=1, Zu=1, Zv=1, lines=0, arcs=0, centroid=(0, 0))
                cmpd = dict(reverse_max=ours, max_kept=source, stroke_mm=.29, samples=10)
                html = page.write(out, build, props, None, cmpd, [], independent, [], meta, None, []).read_text()
                with patch.object(public, 'section_png', return_value=out / 'section.png'):
                    md = public.write(out, out, build, props, cmpd, [], independent, [], meta, 'tools/proof SYNTHETIC').read_text()
                for content in (html, md):
                    self.assertEqual('NOT all matching' in content, failed)
                    self.assertIn(expected, content)
                    self.assertIn(f'Ours to source: max {ours:.3f}', content)

    def test_borrowing_does_not_hide_spec_failure(self):
        meta = dict(borrowed_drawing=dict(vendor='HIWIN', drawn='W35', requested='W21', page=130))
        self.assertEqual(compare.outline_failure(dict(reverse_max=10, stroke_mm=.29), meta), '')
        self.assertFalse(compare.outline_ok(dict(reverse_max=.3, stroke_mm=.29)))

    def test_finished_qw_evidence(self):
        import json
        from runtime.registry import Generator
        hook = Generator(ROOT / 'vendors/hiwin/qw/guideway').module('proof')
        for code, borrowed in [('QWH27CA2R460Z0P', False),
                               ('QWH35CA2R760ZBSP', True),
                               ('QWW21CC2R380ZAUP', True)]:
            path = ROOT / '.codex-ref' / code / 'proof.json'
            if not path.exists():
                continue  # Local finished builds are intentionally not committed.
            with self.subTest(code=code):
                evidence = json.loads(path.read_text())
                meta = hook.drawing(code)
                self.assertEqual(bool(meta.get('borrowed_drawing')), borrowed)
                self.assertEqual(compare.outline_failure(evidence['compare'], meta), '')
