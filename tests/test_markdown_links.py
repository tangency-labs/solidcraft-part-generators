"""Documentation links remain navigable without network access."""
import tempfile
import unittest
from pathlib import Path

from runtime import markdown_links as links


class MarkdownLinks(unittest.TestCase):
    def test_repository(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(links.findings(root), [])

    def test_github_headings(self):
        text = '''# Hello, *World*! `code`
# Hello, *World*! `code`
# Hello World code-1
# Café 中文 &amp; more
# _Emphasis_ and snake_case
Setext heading
--------------
```
# Hidden
```
<a id="custom"></a>
'''
        self.assertEqual(links.anchors(text), {
            'hello-world-code', 'hello-world-code-1', 'hello-world-code-1-1',
            'café-中文--more', 'emphasis-and-snake_case', 'setext-heading', 'custom'})

    def test_destinations_and_examples(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'docs').mkdir()
            (root / 'tools').mkdir()
            (root / 'tools/lint').touch()
            (root / 'docs/a file.md').write_text('# Good heading\n')
            (root / 'README.md').write_text('''[good](docs/a%20file.md#good-heading)
[angle](<docs/a file.md#good-heading>)
[reference][guide]
[guide]: docs/a%20file.md#good-heading
[shortcut]
[shortcut]: docs/a%20file.md
[external](https://example.invalid/missing#no)
[missing](gone.md)
[bad anchor](docs/a%20file.md#gone)
![image](gone.png)
[undefined][absent]
`tools/lint --check` and `tests/missing.py`
`[example](not-a-link.md)`
````
[example](also-not-a-link.md)
`tools/fake`
```
````
<!-- [comment](missing.md) -->
''')
            errors = links.findings(root)
            self.assertEqual(len(errors), 5, errors)
            for expected in ('gone.md', '#gone', 'gone.png', 'absent', 'tests/missing.py'):
                self.assertTrue(any(expected in error for error in errors), errors)

    def test_document_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generator = root / 'vendors/v/s/f'
            generator.mkdir(parents=True)
            (generator / 'generator.toml').touch()
            for name in ('README.md', 'PROOF-A.md', 'PROVENANCE.md'):
                (generator / name).write_text('[broken](missing.md)')
            (root / 'skills/example').mkdir(parents=True)
            (root / 'skills/example/SKILL.md').write_text('[broken](missing.md)')
            self.assertEqual(len(links.findings(root)), 3)
