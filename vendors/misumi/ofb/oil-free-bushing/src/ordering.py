"""Single ordering-table router; membership does not establish model coverage."""
import re

from . import bronze, flange, straight
from .refusals import refuse_economy

# Printed type names, not an assertion that every suffix is an orderable code.
# Printed US chapter types without recipes; size and option validity is not claimed.
NOT_MODELLED = {
    'MPBR': '444',
    'MPBRU': '444',
    'MPBP': '444',
    'MPBPU': '444',
    'MPFZ': '445',
    'MPFZU': '445',
    'MPIZ': '448',
    'MPITZ': '448',
    'MPCZ': '448',
    'MPCTZ': '448',
    'MPWZ': '448',
    'MPWTZ': '448',
    'SHTZ': '450',
    'SHTNZ': '450',
    'MPNT': '450',
    'MPNTW': '450',

    'MPGZ': '446', 'MPSZ': '446', 'MPKZ': '446',
    'MPTP': '447', 'MPTNP': '447',
    'MDZB': '460', 'MDZF': '460', 'MDZW': '460',
    'BFLB': '461', 'MDRA': '461', 'MDRAW': '461',
}
READERS = {
    **dict.fromkeys(('MPBZ', 'MPBZU'), straight.catalogue),
    **dict.fromkeys(('SHBZ', 'SHBR', 'SHFZ'), bronze.catalogue),
    **dict.fromkeys(('MPTZ', 'MPTSZ', 'MPTNZ'), flange.catalogue),
}


def catalogue(code):
    """Preserve family-specific ordering rules and Economy refusal priority."""
    normal = code.strip().upper()
    refuse_economy(normal)
    match = re.match(r'^([A-Z]+)(?=[0-9]|$)', normal)
    kind = match[1] if match else ''
    if kind in NOT_MODELLED:
        raise ValueError(f'{kind}: valid type, not modeled (2019 US p.{NOT_MODELLED[kind]}); size and options not validated')
    if kind not in READERS:
        raise ValueError('unknown oil-free bushing type in the prepared 2019 US ordering tables')
    return READERS[kind](normal)


def samples():
    """Every transcribed combination, with no duplicate reader ownership."""
    return straight.samples() + bronze.samples() + flange.samples()
