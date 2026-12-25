"""Views of an angular contact ball bearing for previews and proofs: it lies along X with its first face at the origin."""
def views(part):
    middle, size = part.values["B"] / 2, part.values["D"]
    return [('', dict(target=[middle, 0, 0], yaw=-.7, pitch=.5, distance=size * 3)),
            ('face', dict(target=[0, 0, 0], yaw=-1.2, pitch=.3, distance=size * 3))]
