"""Catalogue envelope views."""
def views(part):
    return [('', dict(target=[part.rail_length/2,0,part.block['H']/2], yaw=-.7,pitch=.5,distance=part.rail_length*1.6)),
            ('end',dict(target=[0,0,part.block['H']/2],yaw=0,pitch=0,distance=part.block['W']*3))]
