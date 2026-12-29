"""Compare the mass a catalog page prints with the mass of the drawn part (tools/mass-compare): volume times the density of the printed
material. A second, independent look at a shape, and evidence only: a difference is never a PASS or FAIL row and never changes a shape by
itself. It says where to read the page again.

The volume comes from the newest committed check record where the map names a record line, else from the recipe (runtime/recipe_volume.py).
No SolidCraft and no network. Densities are in runtime/densities.csv, with their source.

`runtime/mass_maps/<generator id>.toml` says which data cell prints the mass and which body is made of what. `none.toml` beside them names,
with a reason, every generator whose page prints no mass. A generator in neither is reported.

    [[part]]                                  # every group is tried on every valid code of codes.txt that has no options
    what = "nut"                              # optional: which part of the page this group is
    designs = "mssr-*"                        # optional: only these designs
    codes = 'MSSRN(?P<no>\\d+)'                # the codes it fits, whole; the groups are names in formulas, as are `row` and `design`
    data = "masses.csv"                       # the table in data/ (also a list, or the other forms of runtime/row_check.py)
    key = "{key}"                             # made from a data row (the default) ...
    find = "{no}"                             # ... and equal to this, made from the code
    where = "label == 'block_kg'"             # optional: only the data rows this is true for
    also = ["MSSRN{key}"]                     # optional: codes, made from a data row, to try for the rows no code of codes.txt reaches. One the
                                              # code reader refuses leaves the row on the unread list. Not with `record`: they have none
    printed = "nut_g"                         # a formula of data columns; "mass_{type}" is filled first. The cell may be a range, "10-14":
                                              # the nearest end counts. An empty cell is listed as a missing mass, never compared
    unit = "g"                                # g, kg, g/m, kg/m or g/100mm
    length = "L"                              # per length only: the drawn length in mm; part.NAME is a parameter of the recipe
    record = "volume of the nominal shape"    # optional: add up `got` on the lines of the check record that say this (all must PASS) ...
    area = true                               # ... which is a cross-section in mm2
    material = "brass"                        # a row of densities.csv for the whole part, or:
    limit = 5                                 # percent; 10 without it. 5 for plain blocks and brackets
    why = "Hollow, declared: ..."             # what explains the lines over the limit, read from the page. "Open: ..." if nothing does yet
    [part.bodies]                             # body name (* allowed) = material
    "Nut" = "PPS resin"                       # an entry that fits no body of any code is an error too: that body is not in the part
    [part.skip]                               # body name = why the printed mass leaves it out. A body in neither is an error
    "Screw" = "its own line"
"""
from __future__ import annotations
import csv
import fnmatch
import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

from runtime import recipe_volume, row_check
from runtime.row_check import MapError, evaluate, fill, text

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / 'runtime' / 'mass_maps'
DENSITIES = ROOT / 'runtime' / 'densities.csv'
UNITS = {'g': 1.0, 'kg': 1000.0, 'g/m': 1.0, 'kg/m': 1000.0, 'g/100mm': 10.0}          # to grams, or grams per meter
PER_LENGTH = ('g/m', 'kg/m', 'g/100mm')
KEYS = {'what', 'designs', 'codes', 'data', 'key', 'find', 'where', 'also', 'printed', 'unit', 'length', 'record', 'area', 'material', 'bodies', 'skip',
        'limit', 'why'}
EXTRA = 'the code is not in codes.txt, so no check record covers it'
NEEDED = ('codes', 'data', 'find', 'printed', 'unit')
LIMIT = 10
COLUMNS = ('generator', 'part', 'row', 'code', 'codes', 'printed', 'computed', 'unit', 'difference_percent', 'lowest_percent', 'highest_percent',
           'limit_percent', 'over', 'volume_from', 'source', 'page', 'why', 'note')
WRONG = (ValueError, LookupError, TypeError, ArithmeticError, OSError)      # MapError and Unsupported are ValueErrors


@dataclass
class Line:
    """One printed mass: the code furthest from it, and the span over all codes that share it."""
    generator: str
    what: str
    row: str
    code: str
    printed: str
    computed: float                # in `unit`
    unit: str
    difference: float              # percent of the printed mass, + for a drawn part that is heavier
    lowest: float
    highest: float
    codes: int
    limit: float
    volume_from: str
    source: str
    page: str
    why: str
    note: str = ''                 # what the volume leaves out or simplifies, as the volume code says

    @property
    def over(self):
        return abs(self.difference) > self.limit

    @property
    def open(self):
        """Over the limit, and nothing on the page explains it yet."""
        return self.over and (not self.why or self.why.startswith('Open'))

    def cells(self):
        return (self.generator, self.what, self.row, self.code, self.codes, self.printed, format(self.computed, '.4g'), self.unit,
                format(self.difference, '+.1f'), format(self.lowest, '+.1f'), format(self.highest, '+.1f'), format(self.limit, 'g'),
                'yes' if self.over else 'no', self.volume_from, self.source, self.page, self.why if self.over else '', self.note)


