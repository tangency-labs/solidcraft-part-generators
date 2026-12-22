"""Released against current HIWIN code readers: which codes did a released version accept that are refused now, and which page forbids them.

    python3 -m tests.hiwin_code_audit [generator ...] [--quick]

Every combination of block (or rail), block count, suffix and dust protection is read on a few rail lengths, and every combination of block,
protection and count on the lengths around each limit (rail minimum and maximum, blocks touching, blocks with the released 10 mm gap, with
the grease fitting G and with G plus 5 mm). Each code goes through the released reader, the current reader and the current checker. The script
fails when the current reader and checker disagree, when a newly refused code gets two different messages, or when a refusal is not listed
in PRINTED with the page that forbids it.
"""
import importlib
import itertools
import math
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

from tests import hiwin_rhai as rhai

DUST = ('', '+ZZ', '+DD', '+KK')
NUMERALS = ('', 'I', 'II', 'III', 'IV', 'V', 'IX', 'X', 'XII', 'IIII', 'VX')


@dataclass(frozen=True)
class Generator:
    folder: str
    commit: str                 # the released version: tag <id>/v<version>
    version: str
    checker: str
    printed: dict = field(default_factory=dict)      # part of the refusal -> (kind of code, the printed page that forbids it)


GENERATORS = {
    'hg': Generator('vendors/hiwin/hg/guideway', '2f3fa0bfe366efb63077d3fb39b3e1a266737d62', '0.1.0', 'catalogue', {
        'below the catalog minimum 100 mm': ('rail under 100 mm (no set fits one that short)', 'p.24 Table 2-1-1'),
        'blocks with their dust protection and E2 unit are longer than this rail': (
            'set whose blocks with ZZ, DD, KK or E2 are longer than the rail', 'p.34 Table 2-1-20; p.213 section 2-13-7 table (1)')}),
    'eg': Generator('vendors/hiwin/eg/guideway', '6d24895e0899aec047dd7b45a6cbcb32ff57d233', '0.1.0', 'catalogue'),
    'qe': Generator('vendors/hiwin/qe/guideway', '61e0cf444199d3001a5e0c7c4119128b1d7cc575', '0.1.0', 'guideway'),
    'we': Generator('vendors/hiwin/we/guideway', 'dfa40d456d2d94b53b72d566997a3d7db5bdf122', '0.1.5', 'catalogue'),
    'mg': Generator('vendors/hiwin/mg/rail-set', 'ca06ca5bd83c7632fac4cf249239bfb9439e87ad', '0.1.6', 'catalogue', {
        'light clearance ZF is offered with normal accuracy C only': ('ZF with accuracy H or P', 'p.81 Table 2-4-6'),
        'the shortest MGN rail is 30 mm': ('set with a rail under 30 mm', 'p.79 Table 2-4-1')}),
    'qh': Generator('vendors/hiwin/qh/guideway', 'dfa40d456d2d94b53b72d566997a3d7db5bdf122', '0.1.8', 'guideway'),
    'qw': Generator('vendors/hiwin/qw/guideway', 'f13ca689cae430f2ca38a98d848d774a06536476', '0.1.2', 'catalogue'),
}


def checker(name):
    generator = GENERATORS[name]
    return importlib.import_module(generator.folder.replace('/', '.') + '.src.' + generator.checker)


def blocks(name):
    """-> {block code: (length without dust protection, G)}."""
    module = checker(name)
    if name == 'hg':
        return {key: (module._ORDERED_LENGTH[key[3:6]]['SS'], value) for key, value in module._GREASE.items() if key[:3] != 'HGR'}
    if name == 'eg':
        return {f'EG{kind}{size}{load}{mount}': (module.block_dims(kind, size, load, mount)['L'],
                                              float((module._EGH if kind == 'H' else module._EGW)[size]['G']))
                for kind, mounts in (('H', 'A'), ('W', 'AB')) for size in module.SIZES for load in 'SC' for mount in mounts}
    if name == 'qe':
        return {key: (float(row['L']), float(row['G'])) for key, row in module.BLOCKS.items()}
    if name == 'we':
        return {key: (float(row['L']), float(row['G'])) for key, row in module.BLOCKS.items()}
    if name == 'mg':
        return {'MGN' + size + kind: (row['L'], module.LOOK[size, kind]['G'] or 0.0) for (size, kind), row in module.BLOCKS.items()}
    if name == 'qh':
        return {key: (module.overall_length(key, ''), float(row['G'])) for key, row in module.BLOCKS.items()}
    parts = {key: module.recognize(key + 'ZAC') for key in module.BLOCK_PATTERNS}
    return {key: (part.block_length, float(part.spec['G'])) for key, part in parts.items()}


