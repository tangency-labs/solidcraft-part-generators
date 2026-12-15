"""Lint committed check records against the current ordering-code list."""
from collections import Counter

from runtime import provenance


def problems(g):
    """Return generator/version/code diagnostics, using provenance's naming and levels."""
    codes = g.codes()
    valid = [c for c in codes if c.valid]
    expected = Counter(c.name for c in valid)
    invalid = Counter(c.code for c in codes if not c.valid)
    level, _ = provenance.badge(g)
    out = []
    for ver in provenance.check_versions(g):
        directory = g.dir / "checks" / ver

        def report(code, message):
            out.append(f"{g.id}: checks/{ver}: {code}: {message}")

        for c in valid:
            if expected[c.name] != 1:
                report(c.code, f"multiple codes.txt entries share record {c.name}.txt")
            if not (directory / (c.name + ".txt")).is_file():
                report(c.code, f"missing record {c.name}.txt")
        for record in sorted(directory.glob("*.txt")):
            if record.name == "_invalid.txt":
                continue
            if record.stem not in expected:
                report(record.stem, "orphan record (not a valid codes.txt entry)")
            if level in provenance.LEVELS and any(
                line.startswith("FAIL") for line in record.read_text().splitlines()
            ):
                code = next((c.code for c in valid if c.name == record.stem), record.stem)
                report(code, f"FAIL row in {level} generator record {record.name}")
        refusal = directory / "_invalid.txt"
        actual = Counter()
        if refusal.is_file():
            for line in refusal.read_text().splitlines():
                if line.strip():
                    actual[line.split("\t", 1)[0]] += 1
        for code in sorted(invalid.keys() | actual.keys()):
            if invalid[code] != actual[code]:
                report(code, f"_invalid.txt has {actual[code]} entries; expected {invalid[code]}")
    return out