@dataclass
class Result:
    generator: str
    lines: list = field(default_factory=list)
    missing: list = field(default_factory=list)        # (part, row, code): the page prints no mass for this row
    unread: list = field(default_factory=list)         # (table, rows no code of codes.txt reaches)
    outside: list = field(default_factory=list)        # valid codes no group of the map covers: nothing is said about their mass
    errors: list = field(default_factory=list)


def densities(path=DENSITIES):
    with open(path, newline='') as stream:
        return {row['material']: float(row['g_cm3']) for row in csv.DictReader(stream)}


def load_map(generator_id, known, maps=MAPS):
    """The [[part]] groups of a generator, checked; an empty list without a map."""
    path = Path(maps) / (generator_id + '.toml')
    if not path.is_file():
        return []
    found = tomllib.loads(path.read_text())
    if set(found) != {'part'}:
        raise MapError(f'{path.name}: only [[part]] groups belong here')
    for number, part in enumerate(found['part'], 1):
        where = f'{path.name}, group {number}'
        if set(part) - KEYS:
            raise MapError(f'{where}: unknown key {sorted(set(part) - KEYS)[0]!r}')
        if lacking := [key for key in NEEDED if key not in part]:
            raise MapError(f'{where}: no {lacking[0]!r}')
        if part['unit'] not in UNITS:
            raise MapError(f'{where}: unknown unit {part["unit"]!r}')
        if ('material' in part) == ('bodies' in part):
            raise MapError(f'{where}: give either material or [part.bodies]')
        if 'record' in part and 'material' not in part:
            raise MapError(f'{where}: a record is one volume and needs one material')
        if 'record' in part and 'also' in part:
            raise MapError(f'{where}: a code of `also` has no check record')
        if part.get('area') and ('record' not in part or part['unit'] not in PER_LENGTH):
            raise MapError(f'{where}: area belongs to a record and a mass per length')
        if part['unit'] in PER_LENGTH and not part.get('area') and 'length' not in part:
            raise MapError(f'{where}: a mass per length needs the drawn length')
        named = list(part.get('bodies', {}).values()) + ([part['material']] if '{' not in part.get('material', '{') else [])
        if unknown := [name for name in named if name not in known]:
            raise MapError(f'{where}: no density for {unknown[0]!r}')
        if any(not str(reason).strip() for reason in part.get('skip', {}).values()):
            raise MapError(f'{where}: an entry of skip has no reason')
    return found['part']


def load_none(maps=MAPS):
    """{generator id: why its page gives no mass to compare}"""
    path = Path(maps) / 'none.toml'
    found = tomllib.loads(path.read_text())['none'] if path.is_file() else {}
    if empty := [name for name, reason in found.items() if not str(reason).strip()]:
        raise MapError(f'{path.name}: {empty[0]} has no reason')
    return found


def recorded(folder, name, line):
    """The sum of `got` on the lines that say `line` in this code's check record of the newest SolidCraft version (checks/<version>/). A record
    without such a line, or with one that did not pass, has no volume to use: a part of the sum would look like a lighter part."""
    versions = [p for p in (folder / 'checks').glob('*') if re.fullmatch(r'\d+\.\d+\.\d+', p.name)]
    for version in sorted(versions, key=lambda p: tuple(map(int, p.name.split('.'))), reverse=True):
        path = version / f'{name}.txt'
        if path.is_file():
            said = re.findall(rf'^[A-Z]+\s[^\n]*?(?:{line})[^\n]*', path.read_text(), re.M)
            got = [re.match(r'PASS\s.*?\sgot\s+([\d.]+)(?=\s|$)', text) for text in said]
            if not all(got):
                raise MapError(f'check record {version.name}: {line!r} did not pass')
            if got:
                return sum(float(found[1]) for found in got)
            break
    raise MapError(f'no check record says {line!r}')