def protected(name, key, dust):
    """Block lengths with the dust protection, as printed (standard and, where printed, maximum)."""
    module, option = checker(name), dust.strip('+') or 'SS'
    if name == 'hg':
        row = module._ORDERED_LENGTH[key[3:6]]
        return (row[('E2_' if 'E2' in option else '') + (next((x for x in ('ZZ', 'DD', 'KK') if x in option), 'SS'))],)
    if name == 'qe':
        row = module.PROTECTION[f'QE{key[3:6]}:{option}']
        return float(row['L']), float(row['L_max'])
    if name == 'we':
        row = module.PROTECTION[int(key[3:5])]
        return float(row[option]), float(row[option + '_max'])
    if name == 'qh':
        return (module.overall_length(key, dust.strip('+')),)
    if name == 'qw':
        return (module.recognize(key + 'ZAC' + dust).block_length,)
    return (blocks(name)[key][0],)


def suffixes(name):
    if name == 'mg':
        return [a + b + c + d for a, b, c, d in itertools.product(('', 'ZF', 'Z0', 'Z1'), ('', 'C', 'H', 'P'), ('', 'M', 'HC', 'NC'), NUMERALS)]
    materials = ('',) if name in ('we', 'qw') else ('', 'M')
    preloads, accuracies = ('Z0', 'ZA', 'ZB'), ('C', 'H', 'P', 'SP', 'UP')
    if name in ('hg', 'eg'):
        preloads, accuracies = ('', *preloads), ('', *accuracies)
    return [''.join(parts) for parts in itertools.product(preloads, accuracies, materials, NUMERALS)]


def options(name):
    if name == 'hg':
        return (*DUST, '+E2', '+ZZ+E2', '+DD+E2', '+KK+E2', '+SE', '+KK/SE', '+RC', '+SH', '+ZW')
    return {'eg': ('', '+ZZ'), 'mg': ('',)}.get(name, (*DUST, '+RC', '+KK+RC'))


