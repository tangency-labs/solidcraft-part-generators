"""Write the three CG recipes and their design manifests from the cited data rows.

This only writes the SolidCraft command lists that are committed and reviewed;
SolidCraft builds the geometry. Run it after changing data/ or the features:

    python3 vendors/hiwin/cg/guideway/src/recipe.py          # write
    python3 vendors/hiwin/cg/guideway/src/recipe.py --check  # compare only

Coordinates: X across, Y along the rail, Z up from the rail mounting face.
Values named APPEARANCE below are not printed in the catalog and are not
guaranteed.
"""
import csv
import json
import sys
from pathlib import Path

GEN = Path(__file__).resolve().parents[1]
DATA = GEN / 'data'

# APPEARANCE: nothing on pp.133-149 dimensions these.
CAP_DROP = 0.5      # end caps sit this far below the block top
RELIEF_WIDTH = 0.5  # recess below the ground side face of height T
PORT_D = 3          # lubrication port diameter
PORT_DEPTH = 1
NIPPLE_D = 4
POCKET_FACTOR = 1.6  # bolt-head pocket width / M, capped inside L1

DESIGNS = ('cg-guideway', 'cg-block', 'cg-assembly')
TITLES = {'cg-guideway': 'HIWIN CG rail', 'cg-block': 'HIWIN CG block',
          'cg-assembly': 'HIWIN CG rail with blocks'}


def rows(name, key):
    with (DATA / name).open(newline='') as stream:
        return {r[key]: r for r in csv.DictReader(stream)}


def blocks():
    return rows('blocks.csv', 'model')


def num(value):
    """Shortest exact decimal text of a computed column value."""
    return format(round(float(value), 6), 'g')


def block_values(model, table):
    """Configuration columns of one block model."""
    r = table[model]
    flange = bool(r['T1'])
    center = bool(r['C1'])
    cap = table[f'CGH{model[3:5]}CA']['W'] if flange else r['W']
    pocket = min(POCKET_FACTOR * float(r['M']), float(r['L1']) - float(r['C']) - 0.4)
    values = {
        'block_width': r['W'], 'cap_width': cap, 'block_length': r['L'],
        'assembly_height': r['H'], 'bottom_height': r['H1'],
        'rail_width': r['WR'], 'rail_height': r['HR'], 'core_length': r['L1'],
        'hole_span_x': r['B'], 'hole_span_y': r['C'],
        'center_span': r['C1'] or '1', 'tap_d': r['M'],
        'outer_hole_depth': r['T1'] if flange else r['l'],
        'pocket_width': num(pocket) if flange else '1',
        'relief_depth': r['T'], 'port_k1': r['K1'], 'port_k2': r['K2'],
        'side_port_h': r['H3'], 'nipple_h': r['H2'], 'nipple_length': r['G'],
    }
    suppress = {f'Pocket{i}': not flange for i in range(1, 5)}
    suppress.update({f'FlangeUnderside{side}': not flange for side in ('Left', 'Right')})
    suppress.update({f'{kind}{i}': not center
                     for kind in ('CenterHole', 'CenterPocket') for i in range(1, 3)})
    return values, suppress


def rail_values(size, table, bottom):
    top, low = table[f'CGH{size}CA'], bottom[str(size)]
    return {
        'rail_width': top['WR'], 'rail_height': top['HR'], 'hole_d': top['d'],
        'counter_d': top['D'], 'counter_depth': top['h'],
        'thread_d': low['thread_d'], 'thread_depth': low['depth'],
        'rail_pitch': top['P'], 'rail_end': top['E'],
    }


def command(kind, **params):
    return {'command': kind, 'params': params}


def parameter(name, expression, unit='mm', comment=None):
    params = dict(name=name, expression=str(expression), unit=unit)
    if comment:
        params['comment'] = comment
    return command('parameters.add', **params)