class Compare:
    def __init__(self, generator, reader, maps=MAPS, known=None):
        self.generator, self.reader = generator, reader
        self.density = densities() if known is None else known
        self.map = load_map(generator.id, self.density, maps)
        self.data = row_check.Data(generator)
        self.result = Result(generator.id)
        self.recipes, self.models, self.known, self.used = {}, {}, {}, set()

    def model(self, design, row, sent):
        """-> (recipe parameters, {body: mm3}, notes), once for every shape."""
        mark = design, row, json.dumps(sent, sort_keys=True, default=str)
        if mark not in self.models:
            if design not in self.recipes:
                paths = sorted((self.generator.dir / 'parametric' / design).glob('*.recipe.json'))
                if len(paths) != 1:
                    raise MapError(f'design {design}: {len(paths)} recipes')
                self.recipes[design] = json.loads(paths[0].read_text())['commands']
            made = recipe_volume.Model(self.recipes[design], row, sent)
            self.models[mark] = made.values, made.volumes(known=self.known), '; '.join(sorted(made.notes))
        return self.models[mark]

    def weigh(self, part, volumes, names):
        """Grams of the bodies the printed mass includes."""
        if 'material' in part:
            whole = fill(part['material'], names)
            if whole not in self.density:
                raise MapError(f'no density for {whole!r}')
        total, used = 0.0, 0
        for body, volume in volumes.items():
            entry = row_check.pattern(body, part.get('bodies', {}))
            if entry is None and row_check.pattern(body, part.get('skip', {})):
                continue
            if entry is None and 'material' not in part:
                raise MapError(f'body {body!r} is in neither bodies nor skip')
            self.used.add((id(part), entry))
            total += volume / 1000 * self.density[part['bodies'][entry] if entry else whole]
            used += 1
        if not used:
            raise MapError('no body is weighed')
        return total

    def one(self, part, line, found):
        """-> (row name, data row, formula, printed text, printed and computed in grams or grams per meter, note), or None if the group is not
        for this code."""
        design, row, sent = found
        fits = re.fullmatch(part['codes'], line.code)
        if not fits or not fnmatch.fnmatchcase(design, part.get('designs', '*')):
            return None
        names = {**{k: v or '' for k, v in fits.groupdict().items()}, 'row': row, 'design': design}
        wanted = fill(part['find'], names)
        cells = self.data.find(part, names)
        if cells is None:
            raise MapError(f'{part["data"]}: no row {wanted}')
        names = {**cells, **names}
        volumes, note = {}, ''
        if 'record' not in part:
            names['part'], volumes, note = self.model(design, row, sent)
        formula = fill(part['printed'], names)
        try:
            printed = text(evaluate(formula, names)).strip()
        except MapError:
            if not any(cells.get(name) == '' for name in re.findall(r'[A-Za-z_]\w*', formula)):
                raise
            printed = ''                                               # arithmetic on an empty cell
        if not printed:
            return wanted, cells, formula, '', None, None, ''
        if not re.fullmatch(r'[\d.]+(?:-[\d.]+)?', printed):
            raise MapError(f'{wanted}: printed mass {printed!r} is no number')
        if 'record' in part:
            size = recorded(self.generator.dir, line.name, part['record'])
            mass = self.weigh(part, {'record': size}, names) * (1000 if part.get('area') else 1)       # mm2 is mm3 per mm
        else:
            mass = self.weigh(part, volumes, names)
            if part['unit'] in PER_LENGTH:
                mass *= 1000 / float(evaluate(part['length'], names))
        ends = [float(end) * UNITS[part['unit']] for end in printed.split('-')]
        if not ends[0] > 0:
            raise MapError(f'{wanted}: printed mass {printed!r}')
        return wanted, cells, formula, printed, min(max(mass, ends[0]), ends[-1]), mass, note

    def run(self):
        read, reached, covered = {}, {}, set()
        lines = [line for line in self.generator.codes() if line.valid and not line.opts]
        for part in self.map:
            groups, listed, what = {}, set(), part.get('what', '')
            table = json.dumps(part['data']), part.get('key', '{key}'), part.get('where')
            missing, wrong = len(self.result.missing), len(self.result.errors)
            for line in [*lines, *self.more(part, lines)]:
                extra = line.name is None                                  # these come last
                if not re.fullmatch(part['codes'], line.code):
                    continue
                if line.code not in read:
                    try:
                        read[line.code] = self.reader(self.generator.dir, line.code)
                        if not read[line.code] and not extra:
                            raise MapError('no code reader accepts this code')
                    except WRONG as error:
                        read[line.code] = []
                        self.result.errors.append(f'{line.code}: {error}')
                for found in read[line.code]:
                    try:
                        one = self.one(part, line, found)
                    except WRONG as error:
                        covered.add(line.code)
                        self.result.errors.append(f'{what + ", " if what else ""}{line.code}: '
                                                  f'{error if isinstance(error, ValueError) else f"{type(error).__name__} {error}"}')
                        continue
                    if one is None:
                        continue
                    wanted, cells, formula, printed, near, mass, note = one
                    if extra:
                        if (wanted, printed) in listed:
                            continue
                        note = '; '.join(filter(None, (note, EXTRA)))
                    else:
                        listed.add((wanted, printed))
                    covered.add(line.code)
                    reached.setdefault((*table, formula), (part, set()))[1].add(wanted)
                    if not printed:
                        if (what, wanted) not in [entry[:2] for entry in self.result.missing]:
                            self.result.missing.append((what, wanted, line.code))
                        continue
                    groups.setdefault((wanted, printed), []).append((100 * (mass / near - 1), line.code, mass, cells, note))
            if not groups and (missing, wrong) == (len(self.result.missing), len(self.result.errors)):
                self.result.errors.append(f'{what or part["codes"]}: no code of codes.txt reaches this group')
            for entry in part.get('bodies', {}) if groups else ():
                if (id(part), entry) not in self.used:
                    self.result.errors.append(f'{what + ", " if what else ""}{entry!r} of bodies fits no body of any code')
            for (wanted, printed), found in groups.items():
                worst = max(found, key=lambda entry: abs(entry[0]))
                self.result.lines.append(Line(
                    self.generator.id, what, wanted, worst[1], printed, worst[2] / UNITS[part['unit']], part['unit'], worst[0],
                    min(entry[0] for entry in found), max(entry[0] for entry in found), len(found), part.get('limit', LIMIT),
                    'check record' if 'record' in part else 'recipe', worst[3].get('source') or worst[3].get('cite', ''), worst[3].get('page', ''), part.get('why', ''),
                    '; '.join(dict.fromkeys(entry[4] for entry in found if entry[4]))))
        for (*_, formula), (part, seen) in reached.items():
            left = {name: printed for name, printed in self.printing(part, formula) if name not in seen}
            if rows := [name for name, printed in left.items() if printed]:
                self.result.unread.append((f'{_files(part["data"])} ({formula})', rows))
            self.result.missing += [(part.get('what', ''), name, '') for name, printed in left.items() if not printed]
        self.result.outside = [line.code for line in lines if line.code not in covered and read.get(line.code) != []]
        return self.result


    def more(self, part, lines):
        """The codes `also` makes from the data rows, without those codes.txt lists."""
        rows = [row for row in self.data.rows(part['data']) if not part.get('where') or evaluate(part['where'], row)] if part.get('also') else []
        made = dict.fromkeys(fill(template, row) for row in rows for template in part['also'])
        return [SimpleNamespace(code=code, name=None) for code in made if code not in {line.code for line in lines}]

    def printing(self, part, formula):
        """(name, whether it prints a mass) of every data row, for this formula."""
        for row in self.data.rows(part['data']):
            if part.get('where') and not evaluate(part['where'], row):
                continue
            try:
                printed = bool(text(evaluate(formula, row)).strip())
            except MapError:                       # it needs the code or the recipe too, or a cell is empty
                printed = not any(row.get(name) == '' for name in re.findall(r'[A-Za-z_]\w*', formula))
            yield fill(part.get('key', '{key}'), row), printed


def _files(source):
    return ' + '.join(source) if isinstance(source, list) else source


def compare(generator, reader, maps=MAPS, known=None):
    return Compare(generator, reader, maps, known).run()


def unlisted(ids, maps=MAPS):
    """-> (generators in neither a map nor none.toml, entries of the maps folder that name no such generator, or name one twice)"""
    none, mapped = load_none(maps), {path.stem for path in Path(maps).glob('*.toml')} - {'none'}
    return sorted(set(ids) - mapped - set(none)), sorted(((mapped | set(none)) - set(ids)) | (mapped & set(none)))


def table(results):
    """The tab-separated table, header first: every printed mass, and `missing` under `over` for a row without one."""
    rows = [cells for result in results for cells in (
        *(line.cells() for line in result.lines),
        *({'generator': result.generator, 'part': what, 'row': row, 'code': code, 'over': 'missing'} for what, row, code in result.missing))]
    rows = [[row.get(column, '') for column in COLUMNS] if isinstance(row, dict) else row for row in rows]
    clean = [[re.sub(r'\s+', ' ', str(cell)) for cell in row] for row in rows]
    return ''.join('\t'.join(row) + '\n' for row in [COLUMNS, *clean])
