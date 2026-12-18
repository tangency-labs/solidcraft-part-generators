"""Views of a linear bushing for previews and proofs: the bushing lies along X from the origin."""
def views(part):
    return [('', dict(target=[part.L / 2, 0, 0], yaw=-.7, pitch=.5, distance=max(part.L, 2 * part.D) * 2.5)),
            ('end', dict(target=[0, 0, 0], yaw=-1.2, pitch=.3, distance=part.D * 5))]
