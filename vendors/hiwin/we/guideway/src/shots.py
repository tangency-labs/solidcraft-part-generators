"""Camera views for the development rail recipes."""


def views(part):
    target = [0, part.length / 2, float(part.spec['HR']) / 2]
    distance = 2 * max(part.length, float(part.spec['WR']))
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=distance)),
            ('end', dict(target=target, yaw=0, pitch=0, distance=distance))]
