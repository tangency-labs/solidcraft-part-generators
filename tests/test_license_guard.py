import tempfile
from pathlib import Path
import unittest
from runtime.license_guard import scan


class LicenseGuardTests(unittest.TestCase):
    def check_text(self, text, suffix, relative):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/(Path(relative).name if relative.startswith('requirements') else 'fixture'+suffix)
            path.write_text(text)
            return scan(path, Path(relative))

    def test_import_fixture(self):
        self.assertTrue(self.check_text('import fitz\n','.py','fixture.py'))
        self.assertTrue(self.check_text('from pymupdf import open\n','.py','fixture.py'))
        self.assertFalse(self.check_text('import pypdf\n','.py','fixture.py'))
        self.assertTrue(self.check_text('import shapely.geometry\n','.py','fixture.py'))
        self.assertTrue(self.check_text('from OCP.BRep import BRep_Tool\n','.py','fixture.py'))
        self.assertTrue(self.check_text('import cadquery\n','.py','fixture.py'))
        self.assertFalse(self.check_text('import pyclipper\n','.py','fixture.py'))

    def test_requirements(self):
        self.assertTrue(self.check_text('pypdf>=6\nshapely==2.0\n','.txt','requirements-x.txt'))
        self.assertFalse(self.check_text('pypdf>=6.4  # BSD\npypdfium2>=4.30\n','.txt','requirements-proof.txt'))

    def test_gpl_programs(self):
        self.assertTrue(self.check_text('import shutil\nshutil.which("pdftoppm")\n','.py','fixture.py'))
        self.assertTrue(self.check_text('import subprocess\nsubprocess.run(["gs", "-q"])\n','.py','fixture.py'))
        self.assertFalse(self.check_text('x = "gs"\nprint("pdftoppm")\n','.py','fixture.py'))

    def test_workflow(self):
        self.assertTrue(self.check_text('run: python -m pip install PyMuPDF\n','.yml','.github/workflows/test.yml'))
        self.assertTrue(self.check_text('run: pip install shapely pypdf\n','.yml','.github/workflows/test.yml'))
