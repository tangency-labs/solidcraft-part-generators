"""Views of the support along its shaft axis."""
def views(part):
    span = float(part.spec['flange_d'])
    return [('', dict(target=[float(part.spec['length'])/2,0,0], yaw=-.7, pitch=.5, distance=3*span))]
