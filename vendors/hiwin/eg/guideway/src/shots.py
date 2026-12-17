"""Camera views centered on the inserted rail, block, or assembly."""
def views(part):
    if part.kind == 'block':
        target = [0, 0, (part.block['H']+part.block['H1'])/2]
        span = max(part.block['L'], part.block['W'],
                   part.block['H']-part.block['H1'])
    elif part.kind == 'rail':
        target = [part.rail_length/2, 0, part.rail['HR']/2]
        span = max(part.rail_length, part.rail['WR'], part.rail['HR'])
    else:
        target = [part.rail_length/2, 0, part.block['H']/2]
        span = max(part.rail_length, part.block['W'], part.block['H'])
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=2*span))]
