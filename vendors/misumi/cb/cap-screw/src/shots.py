"""Views of a cap screw for previews and proofs: the screw lies along X with its head at the origin, seen from the socket side."""
def views(part):
    target = [part.length / 2, 0, 0]
    reach = max(part.length, 2 * part.A_max) * 3
    return [('', dict(target=target, yaw=2.4, pitch=.5, distance=reach)),
            ('head', dict(target=[0, 0, 0], yaw=2.7, pitch=.3, distance=part.A_max * 6))]
