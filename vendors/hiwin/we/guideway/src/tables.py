"""Design table projection; no SolidCraft or optional PDF dependencies.

Printed cells come from data/*.csv. The few construction sizes the catalog
does not print (tap drill, clearance bore, screw and port diameters, the
lower body width of the flange block) are derived here and named approximate
in the generator manifest.
"""
import re

from .catalogue import BLOCKS, BOTTOM, read, rail_layout, rail_holes_fit

NIPPLE_D = 5        # approximate: grease nipple diameter, not printed
SIDE_D = 3          # approximate: end cap side screw recess, not printed
PORT_D = 4          # approximate: top lubrication port on the end cap, not printed
OPTIONS = ('SS', 'ZZ', 'DD', 'KK')

BLOCK_COLUMNS = ('block_w', 'body_w', 'block_h', 'under_h', 'flange_t', 'steel_l', 'rail_w', 'rail_h',
                 'row_b', 'row_c', 'thread_d', 'thread_len', 'lower_d', 'lower_len', 'nipple_g',
                 'nipple_drop', 'nipple_d', 'side_off', 'side_drop', 'side_d', 'port_off', 'port_d')
RAIL_COLUMNS = ('rail_row', 'hole_d', 'hole_h', 'cb_d', 'cb_h', 'hole_pitch')


def number(value):
    """Format a computed length without binary rounding noise."""
    return str(round(float(value), 6)).removesuffix('.0')


def block_values(model):
    """Recipe parameter values for one block model, from its printed row."""
    spec = BLOCKS[model]
    size = int(re.search(r'\d+', model)[0])
    flange = model.startswith('WEW')
    square = BLOCKS[f'WEH{size}CA']
    if flange:
        thread_d = float(spec['M'][1:])
        thread_len = float(spec['T'])
        lower_d = thread_d + .5                      # approximate clearance below the thread
        lower_len = float(spec['T1']) - thread_len
    else:
        diameter, length = spec['Mxl'][1:].split('x')
        thread_d, thread_len = float(diameter), float(length)
        lower_d = .8 * thread_d                      # approximate tap drill
        lower_len = float(spec['T']) - thread_len
    values = dict(
        block_w=spec['W'], body_w=square['W'], block_h=spec['H'], under_h=spec['H1'],
        flange_t=spec['T1'] if flange else spec['T'], steel_l=spec['L1'],
        rail_w=spec['WR'], rail_h=spec['HR'], row_b=spec['B'], row_c=spec['C'],
        thread_d=thread_d, thread_len=thread_len, lower_d=lower_d, lower_len=lower_len,
        nipple_g=spec['G'], nipple_drop=spec['H2'], nipple_d=NIPPLE_D,
        side_off=spec['K2'], side_drop=spec['H3'], side_d=SIDE_D,
        # Size 17 prints no K1; its port features are suppressed.
        port_off=spec['K1'] if spec['K1'] != '-' else 0, port_d=PORT_D)
    return {key: number(values[key]) for key in BLOCK_COLUMNS}


def rail_values(size, mounting):
    """Recipe parameter values of the rail, mounted from the top (R) or bottom (T)."""
    square = BLOCKS[f'WEH{size}CA']
    if mounting == 'R':
        values = dict(rail_row=square['WB'], hole_d=square['d'], hole_h=square['HR'],
                      cb_d=square['D'], cb_h=square['h'], hole_pitch=square['P'])
    else:
        bottom = BOTTOM[size]
        diameter = re.match(r'M([0-9.]+)', bottom['S'])[1]
        values = dict(rail_row=bottom['WB'], hole_d=diameter, hole_h=bottom['h'],
                      cb_d=square['D'], cb_h=square['h'], hole_pitch=bottom['P'])
    return {key: number(values[key]) for key in RAIL_COLUMNS}


def carriage_tables():
    models = [['model', *BLOCK_COLUMNS, 'source', 'page']]
    for model, spec in BLOCKS.items():
        values = block_values(model)
        models.append([model, *[values[c] for c in BLOCK_COLUMNS], spec['source'], spec['page']])
    rails = [['key', *RAIL_COLUMNS, 'standard_end', 'fit_d', 'source', 'page']]
    for size in sorted(BOTTOM):
        for mounting in ('R', 'T'):
            values = rail_values(size, mounting)
            fit = values['cb_d'] if mounting == 'R' else values['hole_d']
            spec = BLOCKS[f'WEH{size}CA'] if mounting == 'R' else BOTTOM[size]
            rails.append([f'{size}-{mounting}', *[values[c] for c in RAIL_COLUMNS], spec['E'], fit,
                          spec['source'], spec['page']])
    protection = [['key', 'total_l', 'total_max', 'source', 'page']]
    for row in read('protection'):
        for option in OPTIONS:
            protection.append([f"{row['size']}-{option}", row[option], row[option + '_max'],
                               row['source'], row['page']])
    return {'blocks.csv': models, 'rails.csv': rails, 'protection.csv': protection}


def tables(design):
    if design == 'we-carriage':
        return carriage_tables()
    if design not in ('we-rail', 'we-bottom-rail'):
        raise ValueError(design)
    mounting = 'R' if design == 'we-rail' else 'T'
    rows = [['code', 'size', 'configuration', 'source', 'page', 'end_distance']]
    for row in read('lengths'):
        for value in range(100, int(row['max_length']) + 1):
            count, end = rail_layout(int(row['size']), value)
            if not rail_holes_fit(int(row['size']), end, mounting):
                continue
            template_length = max((count - 1) * int(row['P']) + 2 * int(row['E']), 100)
            for accuracy in ('C', 'H', 'P'):
                rows.append([f"WER{row['size']}{mounting}{value}{accuracy}", row['size'],
                             f"{row['size']}_{template_length}", 'S1',
                             '62,72' if mounting == 'R' else '62,72,75', str(end)])
    return {('rail_codes.csv' if mounting == 'R' else 'bottom_rail_codes.csv'): rows}
