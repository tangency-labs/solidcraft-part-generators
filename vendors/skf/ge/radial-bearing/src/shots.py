"""Views of a GE bearing for previews and proofs: the bearing lies along X with the inner ring from the origin."""
def views(part):
    return [('', dict(target=[part.B / 2, 0, 0], yaw=-.7, pitch=.5, distance=part.D * 4)),
            ('face', dict(target=[0, 0, 0], yaw=-1.2, pitch=.3, distance=part.D * 4))]
