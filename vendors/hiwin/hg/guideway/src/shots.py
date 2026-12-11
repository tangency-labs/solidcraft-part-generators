"""Catalogue envelope camera views."""
def views(part):
    length = part.rail_length or part.block['L']
    return [('', dict(target=[length/2 if part.kind != 'block' else 0, 0, 0], yaw=-.7, pitch=.5, distance=2*length))]
