"""Views along the bearing axis X."""
def views(part):
    return [('', dict(target=[part.values['B']/2, 0, 0], yaw=-.7, pitch=.5, distance=part.values['D']*3))]
