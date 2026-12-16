"""Keep GPL/AGPL PDF dependencies out of repository Python and CI installs."""
import ast
import re

# These PDF bindings are GPL/AGPL, or depend on GPL/AGPL rendering engines.
# The table checker uses BSD-3-Clause pypdf instead.
BANNED = {'fitz', 'pymupdf', 'mupdf', 'pdf2image', 'poppler', 'python-poppler',
          'pypoppler', 'python-poppler-qt5', 'python-poppler-qt6', 'popplerqt5', 'popplerqt6'}


def scan(path, relative):
    if path.suffix == '.py':
        try:
            tree = ast.parse(path.read_text())
        except (SyntaxError, UnicodeError):
            return []
        names = [(node.lineno, alias.name.split('.')[0]) for node in ast.walk(tree)
                 if isinstance(node, ast.Import) for alias in node.names]
        names += [(node.lineno, (node.module or '').split('.')[0]) for node in ast.walk(tree)
                  if isinstance(node, ast.ImportFrom)]
        names += [(node.lineno, node.args[0].value) for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and node.args
                  and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)
                  and (isinstance(node.func, ast.Name) and node.func.id == '__import__'
                       or isinstance(node.func, ast.Attribute) and node.func.attr == 'import_module')]
    elif path.suffix in {'.yml', '.yaml'} and '.github/workflows' in relative.as_posix():
        text = path.read_text().replace('\\\n', ' ')
        names = [(i, token.lower()) for i, line in enumerate(text.splitlines(), 1)
                 if re.search(r'\bpip(?:3)?\s+install\b', line)
                 for token in re.findall(r'[A-Za-z][A-Za-z0-9_-]*', line)]
    else:
        return []
    return [f'{relative}:{line}: forbidden GPL/AGPL PDF dependency {name}'
            for line, name in names if name.lower().replace('_', '-') in BANNED]
