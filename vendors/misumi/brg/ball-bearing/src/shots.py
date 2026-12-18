"""Views of a ball bearing for previews and proofs: the bearing lies along X with one face at the origin."""
def views(part):
    size = part.D1 if part.flanged else part.D
    return [('', dict(target=[part.B / 2, 0, 0], yaw=-.7, pitch=.5, distance=size * 4)),
            ('face', dict(target=[0, 0, 0], yaw=-1.2, pitch=.3, distance=size * 4))]
