"""Summarize unpacked spec-check text reports without loading generators."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import sys

ROW = re.compile(r'^\s*(PASS|FAIL|CONFLICT|GAP)\s+(.+?)\s+spec\s+(.*?)\s+got\s+(.*?)\s+[^\[]*\[([^]]*)\]')
VERSION = re.compile(r'^\d+\.\d+\.\d+(?:[-+].*)?$')


def artifact_version(name):
    """The SolidCraft version of a folder named spec-checks-sc-<version>, with -part<n> when the run had several jobs; else None."""
    version = re.sub(r'-part\d+$', '', name.removeprefix('spec-checks-sc-'))
    return version if VERSION.fullmatch(version) else None


def cell(value):
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('`', '&#96;').replace('\n', ' ')


def location(path):
    parts = path.parts
    for i, part in enumerate(parts):
        if part == 'checks' and i >= 3 and i + 1 < len(parts) and VERSION.fullmatch(parts[i+1]):
            return '.'.join(parts[i-3:i]), parts[i+1]
    return None


def report(folder, full=False):
    totals = defaultdict(lambda: [set(), set()])
    failures = defaultdict(list)
    errors = defaultdict(set)
    for path in sorted(folder.rglob('*.txt')):
        loc = location(path.relative_to(folder))
        if not loc:
            continue
        gen, ver = loc
        text = path.read_text(encoding='utf-8')
        if path.name == '_invalid.txt':
            totals[loc][0].update('!' + line.split('\t', 1)[0] for line in text.splitlines() if line.strip())
            continue
        header = re.search(r'^== (.+)$', text, re.M)
        code = header[1] if header else path.stem
        rows = [m for line in text.splitlines() if (m := ROW.match(line))]
        if not rows or not re.search(r'^\d+/\d+ passed', text, re.M):
            raise ValueError(f'incomplete check record: {path.relative_to(folder)}')
        failed = any(m[1] == 'FAIL' for m in rows)
        totals[loc][int(failed)].add(code)
        for m in rows:
            if m[1] == 'FAIL':
                failures[gen, m[2]].append((ver, code, m[3], m[4], m[5]))
    # tools/check prints insertion/build exceptions only to stdout. Saved logs
    # retain those diagnostics; never infer an error from an absent report.
    for path in sorted(folder.rglob('*.log')):
        ver = next((v for p in path.parts if (v := artifact_version(p))), 'unknown')
        gen = None
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.startswith('## '):
                gen = line[3:].strip()
            match = re.match(r'^FAIL\s+([^\s:]+): (.+)$', line)
            if gen and match:
                errors[gen, match[2]].add((ver, match[1]))
                if match[1] != gen:
                    totals[gen, ver][1].add(match[1])
    lines = ['# Spec check summary', '', '| Generator | SolidCraft | Passed codes | Failed codes |',
             '| --- | --- | ---: | ---: |']
    for (gen, ver), (passed, failed) in sorted(totals.items()):
        lines.append(f'| {cell(gen)} | {cell(ver)} | {len(passed - failed)} | {len(failed)} |')
    if not totals:
        lines.append('No check records found.')
    lines += ['', '## Failed checks']
    for (gen, name), records in sorted(failures.items()):
        versions = sorted(v for g, v in totals if g == gen)
        # Collapse identical code sets across versions, even when measurements differ.
        groups = defaultdict(list)
        for ver in versions:
            codes = tuple(sorted({r[1] for r in records if r[0] == ver}))
            if codes:
                groups[codes].append(ver)
        for codes, affected in groups.items():
            example = next(r for r in sorted(records) if r[0] in affected and r[1] == codes[0])
            scope = 'all versions' if affected == versions else ', '.join(affected)
            lines += ['', f'### {cell(gen)}: {cell(name)} ({cell(scope)})',
                      f'{len(codes)} code(s) affected. Example ({cell(example[0])}): {cell(example[1])}; expected {cell(example[2])}; measured {cell(example[3])}; source page [{cell(example[4])}].',
                      'Codes: ' + ', '.join(map(cell, codes))]
    if not failures:
        lines.append('None.')
    lines += ['', '## Models that could not be built']
    for (gen, error), codes in sorted(errors.items()):
        lines += ['', f'### {cell(gen)}: {cell(error)}',
                  'Codes: ' + ', '.join(f'{cell(c)} (SC {cell(v)})' for v, c in sorted(codes))]
    if not errors:
        lines.append('No build errors recorded. Missing reports cannot identify build failures; include saved job .log files to summarize them.')
    if not full and len(lines) > 150:
        lines = lines[:148] + ['', 'Report truncated at 150 lines; use --full for everything.']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--full', action='store_true', help='show every group (default: at most 150 lines)')
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error('folder must be an unpacked artifact directory')
    try:
        print(report(args.folder, args.full), end='')
    except (OSError, ValueError) as ex:
        print(f'check-summary: {ex}', file=sys.stderr)
        return 1
    return 0