def box(name, corner, length, width, height, operation=None, target=None, body=None):
    params = dict(length=length, width=width, height=height, corner=corner, name=name)
    if operation:
        params.update(operation=operation, targets=[target])
    if body:
        params['body_name'] = body
    return command('solid.box', **params)


def cylinder(name, diameter, height, base, axis, operation, target):
    return command('solid.cylinder', diameter=diameter, height=height, base=base,
                   axis=axis, operation=operation, targets=[target], name=name)


def rail_side():
    with (DATA / 'profile.csv').open() as stream:
        return [(float(r['u'])/20, float(r['w'])/20.55)
                for r in csv.DictReader(stream) if r['outline'] == 'rail']


def channel_parameters():
    return [parameter('rail_aspect', 'rail_height/rail_width', '')]


def profile_points(outline):
    """Rail chords or their 0.3 mm miter offset; mouth N is a separate cut."""
    source = rail_side()
    side = [[f'{x:.12g}*rail_width', f'{z:.12g}*rail_height'] for x,z in source]
    if outline == 'channel':
        offset = []
        for i, (x,z) in enumerate(side):
            if i == 0:
                dx = source[1][0]-source[0][0]
                dz = source[1][1]-source[0][1]
                length = f'sqrt({dx*dx:.12g}+{dz*dz:.12g}*rail_aspect*rail_aspect)'
                offset.append([f'({x})+profile_top_clearance*({length}-{dx:.12g})/({dz:.12g}*rail_aspect)',
                               '-profile_top_clearance'])
            elif i == len(side)-1:
                offset.append(['0', 'rail_height+profile_top_clearance'])
            else:
                (a,b),(c,d),(e,f) = source[i-1:i+2]
                dx1,dz1,dx2,dz2 = c-a,d-b,e-c,f-d
                l1 = f'sqrt({dx1*dx1:.12g}+{dz1*dz1:.12g}*rail_aspect*rail_aspect)'
                l2 = f'sqrt({dx2*dx2:.12g}+{dz2*dz2:.12g}*rail_aspect*rail_aspect)'
                det = dx1*dz2-dz1*dx2
                if abs(det) < 1e-14:
                    ox = f'{dz1:.12g}*rail_aspect/({l1})'
                    oz = f'{-dx1:.12g}/({l1})'
                else:
                    ox = f'({dx1:.12g}*{l2}-{dx2:.12g}*{l1})/({det:.12g}*rail_aspect)'
                    oz = f'({dz1:.12g}*{l2}-{dz2:.12g}*{l1})/({det:.12g})'
                offset.append([f'({x})+profile_top_clearance*({ox})',
                               f'({z})+profile_top_clearance*({oz})'])
        side = offset
    return side + [[f'-({x})', z] for x,z in reversed(side[:-1])]


def profile_extrude(name, points, start, distance, operation, body):
    return [command('sketch.create', name=name+'Sketch',
                    plane=dict(origin=[0, start, 0], x_dir=[-1, 0, 0], y_dir=[0, 0, 1])),
            command('sketch.line', points=points, closed=True),
            command('sketch.finish'),
            command('solid.extrude', name=name, distance=distance, operation=operation,
                    **({'body_name': body} if operation == 'new' else {'targets': [body]}))]


