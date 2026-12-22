"""Registered routing for US recipes and independent measurements."""
from dataclasses import dataclass

from runtime import hyphen
from runtime.check import run_measure

from . import ordering
from .refusals import NotPrinted


@dataclass(frozen=True)
class Part:
    code: str
    spec: dict


def parse(code, **opts):
    if opts:
        raise ValueError('no ordering alterations are listed for these US types')
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code):
    spec = ordering.catalogue(code)
    return Part(code.strip().upper(), spec)


def check(part, design, out):
    from . import check as straight_check, bronze_check, round_check
    kind = part.spec['type']
    if kind in ('SHBZ', 'SHBR', 'SHFZ', 'MPGZ'):
        return bronze_check.check(part, design, out, measure=run_measure)
    if kind == 'MPTSZ':
        from .square_check import check
        return check(part, design, out, measure=run_measure)
    if kind in ('MPKZ', 'MPTZ', 'MPTNZ', 'SHTZ', 'SHTNZ', 'MPTP', 'MPTNP'):
        return round_check.check(part, design, out, measure=run_measure)
    return straight_check.check(part, design, out, measure=run_measure)
