import tempfile
from pathlib import Path
import unittest
from runtime.license_guard import scan


class LicenseGuardTests(unittest.TestCase):
    def check_text(self, text, suffix, relative):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.lane') as directory:
            path = Path(directory)/('fixture'+suffix)
            path.write_text(text)
            return scan(path, Path(relative))

    def test_import_fixture(self):
        self.assertTrue(self.check_text('import fitz\n','.py','fixture.py'))
        self.assertTrue(self.check_text('from pymupdf import open\n','.py','fixture.py'))
        self.assertFalse(self.check_text('import pypdf\n','.py','fixture.py'))

    def test_workflow(self):
        self.assertTrue(self.check_text('run: python -m pip install PyMuPDF\n','.yml','.github/workflows/test.yml'))
