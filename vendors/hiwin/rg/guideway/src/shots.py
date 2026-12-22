"""Catalogue envelope views."""
def views(part):
    length = part.rail_length or part.block['L']
    return [('', dict(target=[length/2 if part.kind != 'block' else 0, 0, part.rail['HR']], yaw=-0.7, pitch=0.5, distance=length*1.5))]
