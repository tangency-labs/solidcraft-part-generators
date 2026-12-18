"""Conservative offline depth budget for QE readers; CI remains authoritative.

The shared estimator assigns four units per bracket and one per operator.
QE reserves two additional units per bracket (and rounds operator cost upward)
for method receivers and array elements, after CI rejected a nested method call
inside a returned array. This is a source budget, not Rhai's internal counter.
"""
from math import ceil
from pathlib import Path

from runtime.rhai_depth import depths

TOP_BUDGET = 12
FUNCTION_BUDGET = 14


def estimates(source):
    """Yield (line, conservative estimate, budget) for each expression line."""
    for line, depth, in_function in depths(source):
        yield line, ceil(depth * 1.5), FUNCTION_BUDGET if in_function else TOP_BUDGET


def violations(source):
    return [(line, depth, budget) for line, depth, budget in estimates(source)
            if depth > budget]


def main():
    failures = 0
    for reader in sorted(Path(__file__).resolve().parents[1].glob('parametric/**/*.rhai')):
        source = reader.read_text()
        rows = list(estimates(source))
        maximum = max((depth for _, depth, _ in rows), default=0)
        print(f'{reader.parent.name}/{reader.name}: maximum estimate {maximum}')
        for line, depth, budget in violations(source):
            print(f'  line {line}: estimate {depth} exceeds budget {budget}')
            failures += 1
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
