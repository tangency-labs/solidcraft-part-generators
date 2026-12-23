"""File-only checks of recipe references and statically visible reader parameters.

This is not a Rhai interpreter: computed map keys cannot be proved here.
"""
import json
import re
import tomllib

# Numeric expression slots in the command interface. Names and selection strings
# are deliberately excluded; text parameters have literal defaults.
SLOTS = set('expression expressions minimum maximum points point center start end through radius distance height width length corner base diameter face faces from cb_diameter cb_depth count1 spacing1 dir1'.split())
BUILTINS = set('mm cm m um in ft deg rad pi e sin cos tan asin acos atan atan2 sqrt abs min max floor ceil round exp ln log pow true false if lt le gt ge eq ne'.split())
TOKEN = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`|[A-Za-z_]\w*|\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|[^\s]')


def reader_keys(source):
    """Follow literal map assignments and helper returns from parameters fields.

    Strings stay single tokens, so comments, property maps and strings containing
    fake code do not create parameter names. Dynamic keys are left to runtime.
    """
    ts = [t for t in TOKEN.findall(source) if not t.startswith(('//', '/*'))]
    pairs = {}; stack = []
    for i, t in enumerate(ts):
        if t in ('{', '(', '['): stack.append(i)
        elif t in ('}', ')', ']') and stack: pairs[stack.pop()] = i
    functions = {}
    for i in range(len(ts)-3):
        if ts[i] == 'fn' and ts[i+2] == '(':
            end = pairs.get(i+2, i+2); body = end+1
            if body in pairs: functions[ts[i+1]] = (body+1, pairs[body])
    seen = set(); keys = set()

    def trace(pos, lo, hi, field=None):
        # field: follow only that entry of the map found here (`params = rail.params`), not the map's own keys
        tag = (pos, lo, hi, field)
        if tag in seen or pos >= hi: return
        seen.add(tag)
        if ts[pos:pos+2] == ['#', '{']:
            end = pairs.get(pos+1, hi); i = pos+2
            while i < end:
                if i+1 < end and ts[i+1] == ':':
                    if field is None: keys.add(ts[i].strip('"'))
                    elif ts[i].strip('"') == field: trace(i+2, lo, hi)
                i += 2
                while i < end and ts[i] != ',': i = pairs.get(i, i)+1
                i += 1
        elif pos+1 < hi and ts[pos+1] == '(' and ts[pos] in functions:
            a, b = functions[ts[pos]]
            # Literal maps and returned local variables in helper functions.
            for j in range(a, b):
                if ts[j] == 'return': trace(j+1, a, b, field)
            if b > a and re.fullmatch(r'[A-Za-z_]\w*', ts[b-1]): trace(b-1, a, b, field)
            for j in range(a, b):
                if ts[j:j+2] == ['#', '{'] and pairs.get(j+1) == b-1: trace(j, a, b, field)
        elif re.fullmatch(r'[A-Za-z_]\w*', ts[pos]):
            name = ts[pos]
            if field is None and pos+3 < hi and ts[pos+1] == '.' and ts[pos+3] != '(' and re.fullmatch(r'[A-Za-z_]\w*', ts[pos+2]):
                field = ts[pos+2]
            for j in range(lo, hi-2):
                if ts[j:j+2] == [name, '=']: trace(j+2, lo, hi, field)
                if field is not None:
                    if ts[j:j+3] == [name, '.', field] and j+3 < hi and ts[j+3] == '=': trace(j+4, lo, hi)
                    continue
                if ts[j:j+2] == [name, '.'] and j+3 < hi and ts[j+3] == '=': keys.add(ts[j+2])
                if ts[j:j+2] == [name, '['] and j+4 < hi and ts[j+3:j+5] == [']', '='] and ts[j+2].startswith('"'): keys.add(ts[j+2].strip('"'))
    if 'resolve' in functions:
        lo, hi = functions['resolve']
        for i in range(lo, hi-1):
            if ts[i:i+2] == ['parameters', ':']: trace(i+2, lo, hi)
    return keys


PARAMETER_TYPES = ('choice', 'map', 'int', 'decimal', 'text')   # what SolidCraft reads; a [E:flag] field is not declared


def check(design):
    """Return diagnostics for one design folder; never load or build a model."""
    errors = []
    try:
        manifest = tomllib.loads((design / 'generator.toml').read_text())
        for name, spec in manifest.get('parameters', {}).items():
            if spec.get('type') not in PARAMETER_TYPES:
                errors.append(f"parameter {name!r}: the type {spec.get('type')} is not {', '.join(PARAMETER_TYPES[:-1])} or {PARAMETER_TYPES[-1]}")
        recipe = design / (manifest['model'][:-3] + '.recipe.json')
        if not recipe.is_file(): return errors   # tools/lint already reports a design without its recipe
        commands = json.loads(recipe.read_text())['commands']
        params = {c['params']['name']: c['params'] for c in commands if c['command'] == 'parameters.add'}
        features = {c['params']['name'] for c in commands if c['command'].startswith(('solid.', 'sketch.', 'component.')) and 'name' in c['params']}
        rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        for row in manifest.get('rows', {}):
            if row not in rows: errors.append(f'manifest configuration row {row!r} does not exist')
        def target(value):
            kind, _, name = value.partition(':')
            if kind == 'param' and name in params: return
            if kind in ('feature', 'suppress') and name in features: return
            errors.append(f'configuration column {value!r} targets no declared parameter or feature')
        def expression(value):
            if isinstance(value, list):
                for v in value: expression(v)
            elif isinstance(value, str) and not re.fullmatch(r'[a-z]+\d+\.(start|end|center)', value):
                # Consume numbers first so scientific notation is not a name.
                names = re.findall(r'[A-Za-z_]\w*', re.sub(r'\b\d+(?:\.\d*)?(?:[eE][+-]?\d+)?', '', value))
                for name in sorted(set(names) - params.keys() - BUILTINS): errors.append(f'expression {value!r}: undeclared parameter {name!r}')
        def walk(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k in SLOTS: expression(v)
                    elif isinstance(v, (dict, list)): walk(v)
            elif isinstance(obj, list):
                for v in obj: walk(v)
        for c in commands:
            p = c.get('params', {}); command = c['command']
            if command == 'config.activate' and p['row'] not in rows: errors.append(f'activated row {p["row"]!r} does not exist')
            if command == 'solid.thread':       # SolidCraft evaluates no expressions there and refuses the recipe
                points = [('faces', f['point']) for f in p.get('faces', []) if 'point' in f] + ([('from', p['from'])] if 'from' in p else [])
                for field, point in points:
                    if any(isinstance(v, str) for v in point): errors.append(f"thread {p.get('name')!r}: `{field}` needs plain numbers, not {point}")
            if command == 'config.configure':
                for kind, field in [('param', 'params'), ('feature', 'features')]:
                    for name in p.get(field, []): target(kind + ':' + name)
            if command == 'config.row':
                for col, value in p.get('values', {}).items():
                    target(col)
                    if col.startswith('param:') and params.get(col[6:], {}).get('unit') != 'text': expression(value)
            elif not (command == 'parameters.add' and p.get('unit') == 'text'): walk(p)
        entry = manifest.get('entry', {})
        module = entry.get('module', 'generator.rhai')
        if entry and not (design / module).is_file(): errors.append(f'entry module {module!r} does not exist')
        if (design / module).is_file():
            for key in sorted(reader_keys((design / module).read_text()) - params.keys()): errors.append(f'resolve returns undeclared parameter {key!r}')
    except (OSError, ValueError, KeyError, TypeError) as ex:
        errors.append(f'cannot check recipe: {ex}')
    return errors


def check_entries(generator):
    """Check generator Python entry modules by path, without importing them."""
    try:
        manifest = tomllib.loads((generator / 'generator.toml').read_text())
        errors = []
        for name, entry in manifest.get('entry', {}).items():
            module = entry.split(':', 1)[0]
            path = generator / 'src' / (module.replace('.', '/') + '.py')
            if not path.is_file(): errors.append(f'entry {name}: module {module!r} does not exist')
        return errors
    except (OSError, ValueError, TypeError) as ex:
        return [f'cannot check entry modules: {ex}']
