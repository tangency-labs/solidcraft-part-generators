"""Deterministic design tables from cited catalog rows."""
import csv
from pathlib import Path

def tables(design):
    if design not in ('qe-guideway', 'qe-assembly', 'qe-single-assembly',
                      'qe-3-assembly', 'qe-4-assembly'):
        raise ValueError(design)
    result = {}
    for name in ('blocks.csv', 'protection.csv', 'side_step.csv'):
        with (Path(__file__).resolve().parents[1]/'data'/name).open(newline='') as f:
            rows = list(csv.reader(f))
        # SolidCraft uses the first column as the lookup key, regardless of
        # its header. Reject invalid data before generating a broken package.
        if rows[0][0] != 'key':
            raise ValueError(f'{name}: first column must be key')
        seen = set()
        for row in rows[1:]:
            if not row[0] or row[0] in seen:
                raise ValueError(f'{name}: empty or repeated key {row[0]!r}')
            seen.add(row[0])
        result[name] = rows
    return result
