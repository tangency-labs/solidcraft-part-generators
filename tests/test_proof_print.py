"""Synthetic proof layout checks; no source pages or SolidCraft required."""
import base64
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from runtime.proof import page, render, section

ROOT = Path(__file__).resolve().parents[1]
LEGACY_PRINT = ('@media print{body{margin:0;max-width:none;font-size:12px} '
                'h2{break-after:avoid} img.shot{max-height:420px;object-fit:contain}}')


def synthetic(out):
    corners = [(0, 0), (20, 0), (20, 80), (0, 80)]
    loop = [section.Edge(a, b) for a, b in zip(corners, corners[1:] + corners[:1])]
    props = dict(loops=[loop], area=1600, Iu=1, Iv=1, Zu=1, Zv=1,
                 lines=4, arcs=0, centroid=(10, 40))
    drawing = dict(clip_mm=[(-10, -10), (30, 90)], stroke_mm=.2,
                   all_paths_mm=[], segments=[], pt_per_mm=1, scale_x_vs_y=1)
    rows = [dict(item=f'Synthetic dimension {i}', tier=1, printed=20, ours=20, tol=.01)
            for i in range(317)]
    build = dict(code='SYNTHETIC', generator='synthetic.test.proof', generator_version='0.1.0',
                 solidcraft='synthetic', inserted_by='synthetic', spec_rows=[])
    # A stand-in image avoids launching a browser for each panel. Its HTML dimensions
    # still exercise the tall outline's original sizing and the print size limits.
    image = out / 'stand-in.png'
    image.write_bytes(base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII='))
    with patch.object(render, 'svg_png', return_value=image):
        return page.write(out, build, props, drawing, None, rows, [], [], {}, None, [])


class ProofPrintTest(unittest.TestCase):
    def setUp(self):
        (ROOT / '.lane').mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT / '.lane')
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.path = synthetic(self.out)
        self.html = self.path.read_text()

    def test_print_rules_and_table_structure(self):
        css = self.html.split('@media print{', 1)[1].split('</style>', 1)[0]
        for rule in ('size:A4', 'h2{margin-top:16px;break-after:avoid-page}',
                     '.row{break-inside:avoid-page}', 'figure{break-inside:avoid-page}',
                     'figcaption{break-before:avoid-page}', 'max-height:85mm',
                     'height:auto', 'object-fit:contain', 'table,tbody{break-inside:auto}',
                     'thead{display:table-header-group}', 'tr{break-inside:avoid-page}',
                     'th,td{padding:1px 5px;font-size:10px;line-height:1.3}'):
            self.assertIn(rule, css)
        self.assertEqual(self.html.count('<thead>'), 3)
        self.assertEqual(self.html.count('</thead><tbody>'), 3)
        self.assertEqual(self.html.count('Synthetic dimension '), 317)
        self.assertIn('<figure><img', self.html)
        self.assertIn('</figcaption></figure>', self.html)

    def test_pdf_pagination(self):
        if not render.chrome():
            self.skipTest('PDF page counts before/after unavailable: no Chromium or Chrome')
        try:
            from pypdf import PdfReader
        except ImportError:
            self.skipTest('PDF page counts before/after unavailable: pypdf missing')
        # Keep the old print stylesheet and table structure as a comparison fixture.
        before = re.sub(r'@media print\{.*?</style>', LEGACY_PRINT + '</style>',
                        self.html, flags=re.S)
        before = before.replace('<thead>', '').replace('</thead><tbody>', '').replace('</tbody>', '')
        old = self.out / 'before.html'
        old.write_text(before)
        with patch.object(tempfile, 'tempdir', str(self.out)):
            try:
                old_pdf = PdfReader(render.page_pdf(old, self.out / 'before.pdf'))
                new_pdf = PdfReader(render.page_pdf(self.path, self.out / 'after.pdf'))
            except RuntimeError as ex:
                if 'Operation not permitted' in str(ex):
                    print('SKIP: PDF page counts before/after unavailable: browser sandbox blocked')
                    self.skipTest('PDF page counts before/after unavailable: browser sandbox blocked')
                raise
        print(f'Synthetic proof pages: before={len(old_pdf.pages)}, after={len(new_pdf.pages)}')
        first = new_pdf.pages[0]
        text = first.extract_text()
        self.assertIn('Verdict.', text)
        self.assertIn('1. Source drawing', text)
        self.assertIn('Ours: the section face', text)
        self.assertGreaterEqual(len(first.images), 1, 'first section figure must be on page 1')
        self.assertLess(len(new_pdf.pages), len(old_pdf.pages))
        for pdf_page in new_pdf.pages:
            text = pdf_page.extract_text()
            if 'Synthetic dimension ' in text:
                self.assertIn('Dimension (mm)', text)
