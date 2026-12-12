"""Exact-code migration evidence, independent of any design tables.

A product URL is evidence for an ordering code, never for its dimensions.
No automatic prefix removal: Economy Series codes remain unavailable.
"""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
with (DATA / 'migration.csv').open(newline='') as stream:
    MIGRATION = {row['code']: row for row in csv.DictReader(stream)}


def refusal(code):
    """Explain an Economy Series refusal; return None for other namespaces.

    An absent lookup must not invent a US equivalent. The eventual Rhai
    readers must apply the same rule before interpreting any size or option.
    """
    code = code.strip().upper()
    if not code.startswith(('E-', 'C-')):
        return None
    message = 'not sold on MISUMI US (2019 US catalogue)'
    row = MIGRATION.get(code)
    if row and row['standard_code']:
        message += '; US standard code: ' + row['standard_code']
    return message
