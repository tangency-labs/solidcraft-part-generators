"""SolidCraft refuses a package whose generator.toml has a field it does not know. Offline tests read the file more loosely, so hold it here."""
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWN = {'format', 'id', 'name', 'description', 'license', 'author', 'model', 'min_solidcraft', 'script', 'row_from', 'parameters', 'template',
         'rows', 'example'}   # the list in SolidCraft 0.72.1's own message


class PackageFields(unittest.TestCase):
    def test_no_package_has_a_field_solidcraft_refuses(self):
        paths = sorted(ROOT.glob('vendors/*/*/*/parametric/*/generator.toml'))
        self.assertGreater(len(paths), 100)
        wrong = {str(p.relative_to(ROOT)): sorted(extra) for p in paths if (extra := set(tomllib.loads(p.read_text())) - KNOWN)}
        self.assertEqual(wrong, {})


if __name__ == '__main__':
    unittest.main()
