"""Catalogue envelope camera views."""
def views(part):
    length = part.rail_length or part.block['L']
    return [('', dict(target=[part.rail_length/2, 0, part.rail['HR']/2], yaw=-.7, pitch=.5, distance=2*length))]
