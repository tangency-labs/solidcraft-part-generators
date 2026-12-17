"""Preview fitting preserves dimensions and honors the package byte boundary."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, PngImagePlugin
from runtime.preview_fit import PREVIEW_BYTE_LIMIT, fit

ROOT = Path(__file__).resolve().parents[1]


class PreviewFit(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory(dir=ROOT / '.lane')
        self.addCleanup(self.scratch.cleanup)
        self.path = Path(self.scratch.name) / 'preview.png'

    def noisy(self, mode='RGB'):
        channels = 4 if mode == 'RGBA' else 3
        image = Image.frombytes(mode, (400, 400), random.Random(17).randbytes(400 * 400 * channels))
        image.save(self.path)
        return image

    def test_noise_fits_without_resizing(self):
        for mode in ('RGB', 'RGBA'):
            with self.subTest(mode=mode):
                original = self.noisy(mode)
                before, after = fit(self.path)
                self.assertGreaterEqual(before, PREVIEW_BYTE_LIMIT)
                self.assertLess(after, PREVIEW_BYTE_LIMIT)
                self.assertEqual(after, self.path.stat().st_size)
                with Image.open(self.path) as result:
                    self.assertEqual(result.size, original.size)
                    if mode == 'RGBA':
                        lo, hi = result.convert('RGBA').getchannel('A').getextrema()
                        self.assertLess(lo, hi)
                        self.assertLess(hi, 255)
                fitted = self.path.read_bytes()
                self.assertEqual(fit(self.path), (after, after))
                self.assertEqual(self.path.read_bytes(), fitted)

    def test_lossless_first(self):
        image = Image.new('RGB', (320, 240), 'red')
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text('padding', 'x' * PREVIEW_BYTE_LIMIT)
        image.save(self.path, pnginfo=metadata)
        before, after = fit(self.path)
        self.assertGreater(before, PREVIEW_BYTE_LIMIT)
        self.assertLess(after, PREVIEW_BYTE_LIMIT)
        with Image.open(self.path) as result:
            self.assertEqual(result.mode, 'RGB')
            self.assertEqual(result.tobytes(), image.tobytes())

    def test_cli_check_and_multiple_paths(self):
        self.noisy()
        original = self.path.read_bytes()
        command = [sys.executable, str(ROOT / 'tools/preview-fit')]
        result = subprocess.run(command + ['--check', str(self.path.parent)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f'{len(original)} -> {len(original)} bytes', result.stdout)
        self.assertEqual(self.path.read_bytes(), original)
        result = subprocess.run(command + [str(self.path.parent), str(self.path.parent)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 2)
        result = subprocess.run(command + ['--check', str(self.path.parent)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exact_boundary_is_over_limit(self):
        self.path.write_bytes(b'x' * PREVIEW_BYTE_LIMIT)
        self.assertEqual(fit(self.path, check=True), (PREVIEW_BYTE_LIMIT, PREVIEW_BYTE_LIMIT))

    def test_missing_and_invalid_png_report_failure(self):
        command = [sys.executable, str(ROOT / 'tools/preview-fit'), str(self.path.parent)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.path.write_bytes(b'x' * PREVIEW_BYTE_LIMIT)
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.path.read_bytes(), b'x' * PREVIEW_BYTE_LIMIT)
