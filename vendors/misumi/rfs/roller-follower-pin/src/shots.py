"""Oblique camera sized to the ordered part, not the table's longest possible size."""
from .catalogue import SERIES

def views(part):
    if SERIES in ('fcl','rfc','rfs'):
        diameter=part.n('H' if SERIES=='rfs' else 'D')
        span=max(part.length,diameter)
        target=[part.length/2,0,0]
    elif SERIES=='edc':
        span=max(part.n('T'),part.n('D1'))
        target=[part.n('T')/2,0,0]
    else:
        height=part.value+part.n('top')
        depth=part.n('W' if SERIES=='cmfl' else 'T')
        span=max(height,depth,part.n('L'))
        target=[depth/2,0,height/2]
    return [('',{'target':target,'yaw':-.7,'pitch':.4,'distance':3*span})]
