"""Keep GPL/LGPL/AGPL libraries out of repository Python and CI installs."""
import ast
import re

# GPL/LGPL/AGPL libraries, or bindings to them: PDF engines (MuPDF, poppler),
# geometry (GEOS via Shapely/pygeos) and OpenCASCADE (OCP, pythonocc, cadquery,
# build123d, FreeCAD). Use pypdf / pypdfium2 for PDFs, pyclipper for polygons,
# solidcraft-cli for solid geometry.
BANNED = {'fitz', 'pymupdf', 'mupdf', 'pdf2image', 'poppler', 'python-poppler',
          'pypoppler', 'python-poppler-qt5', 'python-poppler-qt6', 'popplerqt5', 'popplerqt6',
          'shapely', 'pygeos', 'ocp', 'cadquery-ocp', 'occ', 'pythonocc-core', 'cadquery',
          'build123d', 'freecad'}
# GPL command-line programs that code must not run (poppler, Ghostscript, MuPDF).
BANNED_PROGRAMS = {'pdftoppm', 'pdftocairo', 'pdftotext', 'pdfimages', 'gs', 'ghostscript', 'mutool'}


def _program(call):
    """The program a call runs or looks up: shutil.which("x"), or subprocess.*(["x", ...]) / os.exec*("x")."""
    name = call.func.attr if isinstance(call.func, ast.Attribute) else getattr(call.func, 'id', '')
    if not call.args:
        return None
    first = call.args[0]
    if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
        first = first.elts[0]
    if name in {'which', 'run', 'call', 'check_call', 'check_output', 'Popen', 'system', 'popen'} or name.startswith('exec'):
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value.split()[0] if first.value.split() else None
    return None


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
    elif path.name.startswith('requirements') and path.suffix == '.txt':
        names = [(i, re.split(r'[^A-Za-z0-9_.-]', line.strip(), 1)[0].lower())
                 for i, line in enumerate(path.read_text().splitlines(), 1)
                 if line.strip() and not line.lstrip().startswith('#')]
    else:
        return []
    found = [f'{relative}:{line}: forbidden GPL/LGPL/AGPL dependency {name}'
             for line, name in names if name.lower().replace('_', '-') in BANNED]
    if path.suffix == '.py':
        found += [f'{relative}:{node.lineno}: forbidden GPL program {program}'
                  for node in ast.walk(tree) if isinstance(node, ast.Call)
                  for program in [_program(node)] if program in BANNED_PROGRAMS]
    return found
