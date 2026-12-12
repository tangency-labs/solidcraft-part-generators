"""Views of the staged rail blank; no vendor imagery."""
def views(part):
    length = part.length
    return [('', dict(target=[length/2, 0, 0], yaw=-.7, pitch=.5,
                      distance=1.5*length)),
            ('end', dict(target=[0, 0, 0], yaw=0, pitch=0,
                         distance=4*int(part.size)))]
