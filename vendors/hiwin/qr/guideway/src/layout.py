"""The design parameters a code resolves to, mirrored from the Rhai reader.

The checker never uses these: it measures the model against the catalog tables. They serve the offline tests.
"""
import math

from .guideway import BLOCKS, RAILS, SHAPES, CENTER, LENGTHS, END_CAP, block_length, hole_count


def center_depth(part):
    """Thread depth of the two center-row holes: the printed l on QRH and QRL, a measured part of H (rounded down) on QRW."""
    row = BLOCKS[part.model]
    if part.family != 'QRW':
        return float(row['tap_depth'])
    return math.floor(float(CENTER['QRW']['depth_h'])*float(row['H'])*10 + 1e-9)/10


def rail(part):
    spec = {k: float(v) for k, v in RAILS[part.size].items() if k in ('WR', 'HR', 'D', 'h', 'd', 'P', 'E', 'thread', 'thread_depth')}
    values = {'rail_w': spec['WR'], 'rail_h': spec['HR']}
    if part.kind == 'block':
        return values
    values.update(rail_len=part.length, rail_t=1 if part.mounting == 'T' else 0,
                  cb_dia=spec['D'], cb_depth=spec['h'], bolt_dia=spec['d'], tap_s=spec['thread'], tap_h=spec['thread_depth'],
                  hole_pitch=spec['P'], hole_end=spec['E'], hole_count=hole_count(part))
    return values


def block(part):
    row = BLOCKS[part.model]
    size, flange = part.size, part.family == 'QRW'
    shape = SHAPES[part.family]
    n = lambda key: float(row[key])
    values = {
        'blk_w': n('W'), 'blk_top': n('H'), 'blk_bot': n('H1'), 'body_len': n('L1'), 'blk_len': block_length(part),
        'ss_len': float(LENGTHS['QR' + size + part.model[-2]]['L']),
        'cap_w': round(float(BLOCKS[f'QRH{size}CA']['W'])*END_CAP['width_per_square_width'], 6),
        'cap_top': round(float(BLOCKS[f'QRW{size}CC']['H'])*END_CAP['top_per_flange_height'], 6),
        'side_t': n('T'), 'inset_w': float(shape['inset_w']), 'chamfer_w': float(shape['chamfer_w']), 'corner_w': float(shape['corner_w']),
        **{f'gu{i}': float(shape[f'groove_u{i}']) for i in range(4)}, 'groove_h': float(shape['groove_h']),
        'wing_w': float(SHAPES['QRW']['wing_w']),
        'tap_dia': n('nominal_M'), 'tap_depth': float(row['tap_depth'] or n('T1')), 'flange_t': float(row['T1'] or n('T')),
        'mid_depth': center_depth(part), 'pocket_m': float(CENTER['QRW']['pocket_m']),
        'pitch_b': n('B'), 'pitch_c': n('C'), 'pitch_mid': float(row['C1'] or row['C']),
        'port_c': n('K1'), 'port_l': n('K2'), 'port_h': n('H3'), 'nip_len': n('G'), 'nip_h': n('H2'),
    }
    gap = n('G') + 5
    used = part.count*values['blk_len'] + (part.count - 1)*gap
    values['blk_start'] = (part.length - used)/2 if part.kind == 'assembly' else 0.
    values['blk_step'] = values['blk_len'] + gap
    return values


def parameters(part):
    """All design parameters of an accepted code (see guideway.parse)."""
    values = rail(part)
    values.update(block(part))
    return values


def row_name(part):
    shape = 'H' if part.family != 'QRW' else 'W'
    return shape + (str(part.count) if part.kind == 'assembly' else '') + (part.dust or 'SS')
