"""Proof HTML without PDF libraries, images or a browser."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
with patch.dict(sys.modules, {
    "pypdf": types.SimpleNamespace(PdfReader=None),
    "pypdf.generic": types.SimpleNamespace(ContentStream=None),
    "pypdfium2": types.ModuleType("pypdfium2"),
    "PIL": types.ModuleType("PIL"),
}):
    from runtime.proof import page


class ProofPage(unittest.TestCase):
    def write(self, rows=(), indep=(), spec=(), notes=(), cmpd=None, meta=None):
        b = dict(code='A<&"', generator="example", generator_version="1", solidcraft="v<1",
                 inserted_by="reader (details)", spec_rows=spec)
        props = dict(area=12, Iu=3, Iv=4, Zu=5, Zv=6, lines=4, arcs=0, centroid=(0, 0))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            result = page.write(out, b, props, None, cmpd, list(rows), list(indep), list(notes), meta or {}, None, [])
            self.assertEqual(result, out / "index.html")
            return result.read_text()

    def test_a_schematic_drawing_is_informational(self):
        cmpd = dict(samples=10, max=2.0, max_kept=2.0, p95_kept=1.0, mean_kept=0.5, excluded=[], reverse_max=1.0, worst=[], stroke_mm=0.3)
        drw = dict(stroke_mm=0.3, pt_per_mm=1.0, scale_x_vs_y=1.0, segments=[], all_paths_mm=[], clip_mm=[(0, 0), (1, 1)])
        b = dict(code="A", generator="example", generator_version="1", solidcraft="v1", inserted_by="reader", spec_rows=[])
        props = dict(area=12, Iu=3, Iv=4, Zu=5, Zv=6, lines=4, arcs=0, centroid=(0, 0), loops=[])
        with tempfile.TemporaryDirectory() as folder:
            for meta, word in (({"schematic": True}, "schematic"), ({}, "exceeds tolerance")):
                with self.subTest(meta=meta):
                    out = Path(folder) / ("s" if meta else "n"); out.mkdir()
                    text = page.write(out, b, props, None, cmpd, [], [], [], meta, None, []).read_text()
                    self.assertIn(word, text)

    def test_a_swapped_axis_raster_is_placed_in_its_own_frame_and_mapped(self):
        render, sec = page.render, page.sec   # the modules page itself holds
        sq = [(0, 0), (2, 0), (2, 1), (0, 1)]
        loop = [sec.Edge(sq[i], sq[(i + 1) % 4]) for i in range(4)]
        props = dict(area=2, Iu=3, Iv=4, Zu=5, Zv=6, lines=4, arcs=0, centroid=(1, .5), loops=[loop])
        b = dict(code="A", generator="example", generator_version="1", solidcraft="v1", inserted_by="reader", spec_rows=[])
        cmpd = dict(samples=10, max=0.01, max_kept=0.01, p95_kept=0.01, mean_kept=0.01, excluded=[], reverse_max=0.01, worst=[], stroke_mm=0.3)
        base = dict(stroke_mm=0.3, pt_per_mm=1.0, scale_x_vs_y=1.0, segments=[], all_paths_mm=[], clip_mm=[(-1, -1), (3, 2)])
        swapped = dict(base, raster_clip_mm=[(-1, -1), (2, 3)], raster_transform=[0, -1, -1, 0, 0, 0])
        def no_browser(*a, **k): raise RuntimeError("no browser")
        with tempfile.TemporaryDirectory() as folder, patch.object(render, "svg_png", no_browser):
            png = Path(folder) / "source.png"; png.write_bytes(b"png")
            for name, drw in (("plain", base), ("swapped", swapped)):
                with self.subTest(drw=name):
                    out = Path(folder) / name; out.mkdir()
                    text = page.write(out, b, props, drw, cmpd, [], [], [], {}, png, []).read_text()
                    if name == "plain":
                        self.assertNotIn("matrix(", text)
                        self.assertIn('x="-1.0000" y="-2.0000" width="4.0000" height="3.0000"', text)
                    else:
                        self.assertIn('x="-1.0000" y="-3.0000" width="3.0000" height="4.0000"', text)
                        self.assertIn('transform="matrix(0.000000 -1.000000 -1.000000 0.000000 0.000000 0.000000)"', text)

    def test_views_show_the_source_beside_ours_with_their_letters(self):
        view = types.SimpleNamespace(name="side", caption="side <view>", source="source-side.png", svg=lambda w=560: ("<svg>L = 60</svg>", w, 100))
        props = dict(area=12, Iu=3, Iv=4, Zu=5, Zv=6, lines=4, arcs=0, centroid=(0, 0))
        b = dict(code="A", generator="example", generator_version="1", solidcraft="v1", inserted_by="reader", spec_rows=[])
        def no_browser(*a, **k): raise RuntimeError("no browser")
        with tempfile.TemporaryDirectory() as folder, patch.object(page.render, "svg_png", no_browser):
            out = Path(folder); (out / "source-side.png").write_bytes(b"png")
            text = page.write(out, b, props, None, None, [], [], [], {}, None, [], None, [view]).read_text()
        for words in ("L = 60", "side &lt;view&gt;", "Source: the same view"):
            self.assertIn(words, text)
        self.assertNotIn("2a.", self.write())

    def test_evaluate_reference_precedence_and_missing_values(self):
        cases = [({"printed": 10, "drawing": 99, "ours": 10.005}, True),
                 ({"printed": "approx", "drawing": 3, "ours": 2.9, "tol": .1}, True),
                 ({"printed": 0, "ours": .006}, False)]
        for row, expected in cases:
            with self.subTest(row=row):
                self.assertIs(page.evaluate(row)[1], expected)
        self.assertEqual(page.evaluate({"ours": 1}), (None, None))
        self.assertEqual(page.evaluate({"printed": 1, "ours": "unknown"}), (None, None))
        self.assertEqual(page.evaluate({"printed": 2, "ours": 1, "tol": 0}), (-1, False))

    def test_success_escaping_and_dependent_row(self):
        text = self.write(rows=[dict(item="width<&", printed=2, ours=2, not_independent=True,
                                     note="note<script>")], notes=["gap<&"],
                          spec=[(True, "check<&", 2, 2, .01, "source<&")])
        for expected in ['<title>Proof: A&lt;&amp;&quot;</title>', '<tr class="dep">',
                         '<td>match</td>', 'Everything checked matches within its stated tolerance.',
                         'width&lt;&amp;', 'note&lt;script&gt;', '<li>gap&lt;&amp;</li>',
                         'check&lt;&amp;', 'source&lt;&amp;', '1 of 1 pass']:
            self.assertIn(expected, text)
        self.assertNotIn('<script>', text)
        self.assertNotIn('reader (details)', text)

    def test_failures_and_unknown_rows(self):
        text = self.write(rows=[dict(item="bad<&", printed=1, ours=2), dict(item="unknown")],
                          spec=[(False, "spec<&", 1, 2, 0, "source")])
        self.assertIn('<tr class="warn"><td>bad&lt;&amp;', text)
        self.assertIn('<td>+1.000</td>', text)
        self.assertIn('<td>OUTSIDE</td>', text)
        self.assertIn('NOT all matching: bad&lt;&amp;; spec&lt;&amp;.', text)
        self.assertIn('<td>unknown</td><td></td><td>-</td>', text)
        self.assertIn('<li>None.</li>', text)

    def test_independent_statuses_and_conflicts(self):
        for ours, conflict, status in [(103, "", "OUTSIDE"), (103, "source<&", "CONFLICT"),
                                        (100, "source<&", "STALE CONFLICT")]:
            with self.subTest(status=status):
                text = self.write(indep=[dict(item="area<&", ours=ours, published=100,
                                             tol_pct=1, conflict=conflict)])
                self.assertIn(f'<td>{status}</td>', text)
                self.assertIn('class="verdict bad"', text)
                if status == "CONFLICT":
                    self.assertIn('Everything else checked matches', text)
                    self.assertIn('Declared source conflicts', text)
                    self.assertIn('SOURCE CONFLICT: source&lt;&amp;', text)
                else:
                    self.assertIn('NOT all matching: area&lt;&amp;.', text)

    def test_rounding_note_and_spec_conflict(self):
        text = self.write(indep=[dict(item="area<&", ours=100.5, published=100, tol_pct=1, rounding=.1)])
        self.assertIn('match, beyond the printed rounding ±0.1', text)
        self.assertIn('Everything checked is within its stated tolerance.', text)
        self.assertIn('area&lt;&amp; (+0.50 %, printed to +-0.1)', text)
        text = self.write(spec=[("CONFLICT", "table<&", 1, 2, 0, "source")])
        self.assertIn('0 of 0 pass, 1 declared source conflicts', text)
        self.assertIn('table&lt;&amp;.', text)

    def test_outline_distance_limit(self):
        cmpd = dict(excluded=[], samples=10, max=1, max_kept=.1, p95_kept=.09,
                    mean_kept=.05, reverse_max=.08, stroke_mm=.2)
        self.assertIn('Everything checked matches', self.write(cmpd=cmpd))
        cmpd.update(reverse_max=.201, excluded=["corner"])
        text = self.write(cmpd=cmpd)
        self.assertIn('outline distance 0.201 mm from ours to source exceeds tolerance 0.200 mm', text)
        self.assertIn('Leaving out 1 listed places', text)


if __name__ == "__main__":
    unittest.main()