def block_features():
    """One block whose first end face is at Y = block_gap."""
    body = 'Block'
    total = '(block_length+seal_extra)'
    core0 = f'block_gap+({total}-core_length)/2'
    core1 = f'block_gap+({total}+core_length)/2'
    middle = f'block_gap+{total}/2'
    height = 'assembly_height-bottom_height'
    cap_h = f'assembly_height-bottom_height-{CAP_DROP}'
    out = [
        command('component.create', name=body),
        box('CoreBody', ['-block_width/2', core0, 'bottom_height'],
            'block_width', 'core_length', height, body=body),
    ]
    for name, start in (('EndCapStart', 'block_gap'), ('EndCapEnd', core1)):
        out.append(box(name, ['-cap_width/2', start, 'bottom_height'], 'cap_width',
                       f'({total}-core_length)/2', cap_h, 'join', body))
    channel = profile_points('channel')
    out += profile_extrude('RailClearanceAppearanceApproximate', channel,
                           'block_gap', total, 'cut', body)
    out.append(box('ChannelMouth', ['-rail_width/2', 'block_gap', 'bottom_height-1'],
                   'rail_width', total, '1.1', 'cut', body))
    # The ground side face keeps the full width down to T below the top.
    for name, x in (('ReliefLeft', '-block_width/2'),
                    ('ReliefRight', f'block_width/2-{RELIEF_WIDTH}')):
        out.append(box(name, [x, core0, 'bottom_height'], str(RELIEF_WIDTH), 'core_length',
                       'assembly_height-relief_depth-bottom_height', 'cut', body))
    # Drawn p.147 underside: 22.332 rise / 21.818 run. W, T and H1
    # anchor the slope; bolt-head pockets below remain independent cuts.
    rise = 'assembly_height-relief_depth-bottom_height'
    outer = f'block_width/2-{RELIEF_WIDTH}'
    slope = rows('underside.csv', 'feature')['flange_slope']
    inner = f"({outer})-({rise})/({slope['rise_pt']}/{slope['run_pt']})"
    for side, sign in (('Left', '-'), ('Right', '')):
        points = [[f'{sign}({inner})', 'bottom_height'],
                  [f'{sign}({outer})', 'assembly_height-relief_depth'],
                  [f'{sign}(block_width/2+1)', 'assembly_height-relief_depth'],
                  [f'{sign}(block_width/2+1)', 'bottom_height-1'],
                  [f'{sign}({inner})', 'bottom_height-1']]
        out += profile_extrude('FlangeUnderside'+side, points, core0,
                               'core_length', 'cut', body)
    # Bolt-head pockets under a flange leave its underside T1 below the top.
    reach = 'block_width/2-hole_span_x/2+pocket_width/2'
    index = 0
    for x in ('-block_width/2', 'hole_span_x/2-pocket_width/2'):
        for sign in ('-', '+'):
            index += 1
            out.append(box(f'Pocket{index}',
                           [x, f'{middle}{sign}hole_span_y/2-pocket_width/2', 'bottom_height-1'],
                           reach, 'pocket_width',
                           'assembly_height-outer_hole_depth-bottom_height+1', 'cut', body))
    index = 0
    for x in ('-hole_span_x/2', 'hole_span_x/2'):
        for sign in ('-', '+'):
            index += 1
            out.append(cylinder(f'MountingHole{index}', 'tap_d', 'outer_hole_depth',
                                [x, f'{middle}{sign}hole_span_y/2',
                                 'assembly_height-outer_hole_depth'], 'Z', 'cut', body))
    for index, sign in enumerate('-+', 1):
        out.append(box(f'CenterPocket{index}',
                       [f'{sign}center_span/2-pocket_width/2', f'{middle}-pocket_width/2',
                        'bottom_height-1'], 'pocket_width', 'pocket_width',
                       'assembly_height-outer_hole_depth-bottom_height+1', 'cut', body))
        out.append(cylinder(f'CenterHole{index}', 'tap_d', 'outer_hole_depth',
                            [f'{sign}center_span/2', middle,
                             'assembly_height-outer_hole_depth'], 'Z', 'cut', body))
    out.append(cylinder('GreaseNippleAppearanceApproximate', str(NIPPLE_D), 'nipple_length',
                        [0, 'block_gap-nipple_length', 'assembly_height-nipple_h'],
                        'Y', 'join', body))
    for name, sign in (('TopPortStart', '-'), ('TopPortEnd', '+')):
        out.append(cylinder(name, str(PORT_D), str(PORT_DEPTH),
                            [0, f'{middle}{sign}(hole_span_y/2+port_k1)',
                             f'assembly_height-{CAP_DROP}-{PORT_DEPTH}'], 'Z', 'cut', body))
    index = 0
    for x in ('-cap_width/2', f'cap_width/2-{PORT_DEPTH}'):
        for y in (f'{core0}-port_k2', f'{core1}+port_k2'):
            index += 1
            out.append(cylinder(f'SidePort{index}', str(PORT_D), str(PORT_DEPTH),
                                [x, y, 'assembly_height-side_port_h'], 'X', 'cut', body))
    return out


