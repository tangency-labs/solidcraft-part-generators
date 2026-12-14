"""Preflight printed SHA edge treatments; not a measurement of a built part.

S303, 2019 US p.303 front and side views: the front top corners are R1;
the side foot shoulders are R1 and the side stem steps are C1. Both views
have perpendicular edges, so each round consumes r/tan(90/2) = r and each
45-degree chamfer consumes its printed leg length. No drawn length is used.
"""
import math
from .holder import read


def margins(family, spec, callouts=None):
    """Return unused straight lengths (mm) between printed edge treatments.

    A nonpositive margin means the requested treatments cannot fit. These
    necessary conditions do not prove fillet selection or recipe execution.
    The unprinted step inset and cast character remain outside this audit.
    """
    if family not in ('standard', 'wide'):
        raise ValueError('Expected standard or wide SHA family')
    callouts = read('cast_callouts') if callouts is None else callouts
    features = {r['feature']: float(r['value']) for r in callouts
                if (r['family'], r['size']) == (family, spec['key'])}
    front = features['front top radius']
    foot = features['side foot radius']
    chamfer = features['side foot chamfer']
    dims = {key: float(spec[key]) for key in ('L2', 'C', 'H1', 'H', 'S', 'T')}
    if not all(math.isfinite(v) and v > 0
               for v in [front, foot, chamfer, *dims.values()]):
        raise ValueError('Printed edge dimensions must be finite and positive')
    return {
        # Each jaw has one outer top round and a sharp slit edge.
        'front top jaw': (dims['L2']-dims['C'])/2-front,
        'front stem side': dims['H1']-dims['S']-front,
        # The side-view foot has two rounds on its upper edge.
        'side foot top': dims['T']-2*foot,
        'side foot end': dims['S']-foot,
        # C1 at the H step and R1 at the foot share the lower stem side.
        'side lower stem': dims['H']-dims['S']-chamfer-foot,
        'side upper stem': dims['H1']-dims['H']-chamfer,
    }
