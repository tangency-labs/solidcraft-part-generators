"""Envelope views; preview is produced by CI."""
def views(part):
    length = float(part.spec['L'])
    return [('', dict(target=[length/2, 0, float(part.spec['H'])/2], yaw=-.7, pitch=.5, distance=3*length))]
