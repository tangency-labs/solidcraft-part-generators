"""Views of the SolidCraft shaft stock."""
def views(part):
    target = [part.length/2, 0, 0]
    return [('', {'target': target, 'yaw': -.7, 'pitch': .4, 'distance': 2*part.length}),
            ('side', {'target': target, 'yaw': -1.5708, 'pitch': 0, 'distance': 2*part.length})]
