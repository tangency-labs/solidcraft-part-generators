"""Read ordering codes with a generator's code readers (generator.rhai) without SolidCraft: which configuration row a code builds and which
parameters the reader sends. The evaluator is the one the unit tests use (tests/hiwin_rhai.py). SolidCraft stays the authority; tools/check
reads the same codes with it."""
from __future__ import annotations
from tests import hiwin_rhai


def read(folder, code):
    """-> [(design, row, sent parameters)] of the designs that accept the code: one, or none for a refused code."""
    found = []
    for name, reader in hiwin_rhai.readers(folder).items():
        got = reader.parse(code)
        if got is not None and got[1] is None:
            found.append((name, str(got[0].get('configuration')), got[0].get('parameters') or {}))
    return found
