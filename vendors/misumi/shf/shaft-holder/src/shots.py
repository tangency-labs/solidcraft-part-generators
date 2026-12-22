"""Shaft support camera views."""
def views(part):
    span = max(float(part.spec['L']),part.height+float(part.spec['top_extra']))
    target = [float(part.spec['T'])/2,0,part.height/2]
    return [('',dict(target=target,yaw=-.7,pitch=.4,distance=3*span)),
            ('front',dict(target=target,yaw=-1.5708,pitch=0,distance=3*span))]
