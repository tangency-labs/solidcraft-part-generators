"""Independent square width measurements, printed 2019 US p.447."""
import math
from .flange import catalogue
from .round_check import evaluate as round_evaluate, check as round_check


def evaluate(code, measurement, faces, thickness=None, depths=(), widths=(), edges=()):
    rows = round_evaluate(code, measurement, faces, thickness, depths, edges=edges)
    rows.rows = [r for r in rows.rows if r[1] != 'W square flange width']
    spec = catalogue(code)
    for index in range(2):
        rows.num('W square flange width ' + str(index+1), float(spec['square_width_mm']),
                 widths[index] if index < len(widths) else None, 0,
                 'S447 2019 US p.447', 'Distance between opposing diagonal flats.')
    return rows


def check(part, design, out, *, measure):
    code = part.code
    spec = catalogue(code)
    rows = round_check(part, design, out, measure=measure)
    rows.rows = [r for r in rows.rows if r[1] != 'W square flange width']
    coordinate = float(spec['square_width_mm'])/(2*math.sqrt(2))
    x = float(spec['flange_t_mm'])/2
    commands = []
    for sign in (1, -1):
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': code, 'point': [x, coordinate, sign*coordinate]},
            {'type': 'face', 'body': code, 'point': [x, -coordinate, -sign*coordinate]}]}})
    result = measure(design, commands, out, 'ofb-square-width')
    for index in range(2):
        item = result[index] if index < len(result) else {}
        rows.num('W square flange width ' + str(index+1), float(spec['square_width_mm']),
                 item.get('distance_mm'), 0, 'S447 2019 US p.447',
                 'Distance between opposing diagonal flats.')
    return rows
