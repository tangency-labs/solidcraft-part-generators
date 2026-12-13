"""Camera views of the WE parts."""


def views(part):
    spec = part.spec
    if part.kind == 'block':
        length = float(spec['L'])
        target = [0, 0, (float(spec['H']) + float(spec['H1'])) / 2]
        size = max(length, float(spec['W']))
    else:
        length = part.length
        target = [0, length / 2, float(spec['HR']) / 2]
        size = max(length, float(spec['WR']))
    distance = 2 * size
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=distance)),
            ('end', dict(target=target, yaw=0, pitch=0, distance=distance))]
