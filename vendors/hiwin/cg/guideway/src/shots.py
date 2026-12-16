"""Views centered on the selected rail or block envelope."""
from .guideway import BLOCKS, sealed_length
from .check import BOTTOM


def views(part):
    row = BLOCKS[part.model or f'CGH{part.size}CA']
    length = float(part.length) if part.length else sealed_length(part.model, part.options)
    if part.kind == 'rail':
        rail = BOTTOM[str(part.size)] if part.mounting == 'T' else row
        height, width = float(rail['HR']), float(rail['WR'])
        low_y = 0
    else:
        height, width = float(row['H']), float(row['W'])
        # A standalone nipple extends beyond the first block end face.
        # Assembly placement keeps the nipple inside the rail envelope.
        low_y = -float(row['G']) if part.kind == 'block' else 0
    target = [0, (low_y+length)/2, height/2]
    distance = 2.5*max(length-low_y, width, height)
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=distance)),
            ('end', dict(target=target, yaw=0, pitch=0, distance=distance))]
