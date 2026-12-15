"""US spelling checks cover prose without renaming identifiers."""
import tempfile
import unittest
from pathlib import Path
from runtime import spelling
import toolrepo


class Spelling(unittest.TestCase):
    def test_forms_and_false_positives(self):
        text = 'centre aluminium colour catalogue metre millimetres licence grey behaviour modelled modelling labelled organise organised organising organisation'
        self.assertEqual(len(list(spelling.findings(text))), 16)
        self.assertFalse(list(spelling.findings('center aluminum color catalog meter license gray behavior modeled labeled exercise revised surprise size centre_line colour2')))

    def scan(self, name, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / Path(name).name
            path.write_text(text)
            return list(spelling.scan(path, Path(name)))

    def test_manifest_nested_notes(self):
        hits = self.scan('generator.toml', 'name="Aluminium"\ndescription="grey"\n[[row]]\nnotes="centre"\nid="colour"\n')
        self.assertEqual([h[1] for h in hits], ['Aluminium', 'grey', 'centre'])

    def test_published_titles_and_authored_titles(self):
        hits = self.scan('sources.toml', '[[source]]\ncatalogue="Aluminium Catalogue"\ntitle="Colour guide"\n[[dimension]]\nnotes="labelled centre"\nstatus="labelled"\n')
        self.assertEqual([h[1] for h in hits], ['Colour', 'labelled', 'centre'])

    def test_markdown(self):
        hits = self.scan('docs/guide.md', 'The colour [centre](centre.md) `centre_line`\n```\ncolour\n```\n')
        self.assertEqual([h[1] for h in hits], ['colour', 'centre'])

    def test_checker_labels_and_fstrings(self):
        hits = self.scan('vendors/v/s/g/src/check.py', '"""colour"""\ncentre_line = 1\nlabel("centre", f"grey {centre_line}")\nrows = [("millimetres", 2)]\n')
        self.assertEqual(sorted(h[1] for h in hits), ['centre', 'grey', 'millimetres'])

    def test_csv_notes(self):
        self.assertEqual(self.scan('data/rows.csv', 'id,notes,status\ncolour,grey,labelled\n'), [('2:notes', 'grey', 'gray')])

    def test_spelling_fails_lint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            toolrepo.copy_tools(root, ['lint'], runtime=True)
            (root / 'README.md').write_text('Aluminium centre')
            result = toolrepo.run_tool(root, 'lint', GIT_CEILING_DIRECTORIES=str(root.parent))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('LINT  spelling  README.md:1: Aluminium -> aluminum', result.stdout)
            self.assertIn('LINT  spelling  README.md:1: centre -> center', result.stdout)
            (root / 'README.md').write_text('Aluminum center `centre_line`')
            (root / 'sources.toml').write_text('[[source]]\ncatalogue="Aluminium Catalogue"\n')
            result = toolrepo.run_tool(root, 'lint', GIT_CEILING_DIRECTORIES=str(root.parent))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('lint: clean', result.stdout)
