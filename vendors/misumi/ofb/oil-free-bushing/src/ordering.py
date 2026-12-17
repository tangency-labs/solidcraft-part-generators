"""Single ordering-table router; membership does not establish model coverage."""
import re

from . import bronze, bronze_flange, flange, straight
from .refusals import refuse_economy

# Printed type names, not an assertion that every suffix is an orderable code.
# Printed US chapter types without recipes; size and option validity is not claimed.
NOT_MODELLED = {
    'MFMSC': '451',
    'MFMSC-S': '451',
    'MFKSC': '451',
    'MFKSC-S': '451',
    'MFNSC': '451',
    'MFNSC-S': '451',
    'MFMWC': '451',
    'MFMWC-S': '451',
    'MFKWC': '451',
    'MFKWC-S': '451',
    'MFNWC': '451',
    'MFNWC-S': '451',
    'MFMS': '452',
    'MFMS-S': '452',
    'MFKS': '452',
    'MFKS-S': '452',
    'MFNS': '452',
    'MFNS-S': '452',
    'MFMW': '452',
    'MFMW-S': '452',
    'MFKW': '452',
    'MFKW-S': '452',
    'MFNW': '452',
    'MFNW-S': '452',
    'MFML': '452',
    'MFML-S': '452',
    'MFKL': '452',
    'MFKL-S': '452',
    'MFIMSC': '453',
    'MFIMSC-S': '453',
    'MFIKSC': '453',
    'MFIKSC-S': '453',
    'MFINSC': '453',
    'MFINSC-S': '453',
    'MFIMWC': '453',
    'MFIMWC-S': '453',
    'MFIKWC': '453',
    'MFIKWC-S': '453',
    'MFINWC': '453',
    'MFINWC-S': '453',
    'MFIMS': '454',
    'MFIMS-S': '454',
    'MFIKS': '454',
    'MFIKS-S': '454',
    'MFINS': '454',
    'MFINS-S': '454',
    'MFIMW': '454',
    'MFIMW-S': '454',
    'MFIKW': '454',
    'MFIKW-S': '454',
    'MFINW': '454',
    'MFINW-S': '454',
    'MFIML': '454',
    'MFIML-S': '454',
    'MFIKL': '454',
    'MFIKL-S': '454',
    'MFCMW': '455',
    'MFCMW-S': '455',
    'MFCKW': '455',
    'MFCKW-S': '455',
    'MFCNW': '455',
    'MFCNW-S': '455',
    'MFST': '455',
    'MFST-S': '455',
    'MPBA': '456',
    'MPCA': '456',
    'MPRA': '456',
    'MPSA': '456',
    'MHCTS': '457',
    'MHCTS-S': '457',
    'MHCTW': '457',
    'MHCTW-S': '457',
    'MHCAS': '457',
    'MHCAS-S': '457',
    'MHCAW': '457',
    'MHCAW-S': '457',
    'MHUTS': '458',
    'MHUTS-S': '458',
    'MHUTW': '458',
    'MHUTW-S': '458',
    'MHUAS': '458',
    'MHUAS-S': '458',
    'MHUAW': '458',
    'MHUAW-S': '458',
    'SMZ': '459',
    'SMZF': '459',
    'SMZH': '459',
    'MHSR': '459',
    'MFMS-DS': '452',
    'MFNS-DS': '452',
    'MFMW-DS': '452',
    'MFNW-DS': '452',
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
    'MPNT': '450',
    'MPNTW': '450',

    'MPSZ': '446',
    'MDZB': '460', 'MDZF': '460', 'MDZW': '460',
    'BFLB': '461', 'MDRA': '461', 'MDRAW': '461',
}
READERS = {
    'SHTZ': flange.catalogue,
    'SHTNZ': flange.catalogue,
    **dict.fromkeys(('MPBZ', 'MPBZU'), straight.catalogue),
    **dict.fromkeys(('SHBZ', 'SHBR', 'SHFZ', 'MPGZ'), bronze.catalogue),
    **dict.fromkeys(('MPTZ', 'MPTSZ', 'MPTNZ', 'MPKZ', 'MPTP', 'MPTNP'), flange.catalogue),
}


def catalogue(code):
    """Preserve family-specific ordering rules and Economy refusal priority."""
    normal = code.strip().upper()
    refuse_economy(normal)
    match = re.match(r'^([A-Z]+(?:-(?:DS|S))?)(?=[0-9]|$)', normal)
    kind = match[1] if match else ''
    if kind in NOT_MODELLED:
        raise ValueError(f'{kind}: valid type, not modeled (2019 US p.{NOT_MODELLED[kind]}); size and options not validated')
    if kind not in READERS:
        raise ValueError('unknown oil-free bushing type in the published 2019 US ordering tables')
    return READERS[kind](normal)


def samples():
    """Every transcribed combination, with no duplicate reader ownership."""
    from .g6_flange import samples as g6_samples
    return [kind + size + '-' + length for (kind, size), row in bronze.COPPER_SIZES.items() for length in row['lengths_mm'].split('|')] + g6_samples() + straight.samples() + bronze.samples() + flange.samples() + bronze_flange.samples()
