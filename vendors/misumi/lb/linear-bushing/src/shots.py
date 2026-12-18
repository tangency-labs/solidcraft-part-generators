"""Views of the straight bushing."""
def views(part):
    length = float(part.spec['length'])
    return [('', dict(target=[length/2, 0, 0], yaw=-.7, pitch=.5, distance=3*length))]
