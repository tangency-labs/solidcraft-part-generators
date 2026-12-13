"""Views centered on the rail or block envelope."""
from .guideway import BLOCKS


def views(part):
    row = BLOCKS[part.model or f'CGH{part.size}CA']
    length = float(part.length or row['L'])
    height = float(row['HR'] if part.kind == 'rail' else row['H'])
    target = [0, length/2, height/2]
    distance = 2.5*max(length, float(row['W']), height)
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=distance)),
            ('end', dict(target=target, yaw=0, pitch=0, distance=distance))]
