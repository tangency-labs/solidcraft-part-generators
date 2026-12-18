"""Views of a belt for previews and proofs: the strip lies along X from the origin, its width along Z."""
def views(part):
    target = [part.length / 2, 0, part.width / 2]
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=part.length * 1.4)),
            ('end', dict(target=[0, 0, part.width / 2], yaw=-1.2, pitch=.3, distance=part.width * 6))]
