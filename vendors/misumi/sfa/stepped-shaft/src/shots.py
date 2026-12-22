"""Views of a stepped or grooved shaft: it lies along X, the F step (or the first groove) at the left."""


def views(part):
    target = [(part.x_min + part.x_max) / 2, 0, 0]
    reach = max(part.x_max - part.x_min, 2 * part.d) * 1.6
    return [('', {'target': target, 'yaw': -.7, 'pitch': .4, 'distance': reach}),
            ('side', {'target': target, 'yaw': -1.5708, 'pitch': 0, 'distance': reach})]
