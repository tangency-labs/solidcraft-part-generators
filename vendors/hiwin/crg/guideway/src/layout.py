"""The design parameters a code resolves to, mirrored from the Rhai reader.

The checker never uses these: it measures the model against the catalog
tables. They serve the offline tests (the parts must fit together for every
size) since the Rhai reader only runs inside SolidCraft.
"""
import csv
from .guideway import DATA, CENTER_HOLES

with (DATA / "channel.csv").open(newline="") as stream:
    CHANNEL = {r["size"]: r for r in csv.DictReader(stream)}

from .guideway import (BLOCKS, CORNERS, RAILS, PROTECTION_LENGTHS, PROTECTION_THICKNESS,
                       standard_rail_layout)

# Appearance ratios shared with generator.rhai. None is a catalog dimension.
SHAPE_REVISION = 2  # the newest one; README, "Shape revisions"
STRIP = .9         # cover strip width, per rail width WR
RELIEF = 1.6       # bolt relief under a flange, per nominal M
NIPPLE = .12       # grease nipple diameter, per end cap width
PORT = .09         # lube port diameter, per end cap width
# Formulas in the recipe, not sent by the readers: SolidCraft takes at most 64 parameters from a reader.
FORMULAS = {'nip_dia': (NIPPLE, 'cap_w'), 'port_dia': (PORT, 'cap_w')}
# recipe formulas over the block's printed width and height, so a saved block gets the depth too; no row and no reader sets them
CENTER_FORMULAS = ('mid_large', 'mid_thread')


def rail(size, length=None):
    spec = {k: float(v) for k, v in RAILS[size].items() if k in ('WR', 'HR', 'HC', 'D', 'h', 'd', 'P', 'E')}
    values = {'rail_w': spec['WR'], 'rail_h': spec['HR']}
    values.update({k: float(v) for k, v in CHANNEL[size].items() if k.startswith(('cy', 'cz'))})
    if length is not None:
        values.update(rail_len=length, strip_h=spec['HC'], strip_w=STRIP*spec['WR'], cb_dia=spec['D'],
                      cb_depth=spec['h'], bolt_dia=spec['d'], hole_pitch=spec['P'], hole_end=spec['E'],
                      hole_count=round((length - 2*spec['E'])/spec['P']) + 1)
    return values


def block(model, protection='SS'):
    row = BLOCKS[model]
    size = row['size']
    flange = model[3] == 'W'
    n = {k: float(row[k]) for k in ('W', 'H', 'H1', 'L1', 'C', 'B', 'nominal_M', 'T', 'K1', 'K2', 'G', 'H2', 'H3')}
    cap = float(BLOCKS[f'CRGH{size}CA']['W'])
    depth = float(row['T1'] if flange else row['tap_depth'])
    corner = {k: float(v) for k, v in CORNERS[model[:4]].items() if k.endswith('_ratio')}
    inset, wing = corner['side_inset_ratio']*n['W'], corner['wing_y_ratio']*n['W']
    wing_z = corner['wing_z_ratio']*n['H']
    hole = CENTER_HOLES.get(model, {})
    # a size the end view is not drawn for has its own center-row depth and no pocket
    scaled = None if not hole or hole['pocket_diameter'] else float(hole['thread_depth'])
    mid_depth = n['T'] if flange else depth
    return {
        **dict(zip(('tu0', 'tu3'), (.3, .1) if flange else (.25, .098571))),
        'ls': n['H']*.104167 if model.startswith('CRGL') else n['T'],
        'ld': n['H']*.114583 if model.startswith('CRGL') else n['T'] + n['H']*(.009091 if model.startswith('CRGH') else .010416667),
        'td': n['H']*.009091 if model.startswith('CRGH') else (n['H']*.010411 if model.startswith('CRGL') else n['H']*.010416667),
        'inset_r': corner['right_inset_ratio']*n['W'],
        'corner_y': float(CORNERS[model[:4]]['y_ratio'])*n['W'],
        'corner_z': float(CORNERS[model[:4]]['z_ratio'])*n['H'],
        'blk_len': float(PROTECTION_LENGTHS['CRG' + size + model[-2], protection]['L']),
        'seal_t': float(PROTECTION_THICKNESS[size]['t1']), 'max_len': float(PROTECTION_LENGTHS['CRG' + size + model[-2], protection]['maximum_L']),
        'scraper_t': float(PROTECTION_THICKNESS[size]['t2']),
        'stack_t': float(PROTECTION_THICKNESS[size]['t1'])*(2 if protection in ('DD', 'KK') else 1) + (float(PROTECTION_THICKNESS[size]['t2']) if protection in ('ZZ', 'KK') else 0),
        'body_len': n['L1'], 'blk_w': n['W'], 'cap_w': cap, 'blk_top': n['H'], 'blk_bot': n['H1'],
        'cap_top': float(BLOCKS[f'CRGW{size}CC']['H']), 'side_t': n['T'],
        'flange_t': depth if flange else n['T'], 'inset': inset,
        'wing': wing, 'wing_z': wing_z, 'foot_z': wing_z*(1 - inset/wing),
        'shape_revision': SHAPE_REVISION, 'tap_dia': n['nominal_M'],
        # A flange hole runs on into the relief, so no faces coincide.
        'outer_depth': depth + .5 if flange else depth,
        'mid_depth': mid_depth, 'pitch_b': n['B'], 'pitch_c': n['C'],
        'mid_large': scaled if scaled and size in ('45', '55', '65') else mid_depth,
        'mid_thread': scaled or mid_depth,
        'pitch_mid': float(row['C1']) if flange else n['C'], 'port_c': n['K1'], 'port_l': n['K2'],
        'nip_len': n['G'], 'nip_h': n['H2'], 'port_h': n['H3'], 'relief_dia': RELIEF*n['nominal_M'],
        'nip_dia': NIPPLE*cap, 'port_dia': PORT*cap}


def parameters(part):
    """All design parameters of an accepted code (see guideway.parse)."""
    values = {}
    if part.kind != 'rail':
        values.update(rail(part.size))
        values.update(block(part.model, part.protection))
        gap = values['nip_len'] + 5
        used = part.count*values['blk_len'] + (part.count - 1)*gap
        values['blk_start'] = (part.length - used)/2 if part.kind == 'assembly' else 0.
        if part.kind == 'assembly':
            values['blk_step'] = values['blk_len'] + gap
    if part.kind != 'block':
        standard_rail_layout(part)
        values.update(rail(part.size, part.length))
    if part.kind != 'rail':
        values['cz5'] += float(CORNERS[part.model[:4]]['roof_raise_ratio'])*float(RAILS[part.size]['HR'])
    return values
