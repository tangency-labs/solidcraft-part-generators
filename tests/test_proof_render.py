"""Rendering orchestration with stubbed browsers and image libraries."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

pdfium = ModuleType("pypdfium2")
pdfium.PdfDocument = Mock()
pil = ModuleType("PIL")
pil.Image = Mock()
spec = importlib.util.spec_from_file_location("isolated_render", Path(__file__).resolve().parents[1] / "runtime/proof/render.py")
render = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"pypdfium2": pdfium, "PIL": pil}):
    spec.loader.exec_module(render)


class Rendering(unittest.TestCase):
    def setUp(self):
        self.modules = patch.dict(sys.modules, {"pypdfium2": pdfium, "PIL": pil})
        self.modules.start()
        self.addCleanup(self.modules.stop)
        pdfium.PdfDocument.reset_mock(return_value=True, side_effect=True)
        pil.Image.reset_mock(return_value=True, side_effect=True)

    def test_chrome_environment_path_and_cache(self):
        with patch.dict(os.environ, {"CHROME": "chosen"}, clear=True), patch.object(render.shutil, "which") as which:
            self.assertEqual(render.chrome(), "chosen")
            which.assert_not_called()
        with patch.dict(os.environ, {}, clear=True), patch.object(render.shutil, "which", side_effect=lambda n: "browser" if n == "google-chrome" else None):
            self.assertEqual(render.chrome(), "browser")
        paths = [Path("cache/chromium_headless_shell-9/chrome-headless-shell-linux/chrome-headless-shell"),
                 Path("cache/chromium_headless_shell-20/chrome-headless-shell-linux/chrome-headless-shell")]
        with patch.dict(os.environ, {}, clear=True), patch.object(render.shutil, "which", return_value=None), patch.object(Path, "glob", return_value=paths):
            self.assertEqual(render.chrome(), str(paths[1]))
        with patch.dict(os.environ, {}, clear=True), patch.object(render.shutil, "which", return_value=None), patch.object(Path, "glob", return_value=[]):
            self.assertIsNone(render.chrome())

    def test_chrome_arguments_and_log_failure(self):
        def run(argv, **kwargs):
            self.assertEqual(argv[:5], ["browser", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars"])
            self.assertTrue(argv[5].startswith("--user-data-dir="))
            self.assertEqual(argv[6:], ["--no-first-run", "--disable-extensions", "--example"])
            self.assertEqual(kwargs["timeout"], 180)
            self.assertEqual(kwargs["stderr"], subprocess.STDOUT)
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
            kwargs["stdout"].write("x" * 900)
            return SimpleNamespace(returncode=1)
        with patch.object(render, "chrome", return_value="browser"), patch.object(render.subprocess, "run", side_effect=run):
            with self.assertRaises(RuntimeError) as caught:
                render._chrome(["--example"])
            self.assertEqual(str(caught.exception), "chromium failed: " + "x" * 800)
        with patch.object(render, "chrome", return_value=None):
            with self.assertRaises(RuntimeError) as caught:
                render._chrome([])
            self.assertEqual(str(caught.exception), "no Chromium or Chrome found: set CHROME=<path> (the proof page's pictures, PDF and PNG need one)")

    def test_chrome_success_and_timeout(self):
        with patch.object(render, "chrome", return_value="browser"), patch.object(render.subprocess, "run", return_value=SimpleNamespace(returncode=0)):
            self.assertIsNone(render._chrome([]))
        with patch.object(render, "chrome", return_value="browser"), patch.object(render.subprocess, "run", side_effect=subprocess.TimeoutExpired("browser", 180)):
            with self.assertRaises(subprocess.TimeoutExpired):
                render._chrome([])

    def test_svg_and_pdf_arguments(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "panel.png"
            def capture(args):
                self.assertEqual(args[:3], ["--window-size=120,80", "--force-device-scale-factor=3", f"--screenshot={out}"])
                from urllib.parse import urlparse, unquote
                html = Path(unquote(urlparse(args[3]).path))
                self.assertEqual(html.read_text(), '<!doctype html><html><body style="margin:0;background:#fff"><svg/></body></html>')
            with patch.object(render, "_chrome", side_effect=capture):
                self.assertEqual(render.svg_png("<svg/>", out, 120, 80, 3), out)
            html = Path(d) / "page.html"
            pdf = Path(d) / "page.pdf"
            with patch.object(render, "_chrome") as chrome:
                self.assertEqual(render.page_pdf(html, pdf), pdf)
                chrome.assert_called_once_with(["--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()])

    def test_pdf_stacking(self):
        images = [Mock(width=20, height=30), Mock(width=40, height=10)]
        pages = [Mock(), Mock()]
        for page, img in zip(pages, images):
            page.render.return_value.to_pil.return_value.convert.return_value = img
        pdfium.PdfDocument.return_value = pages
        out = Path("stack.png")
        self.assertEqual(render.pdf_png(Path("source.pdf"), out, 2.5), out)
        pdfium.PdfDocument.assert_called_once_with("source.pdf")
        for page in pages:
            page.render.assert_called_once_with(scale=2.5)
            page.render.return_value.to_pil.return_value.convert.assert_called_once_with("RGB")
        pil.Image.new.assert_called_once_with("RGB", (40, 40), "white")
        sheet = pil.Image.new.return_value
        self.assertEqual(sheet.paste.call_args_list, [unittest.mock.call(images[0], (0, 0)), unittest.mock.call(images[1], (0, 30))])
        sheet.save.assert_called_once_with(out)

    def test_clip_pdfium_crop_and_missing_output(self):
        pg = Mock()
        pg.get_size.return_value = (200, 300)
        pdfium.PdfDocument.return_value = [None, pg]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "clip.png"
            self.assertFalse(render.clip_png(Path("source.pdf"), 1, (10, 20, 80, 100), out, 144))
            pg.render.assert_called_once_with(scale=2, crop=(10, 200, 120, 20))
            pg.render.return_value.to_pil.return_value.save.assert_called_once_with(out)
            out.touch()
            self.assertTrue(render.clip_png(Path("source.pdf"), 1, (10, 20, 80, 100), out))

    def test_clip_fallback_arguments_and_failures(self):
        with patch.dict(sys.modules, {"pypdfium2": None}), tempfile.TemporaryDirectory() as d:
            out = Path(d) / "clip.png"
            with patch.object(render.shutil, "which", return_value=None), patch.object(render.subprocess, "run") as run:
                self.assertFalse(render.clip_png(Path("source.pdf"), 0, (0, 0, 10, 10), out))
                run.assert_not_called()
            with patch.object(render.shutil, "which", return_value="pdftoppm"), patch.object(render.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
                self.assertFalse(render.clip_png(Path("source.pdf"), 2, (1.25, 2.5, 11.75, 22.5), out, 144))
                run.assert_called_once_with(["pdftoppm", "-png", "-singlefile", "-r", "144", "-f", "3", "-l", "3", "-x", "2", "-y", "5",
                                            "-W", "21", "-H", "40", "source.pdf", str(out.with_suffix(""))], capture_output=True)
                out.touch()
                self.assertTrue(render.clip_png(Path("source.pdf"), 0, (0, 0, 1, 1), out))
                run.return_value.returncode = 1
                self.assertFalse(render.clip_png(Path("source.pdf"), 0, (0, 0, 1, 1), out))


if __name__ == "__main__":
    unittest.main()
