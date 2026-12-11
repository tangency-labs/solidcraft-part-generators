"""Nut views for preview and proof rendering."""
def views(part):
    spec = part.spec
    length = float(spec['length'] if 'length' in spec else spec['frame_length'])
    # The stoppers are centred on X = 0; the nuts start at X = 0.
    centre = 0 if 'open_length' in spec else float(spec['length'])/2 if 'length' in spec else 0
    target = [centre, 0, float(spec['thickness'])/2]
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=3*length)),
            ('side', dict(target=target, yaw=-1.5708, pitch=0, distance=3*length))]
