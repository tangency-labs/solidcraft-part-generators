"""Views of the inserted part; the preview picture is produced by CI."""
from .guideway import BLOCKS, RAILS, PROTECTION_LENGTHS


def views(part):
    if part.kind == 'block':
        spec = BLOCKS[part.model]
        length = float(PROTECTION_LENGTHS['CRG' + part.size + part.model[-2], part.protection]['L'])
        height = float(spec['H'])
    else:
        length = part.length
        height = float(BLOCKS[part.model]['H'] if part.model else RAILS[part.size]['HR'])
    return [('', dict(target=[length/2, 0, height/2], yaw=-.7, pitch=.5, distance=1.6*length))]