def grammar(name, quick):
    """Every suffix, and every option on some suffixes, for blocks alone, single-block and two-block sets."""
    found = list(blocks(name))
    keys = found[::max(1, len(found) // (2 if quick else 4))]
    step = 60 if name in ('hg', 'eg', 'qh') else 1
    tails = suffixes(name)
    some = tails[::max(1, len(tails) // 12)] + ['ZAC']
    for key, tail, option in itertools.product(keys, tails, options(name)):
        if option and tail not in some:
            continue
        if name != 'mg':
            yield key + tail + option
        for count, length in ((1, 480 + step), (2, 640)):
            yield f'{key}{count}R{length}{tail}{option}'


def lengths(name, key, dust, count):
    standard, fitting = blocks(name)[key]
    ends = {100.0, 30.0, 4000.0, 2000.0}
    for size in {standard, *protected(name, key, dust)}:
        ends |= {count * size + (count - 1) * gap for gap in (0, 10, fitting, fitting + 5)}
        ends |= {count * (size + fitting)}
    around = (-1, 0, 1)
    values = {math.floor(end) + d for end in ends for d in around}
    if name == 'qh':                    # rails are whole pitches: every length that has a hole pattern
        rail = checker(name).RAILS[key[3:5]]
        first, pitch = 2 * float(rail['E']), float(rail['P'])
        values |= {int(first + pitch * round((end - first) / pitch + d)) for end in ends for d in (-1, 0, 1)}
    return sorted(v for v in values if v > 0)


def fit(name, quick):
    """Every block, dust protection and count around each length limit."""
    keys = list({(name == 'eg' and key[:3], key[3:5], size): key for key, size in blocks(name).items()}.values())     # one per length and G
    dusts = {'hg': options('hg')[:10], 'eg': ('',), 'mg': ('',)}.get(name, DUST)
    tail = 'Z0C' if name == 'mg' else 'ZAC'
    for key, dust, count in itertools.product(keys[::3] if quick else keys, dusts, (1, 2) if quick or name == 'eg' else (1, 2, 3, 4)):
        for length in lengths(name, key, dust, count):
            yield f'{key}{count}R{length}{tail}{dust}'
    if name in ('hg', 'eg'):
        rails = checker(name).SIZES
        for size, length, tail in itertools.product(rails, (20, 39, 40, 60, 99, 99.5, 100, 101, 160, 1000, 2000, 2001, 4000, 4001), ('', 'C', 'PM', 'H')):
            yield f'{name.upper()}R{size}R{length}{tail}'


def codes(name, quick=False):
    return list(dict.fromkeys(itertools.chain(grammar(name, quick), fit(name, quick))))


def judge(name, wanted):
    """-> [(code, accepted before, refusal now or None, the checker's refusal or None)]."""
    generator = GENERATORS[name]
    before, parse, out = rhai.released(generator.folder, generator.commit), checker(name).parse, []
    for code in wanted:
        old = rhai.read(before, code)[1] is None
        new = rhai.read(rhai.ROOT / generator.folder, code)[1]
        try:
            parse(code)
            own = None
        except ValueError as error:
            own = str(error)
        out.append((code, old, new, own))
    return out


def summary(name, rows):
    """-> (kinds of newly refused codes {(kind, page): [codes]}, number newly accepted, problems)."""
    generator, kinds, added, problems = GENERATORS[name], {}, [], []
    for code, old, new, own in rows:
        if (new is None) != (own is None):
            problems.append(f'{code}: reader {new or "accepts"}; checker {own or "accepts"}')
        if not old and new is None:
            added.append(code)
        if old and new is not None:
            reason = next((entry for text, entry in generator.printed.items() if text in new), None)
            if reason is None:
                problems.append(f'{code}: refused without a printed rule: {new}')
                continue
            if own != new:
                problems.append(f'{code}: the reader says {new!r}, the checker {own!r}')
            kinds.setdefault(reason, []).append(code)
    for reason in generator.printed.values():
        if reason not in kinds:
            problems.append(f'no code of the kind {reason[0]!r} was tried')
    return kinds, added, problems


def _task(job):
    return judge(*job)


def main():
    quick = '--quick' in sys.argv
    names = [a for a in sys.argv[1:] if a != '--quick'] or list(GENERATORS)
    failed = False
    with ProcessPoolExecutor(max_workers=4) as pool:
        work = {name: [(name, chunk) for all_codes in [codes(name, quick)] for chunk in (all_codes[i::4] for i in range(4))] for name in names}
        running = {name: [pool.submit(_task, job) for job in jobs] for name, jobs in work.items()}
        for name in names:
            rows = [row for future in running[name] for row in future.result()]
            kinds, added, problems = summary(name, rows)
            generator = GENERATORS[name]
            print(f'{name} {generator.version}: {len(rows)} codes, accepted before {sum(row[1] for row in rows)}, newly refused '
                  f'{sum(map(len, kinds.values()))}, newly accepted {len(added)} (such as {", ".join(added[:3]) or "none"})')
            for (kind, page), found in kinds.items():
                shapes = Counter(re.sub(r'R\d+(\.\d+)?', 'R#', code) for code in found)
                print(f'  refused now: {kind}: {page}; {len(found)} codes of {len(shapes)} shapes, such as {", ".join(sorted(found, key=len)[:3])}')
            for problem in problems[:10]:
                print('  PROBLEM', problem)
            failed |= bool(problems)
    raise SystemExit(int(failed))


if __name__ == '__main__':
    main()
