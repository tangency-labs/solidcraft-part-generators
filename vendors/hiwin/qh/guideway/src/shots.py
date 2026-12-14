"""Camera views of the inserted part; no vendor imagery."""


def views(part):
    if part.kind == 'block':
        target, span = [0, 0, part.overall/4], part.overall
    else:
        target, span = [part.length/2, 0, 0], part.length
    end = [0 if part.kind == 'block' else part.length/2, 0, 0]
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=1.8*span)),
            ('end', dict(target=end, yaw=0, pitch=0, distance=8*int(part.size)))]
