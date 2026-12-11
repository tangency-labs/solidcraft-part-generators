"""Nut views for preview and proof rendering."""
def views(part):
    length = float(part.spec['length'])
    target = [length/2, 0, float(part.spec['thickness'])/2]
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=3*length)),
            ('side', dict(target=target, yaw=-1.5708, pitch=0, distance=3*length))]