def rail_features():
    body = 'Rail'

    def hole(name, diameter, height, z):
        return cylinder(name, diameter, height, [0, 'rail_end', z], 'Z', 'cut', body)

    def pattern(name, feature):
        return command('solid.pattern.rectangular', features=[feature], dir1=[0, 1, 0],
                       count1='station_copies', spacing1='rail_pitch', name=name)

    return [command('component.create', name=body)] + profile_extrude(
        'RailEnvelope', profile_points('rail'), 0, 'rail_length', 'new', body) + [
        # Cutters extend outside the mounting face to avoid coincident boolean
        # end faces. The bottom blind endpoint and counterbore floor remain
        # at their printed depths; the extra millimeter removes no material.
        # One seed serves both mounting styles. Suppressing an earlier cut
        # can suppress dependent features, including the other mounting style.
        hole('ThroughHole', '(1-bottom_mount)*hole_d+bottom_mount*thread_d',
             '(1-bottom_mount)*(rail_height+2)+bottom_mount*(thread_depth+1)', -1),
        pattern('ThroughPattern', 'ThroughHole'),
        hole('Counterbore', 'counter_d', 'counter_depth+1', 'rail_height-counter_depth'),
        pattern('CounterborePattern', 'Counterbore'),
    ]


def condition(name, operator, value):
    return dict(type='parameter', parameter=name, operator=operator, expression=str(value))


def switch(feature, when):
    """A feature is present exactly when `when` holds."""
    return [
        dict(id=f'{feature}-on', name=f'{feature} enabled', condition=when,
             effect=dict(type='drive_suppression', feature=feature, value=False)),
        dict(id=f'{feature}-off', name=f'{feature} suppressed',
             condition=dict(type='not', condition=when),
             effect=dict(type='drive_suppression', feature=feature, value=True)),
    ]


def rail_rules():
    top = condition('bottom_mount', 'eq', 0)
    repeat = condition('station_count', 'ge', 2)
    out = []
    for feature, when in (('Counterbore', top),):
        out += switch(feature, when)
    for feature, when in (('ThroughPattern', condition('station_count', 'ge', 1)),
                          ('CounterborePattern', top)):
        out += switch(feature, dict(type='all', conditions=[when, repeat]))
    return out


METADATA = ('order_code', 'part_kind', 'rail_mounting', 'preload_code', 'accuracy_code',
            'matched_set', 'protection')


def reader_parameters(design):
    """(name, default, unit) the code reader sets on each insert."""
    out = []
    if design != 'cg-block':
        out += [('rail_length', 280, 'mm'), ('bottom_mount', 0, ''),
                ('station_count', 5, ''), ('station_copies', 5, '')]
    if design != 'cg-guideway':
        out += [('seal_extra', 0, 'mm'), ('block_count', 1 if design == 'cg-block' else 2, ''),
                ('block_gap', 0 if design == 'cg-block' else 20, 'mm')]
    if design == 'cg-assembly':
        out += [('block_pitch', 120, 'mm'), ('block_copies', 2, '')]
    return out


def configurations(design):
    """name -> (values, suppression, source, page)."""
    table, bottom = blocks(), rows('bottom-rails.csv', 'size')
    out = {}
    if design == 'cg-guideway':
        for size in bottom:
            out[f'CGR{size}'] = (rail_values(size, table, bottom), {}, 'S145', '145')
        return out
    for model, row in table.items():
        values, suppress = block_values(model, table)
        if design == 'cg-assembly':
            values.update(rail_values(model[3:5], table, bottom))
        out[model] = (values, suppress, row['source'], row['page'])
    return out


