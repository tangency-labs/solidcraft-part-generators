"""Camera views for the preview: flanged housings from the free face of the flange, blocks from the top, one end and the counterbore side."""


def views(part):
    v = part.v
    if part.family in ('round', 'square', 'compact'):
        return [('', {'target': [v['L'] / 2 - v['T'], 0, 0], 'yaw': 2.4, 'pitch': 0.45, 'distance': 2.6 * v['H']})]
    return [('', {'target': [0, 0, v['h'] - v['H'] / 2], 'yaw': 0.7, 'pitch': 0.6, 'distance': 2.1 * max(v['L'], v['H'])})]
