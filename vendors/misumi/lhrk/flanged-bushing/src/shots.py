"""Camera view for the preview: the flange end and the side of the bushing (the axis is X)."""


def views(part):
    length, flange = float(part.spec['length']), float(part.spec['flange_h'])
    return [('', {'target': [length / 2, 0, 0], 'yaw': -2.3, 'pitch': 0.45, 'distance': 2.4 * max(length, flange)})]