def recipe(design):
    config = configurations(design)
    # The build defaults must make every feature: a six-hole flange block.
    default = 'CGR25' if design == 'cg-guideway' else 'CGW25CC'
    values = config[default][0]
    out = [parameter(name, value, comment='Printed value per configuration row, pp.145-149')
           for name, value in values.items()]
    out += [parameter(name, value, unit) for name, value, unit in reader_parameters(design)]
    if design != 'cg-guideway':
        allowances = rows('profile-allowance.csv', 'name')
        out += [parameter(name, row['value'], comment='Appearance clearance; not a printed dimension')
                for name, row in allowances.items()]
    if design != 'cg-guideway':
        out += channel_parameters()
    out += [parameter(name, 'NONE', 'text', 'Ordering code metadata') for name in METADATA]
    if design != 'cg-block':
        out += rail_features()
    if design != 'cg-guideway':
        out += block_features()
    if design == 'cg-assembly':
        out.append(command('solid.pattern.rectangular', bodies=['Block'], dir1=[0, 1, 0],
                           count1='block_copies', spacing1='block_pitch', name='BlockPattern'))
    features = list(config[default][1])
    out.append(command('config.configure', params=list(values), features=features))
    for name, (row, suppress, _, _) in config.items():
        cells = {f'param:{k}': v for k, v in row.items()}
        cells.update({f'suppress:{k}': v for k, v in suppress.items()})
        out.append(command('config.row', name=name, values=cells))
    rules = []
    if design != 'cg-block':
        rules += rail_rules()
    if design == 'cg-assembly':
        rules += switch('BlockPattern', condition('block_count', 'ge', 2))
    if rules:
        out.append(command('config.rule', rules=rules))
    return {'commands': out}


def recipe_text(design):
    body = ',\n'.join(json.dumps(c, ensure_ascii=False) for c in recipe(design)['commands'])
    return '{"commands": [\n' + body + '\n]}\n'


# Each design claims only its own ordering-code prefixes: CGR rails, or CGH, CGW and CGL blocks (p.133).
_TAIL = 'ordering_code = { type = "text", min = 5, max = 97, escape = "[A-Za-z0-9+]" }'
SERIES = {True: [_TAIL, '', '[[template]]', "pattern = 'CGR{ordering_code}'"],
          False: ['series = { type = "choice", values = ["CGH", "CGW", "CGL"] }', _TAIL, '',
                  '[[template]]', "pattern = '{series}{ordering_code}'"]}


def manifest_text(design):
    note = {'cg-guideway': 'Nominal rail holes; drawn profile approximate',
            'cg-block': 'Printed block features; drawn channel approximate',
            'cg-assembly': 'Rail with blocks; block positions approximate'}[design]
    lines = ['format = "solidcraft-generator/2"', f'id = "{design}"',
             f'name = "{TITLES[design]}"', 'license = "Apache-2.0"',
             f'model = "{design}.sc"', '', '[parameters]',
             *SERIES[design == 'cg-guideway'], '']
    for name, (_, _, source, page) in configurations(design).items():
        lines += [f'[rows."{name}"]', f'source = "{source}"', f'page = "{page}"',
                  'status = "needs_review"', f'note = "{note}"', '']
    return '\n'.join(lines)


def reader_text(design):
    parts = GEN / 'src' / 'reader'
    return ((parts / 'common.rhai').read_text() + '\n' + (parts / f'{design}.rhai').read_text())


def outputs():
    for design in DESIGNS:
        folder = GEN / 'parametric' / design
        yield folder / f'{design}.recipe.json', recipe_text(design)
        yield folder / 'generator.toml', manifest_text(design)
        yield folder / 'generator.rhai', reader_text(design)


def main(argv):
    stale = []
    for path, text in outputs():
        if '--check' in argv:
            if not path.is_file() or path.read_text() != text:
                stale.append(str(path.relative_to(GEN)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    for name in stale:
        print('stale:', name)
    return int(bool(stale))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
