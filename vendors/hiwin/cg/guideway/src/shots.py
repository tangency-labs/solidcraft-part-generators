"""Views of the inserted part; the preview picture is produced by CI."""
from .guideway import BLOCKS, RAILS, block_length


def views(part):
    length = block_length(part) if part.kind == 'block' else part.length
    height = float(BLOCKS[part.model]['H'] if part.model else RAILS[part.size]['HR'])
    return [('', dict(target=[length/2, 0, height/2], yaw=-.7, pitch=.5, distance=1.6*length))]
