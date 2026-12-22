"""Drawing-free Markdown from hand-made proof rows, with no PDF or browser."""
import os, sys, tempfile, unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdfvec = ModuleType('runtime.proof.pdfvec')
pdfvec.page_paths = pdfvec.in_clip = None
with patch.dict(sys.modules, {'runtime.proof.pdfvec': pdfvec}):
    from runtime.proof import public
from runtime.proof.section import Edge


class PublicProof(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.gen = self.root / 'generator'; self.gen.mkdir()
        self.proof = self.root / 'proof'; self.proof.mkdir()
        self.b = dict(code='TEST-20', generator='test.section', generator_version='1.0.0',
                      solidcraft='SolidCraft', inserted_by='generator.insert (design)', spec_rows=[])
        self.props = dict(loops=[[Edge((0, 0), (2, 0)), Edge((2, 0), (0, 1)), Edge((0, 1), (0, 0))]],
                          area=1, Iu=0.1, Iv=0.2, lines=3, arcs=0)

    def write(self, rows=(), indep=(), cmpd=None, notes=(), meta=None):
        def png(svg, path, *args):
            path.write_bytes(b'our image')
            return path
        with patch.object(public.render, 'svg_png', side_effect=png):
            p = public.write(self.gen, self.proof, self.b, self.props, cmpd, rows, indep, notes,
                             meta or {}, 'tools/proof TEST-20 --public')
        self.assertEqual(p, self.gen / 'PROOF-TEST-20.md')
        return p.read_text()

    def test_views_are_committed_without_the_source_picture(self):
        (self.proof / 'source-side.png').write_bytes(b'vendor drawing')
        view = SimpleNamespace(name='side', source='source-side.png', svg=lambda: ('<svg/>', 560, 100))
        with patch.object(public.render, 'svg_png', side_effect=lambda svg, path, *a: (path.write_bytes(b'ours'), path)[1]):
            text = public.write(self.gen, self.proof, self.b, self.props, None, [], [], [], {}, 'cmd', [view]).read_text()
        self.assertIn('shots/proof-test-20-view-side.png', text)
        self.assertEqual(sorted(p.name for p in (self.gen / 'shots').iterdir()), ['proof-test-20-section.png', 'proof-test-20-view-side.png'])
        self.assertTrue(all(p.read_bytes() == b'ours' for p in (self.gen / 'shots').iterdir()))

    def test_dimensions_formatting_escaping_and_unknown(self):
        text = self.write(rows=[dict(item='width|depth', tier=1, printed=2, drawing=9, ours=2.125,
                                     tol=0.125, note='a|b'),
                                dict(item='drawn', tier=2, printed='approximate', drawing=1.25, ours=1, tol=0.1),
                                dict(item='unknown', tier=3, ours=None)])
        self.assertIn('| width\\|depth | 1 | 2 | 9 | 2.125 | +0.125 | 0.125 | match | a\\|b |', text)
        self.assertIn('| drawn | 2 | approximate | 1.25 | 1 | -0.250 | 0.1 | **OUTSIDE** | - |', text)
        self.assertIn('| unknown | 3 | - | - | - |  | - |  | - |', text)
        self.assertIn('**Verdict.** NOT all matching: drawn. Listed differences and gaps: 0.', text)

    def test_independent_statuses_and_conflict_verdict(self):
        rows = [dict(item=name, published=100, ours=ours, tol_pct=1, **extra)
                for name, ours, extra in [('ok', 101, {}), ('low', 98, {}),
                                         ('declared', 103, dict(conflict='tables|disagree')),
                                         ('stale', 100, dict(conflict='old declaration'))]]
        text = self.write(indep=rows)
        self.assertIn('| ok | 100 | 101 | +1.00 % | ±1 % | match | - |', text)
        self.assertIn('| low | 100 | 98 | -2.00 % | ±1 % | **OUTSIDE** |', text)
        self.assertIn('**CONFLICT** |  SOURCE CONFLICT: tables\\|disagree |', text)
        self.assertIn('**STALE CONFLICT**', text)
        self.assertIn('NOT all matching: low; stale.', text)
        self.assertIn('shown, not counted as matching): declared.', text)

    def test_rounding_verdict_and_large_numbers(self):
        text = self.write(indep=[dict(item='moment', published=100000, ours=100500,
                                     tol_pct=1, rounding=100)])
        self.assertIn('| moment | 100000 | 100500 | +0.50 % | ±1 % | match, beyond the printed rounding ±100 |', text)
        self.assertIn('Everything checked is within its stated tolerance.', text)
        self.assertIn('moment (+0.50 %, printed to +-100).', text)
        text = self.write(indep=[dict(item='area', published=100, ours=100.5, tol_pct=1, rounding=0.5)])
        self.assertIn('Everything checked matches within its stated tolerance.', text)
        self.assertNotIn('beyond the printed rounding', text)

    def test_spec_failures_and_declared_conflicts(self):
        self.b['spec_rows'] = [(True, 'width', 2, 2, 0.1, 'S1'),
                               (False, 'depth|height', 2, 3, 0.1, 'S2'),
                               ('CONFLICT', 'area', 10, 12, 0.1, 'S3')]
        text = self.write()
        self.assertIn('NOT all matching: depth|height.', text)
        self.assertIn('(1 of 2 pass, 1 declared source conflicts)', text)
        self.assertIn('| FAIL | depth\\|height | 2 | 3 | 0.1 | S2 |', text)
        self.assertIn('| CONFLICT | area |', text)

    def test_declared_gaps_are_visible_and_excluded_from_matches(self):
        self.b['spec_rows'] = [(True, 'width', 2, 2, .1, 'S1'),
                               ('GAP', 'mass', 13, 16.206339, '', 'S1')]
        text = self.write(indep=[dict(item='Mass, g', published=13, ours=16.206339,
                                    tol_pct=1, gap='reliefs omitted; expected heavier')])
        self.assertIn('**GAP**', text)
        self.assertIn('DECLARED GAP: reliefs omitted; expected heavier', text)
        self.assertIn('(1 of 1 pass, 1 declared gaps)', text)
        self.assertIn('Declared gaps (shown, not counted as matching)', text)
        self.assertNotIn('NOT all matching', text)
        self.assertNotIn('CONFLICT', text)

    def test_outline_threshold_and_summary(self):
        cmpd = dict(samples=10, max_kept=0.1, max=1, p95_kept=0.08, mean_kept=0.025,
                    reverse_max=0.2, stroke_mm=0.2, excluded=[[0, 0, 1]])
        text = self.write(cmpd=cmpd, notes=['Listed gap'])
        self.assertIn('Everything checked matches', text)
        self.assertIn('Catalog lines not modeled: max 0.100 mm', text)
        self.assertIn('1. Listed gap', text)
        self.assertIn('NOT all matching: outline distance 0.201 mm from ours to source exceeds tolerance 0.200 mm.', self.write(cmpd=dict(cmpd, reverse_max=0.201)))

    def test_source_and_picture_replacement(self):
        self.b['shots'] = ['shot-front.png', 'missing.png']
        (self.proof / 'shot-front.png').write_bytes(b'front')
        text = self.write(meta={'source_html': 'Catalogue &amp; table, page 4 (<a href="https://example.com/table.pdf">PDF</a>)'})
        self.assertIn('Source: Catalogue & table, page 4: https://example.com/table.pdf.', text)
        self.assertNotIn('<a ', text)
        self.assertIn('![proof-test-20-section.png](shots/proof-test-20-section.png)', text)
        shots = self.gen / 'shots'
        self.assertEqual((shots / 'proof-test-20-front.png').read_bytes(), b'front')
        (shots / 'proof-other-section.png').write_bytes(b'other')
        self.b['shots'] = []
        self.write()
        self.assertFalse((shots / 'proof-test-20-front.png').exists())
        self.assertTrue((shots / 'proof-other-section.png').exists())

    def test_missing_build_field_reports_key(self):
        del self.b['generator']
        with self.assertRaisesRegex(KeyError, 'generator'):
            self.write()


if __name__ == '__main__':
    unittest.main()
