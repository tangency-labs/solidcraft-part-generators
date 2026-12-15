"""Advisory US spelling checks for authored, user-visible text.

Published source.catalogue document titles, schema keys, code identifiers and
Markdown code/URL targets are intentionally excluded. Do not exempt prose just
because it is enclosed in quotation marks.
"""
import ast
import csv
import re
import tomllib

# Enumerate stems: a blanket -ise rule incorrectly flags revise, exercise, etc.
STEMS = ('organ', 'real', 'recogn', 'author', 'normal', 'optim', 'custom',
         'initial', 'visual', 'standard', 'special', 'character', 'summar',
         'categor', 'priorit', 'final', 'local', 'serial', 'general', 'minim',
         'maxim', 'central', 'synchron', 'parameter', 'neutral', 'digit')
FORMS = {'centre': 'center', 'centres': 'centers', 'centred': 'centered',
         'centring': 'centering', 'aluminium': 'aluminum', 'colour': 'color',
         'colours': 'colors', 'coloured': 'colored', 'colouring': 'coloring',
         'catalogue': 'catalog', 'catalogues': 'catalogs', 'metre': 'meter',
         'metres': 'meters', 'millimetre': 'millimeter', 'millimetres': 'millimeters',
         'licence': 'license', 'licences': 'licenses', 'grey': 'gray',
         'behaviour': 'behavior', 'behaviours': 'behaviors', 'modelled': 'modeled',
         'modelling': 'modeling', 'labelled': 'labeled', 'labelling': 'labeling'}
for stem in STEMS:
    for ending in ('ise', 'ised', 'ises', 'ising', 'isation', 'isations'):
        FORMS[stem + ending] = stem + ending.replace('s', 'z', 1)
WORDS = re.compile(r'\b[A-Za-z]+\b')


def findings(text):
    """Yield (UK form, US form), preserving duplicates for useful counts."""
    # Tokens containing underscores/digits are identifiers, not prose words.
    text = re.sub(r'\b\w*[_\d]\w*\b', '', text)
    for m in WORDS.finditer(text):
        if m.group().lower() in FORMS:
            yield m.group(), FORMS[m.group().lower()]


def markdown(text):
    text = re.sub(r'```.*?```|~~~.*?~~~', lambda m: '\n' * m.group().count('\n'), text, flags=re.S)
    text = re.sub(r'`[^`]*`', '', text)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    return re.sub(r'https?://\S+', '', text)


def fields(value, prefix=''):
    if isinstance(value, dict):
        for key, child in value.items():
            name = f'{prefix}.{key}' if prefix else key
            if key in ('name', 'description', 'note', 'notes', 'label', 'title'):
                if isinstance(child, str):
                    yield name, child
                elif isinstance(child, list):
                    for i, item in enumerate(child):
                        if isinstance(item, str):
                            yield f'{name}[{i}]', item
            yield from fields(child, name)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from fields(child, f'{prefix}[{i}]')


def scan(path, relative):
    """Yield (field/line, UK form, replacement) for one repository file."""
    parts = relative.parts
    texts = []
    if path.name == 'README.md' or (path.suffix == '.md' and 'docs' in parts):
        texts = [(str(i), markdown(line)) for i, line in enumerate(markdown(path.read_text()).splitlines(), 1)]
    elif path.name in ('generator.toml', 'sources.toml'):
        # catalogue is the schema's published document title, quoted verbatim.
        texts = list(fields(tomllib.loads(path.read_text())))
    elif path.suffix == '.csv' and 'data' in parts:
        with path.open(newline='') as stream:
            for i, row in enumerate(csv.DictReader(stream), 2):
                texts.extend((f'{i}:{key}', val or '') for key, val in row.items() if key in ('note', 'notes'))
    elif path.suffix == '.py' and 'src' in parts:
        tree = ast.parse(path.read_text())
        # String literals include labels, spec-row names and f-string fragments.
        # Skip docstrings, which are developer documentation rather than output.
        docs = {id(node.value) for node in ast.walk(tree)
                if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)}
        texts = [(str(node.lineno), node.value) for node in ast.walk(tree)
                 if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs]
    for location, text in texts:
        for word, replacement in findings(text):
            yield location, word, replacement
