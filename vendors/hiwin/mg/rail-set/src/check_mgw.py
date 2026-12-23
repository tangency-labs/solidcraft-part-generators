"""Independent catalog checks of an inserted MGW set.

Written from the p.89 drawing (which feature each printed letter ends at), not from the recipe: every row measures the feature.
Looking at the front end (the nipple end, x = 0 side) along the rail, left is +Y.
"""
from runtime.check import Rows, cyl_groups, hole_cylinders, uniq
from runtime.sc import slug

TOL = .005
TABLE = 'S4 p.89 table 2-4-19 (2)'
DRAWN = 'S4 p.89 end view; measured from the drawing; not a printed dimension'
LENGTH = 'S4 p.85 Eq.2.4'


def _span(box, axis):
    return box['max'][axis] - box['min'][axis] if box else None


def _along(faces, axis):
    return [h for h in hole_cylinders(faces) if abs(h['axis'][axis]) > .999]


def _less(a, b):
    return a - b if a is not None and b is not None else None


def check_mgw(part, design, out, run_measure, floor_depth, declared_gap):
    commands = [{'command': 'inspect.measure', 'params': {}}, {'command': 'model.faces', 'params': {'body': 'Rail'}}]
    commands += [{'command': 'model.faces', 'params': {'body': name}} for i in range(part.n_blocks)
                 for name in (f'Block {i+1}', f'End region {i+1} start', f'End region {i+1} end')]
    result = run_measure(design, commands, out, slug(part.code))
    bodies = {b['name']: b for b in result[0]['bodies']}
    boxes = {name: body.get('bbox') for name, body in bodies.items()}
    rows = Rows()
    has_lips = part.block['Lmax'] > part.block['L']
    per_block = 3 + 2*has_lips + (part.block['G'] is not None)
    plugs = part.holes*len(part.hole_rows) if part.caps else 0
    rows.eq('body count', 1 + per_block*part.n_blocks + plugs, len(bodies), TABLE)
    _rail(rows, part, boxes.get('Rail'), result[1]['faces'], floor_depth)
    for i in range(part.n_blocks):
        _block(rows, part, i+1, boxes, [r['faces'] for r in result[3*i+2:3*i+5]], floor_depth)
        declared_gap(rows, f'Block {i+1} mass kg (volume mm3 shown)', part.block['block_kg'],
                     bodies.get(f'Block {i+1}', {}).get('volume_mm3'), TABLE,
                     'Plastic end caps, seals and steel raceways are omitted; measured volume is diagnostic only, not kg.')
    declared_gap(rows, 'rail mass kg/m (volume mm3 shown)', part.rail['rail_kgm'], bodies.get('Rail', {}).get('volume_mm3'), TABLE,
                 'Raceways are omitted from the envelope rail; measured volume is diagnostic only, not kg/m.')
    if part.caps:
        _caps(rows, part, boxes)
    return rows


def _rail(rows, part, box, faces, floor_depth):
    rail = part.rail
    for axis, label, value in ((0, 'length', part.rail_length), (1, 'WR', rail['WR']), (2, 'HR', rail['HR'])):
        rows.num('Rail '+label, value, _span(box, axis), TOL, TABLE)
    for axis, label, value in ((0, 'start', 0), (1, 'right side', -rail['WR']/2), (2, 'base', 0)):
        rows.num('rail '+label, value, box['min'][axis] if box else None, TOL, TABLE)
    upright = _along(faces, 2)
    # Diameters by measured size: selecting by the catalog radius would hide a wrong hole.
    sizes = uniq([2*r for r, axes in cyl_groups(faces).items() if any(abs(a[2]) > .999 for _, a in axes)])
    rows.eq('rail bore diameters', 2, len(sizes), TABLE)
    for index, label in enumerate(('d', 'D')):
        rows.num('rail '+label+' diameter', rail[label], sizes[index] if len(sizes) == 2 else None, TOL, TABLE)
        holes = [h for h in upright if len(sizes) == 2 and abs(2*h['radius']-sizes[index]) < .002]
        xs, ys = (uniq([h['origin'][a] for h in holes]) for a in (0, 1))
        rows.eq('rail '+label+' hole count', part.holes*len(part.hole_rows), len(holes), TABLE)
        rows.eq('rail '+label+' hole rows', len(part.hole_rows), len(ys), TABLE+'; WB is printed for MGW15 only')
        if rail['WB'] is not None:
            rows.num('rail '+label+' WB', rail['WB'], ys[-1]-ys[0] if len(ys) == 2 else None, TOL, TABLE)
        rows.num('rail '+label+' rows centered', 0, (ys[0]+ys[-1])/2 if ys else None, TOL, TABLE+'; symmetric about the center line')
        rows.num('rail '+label+' E start', part.end_distance, xs[0]-box['min'][0] if xs and box else None, TOL, LENGTH)
        rows.num('rail '+label+' E end', part.end_distance, box['max'][0]-xs[-1] if xs and box else None, TOL, LENGTH)
        for j in range(part.holes-1):
            rows.num(f'rail {label} P {j}', rail['P'], xs[j+1]-xs[j] if j+1 < len(xs) else None, TOL, 'S4 p.85 Table 2-4-15')
        for y in part.hole_rows:
            for j in range(part.holes):
                x = part.end_distance + j*rail['P']
                found = [h for h in holes if abs(h['origin'][0]-x) <= TOL and abs(h['origin'][1]-y) <= TOL]
                rows.eq(f'rail {label} hole at {x:g}, {y:g}', 1, len(found), LENGTH)
    centers = [(part.end_distance+j*rail['P'], y) for y in part.hole_rows for j in range(part.holes)]
    for (x, y), depth in zip(centers, floor_depth(faces, rail['HR'], centers)):
        rows.num(f'rail h at {x:g}, {y:g}', rail['h'], depth, TOL, TABLE)


def _block(rows, part, number, boxes, faces, floor_depth):
    block, look, name = part.block, part.look, f'Block {number}'
    steel = boxes.get(name)
    ends = [boxes.get(f'End region {number} {side}') for side in ('start', 'end')]
    lo, hi = (steel['min'], steel['max']) if steel else ([None]*3, [None]*3)
    whole = [ends[0]['min'][0], ends[1]['max'][0]] if all(ends) else [None, None]
    for label, value, got in (
            ('L', block['L'], _less(whole[1], whole[0])), ('L1', block['L1'], _span(steel, 0)), ('W', block['W'], _span(steel, 1)),
            ('H', block['H'], hi[2]), ('H1', block['H1'], lo[2]), ('N', block['N'], _less(-part.rail['WR']/2, lo[1])),
            ('N left', block['N'], _less(hi[1], part.rail['WR']/2))):
        rows.num(f'{name} {label}', value, got, TOL, TABLE)
    # The end cap is lower and narrower than the steel body where the view is to scale; elsewhere its outline is declared approximate.
    source = DRAWN if look else TABLE+'; end cap outline approximate'
    side, top, bottom = (look.get(k) or 0 for k in ('cap_side', 'cap_top', 'cap_bottom'))
    for end, box, join, inner in (('start', ends[0], lo[0], 'max'), ('end', ends[1], hi[0], 'min')):
        rows.num(f'{name} end {end} width', block['W']-2*side, _span(box, 1), TOL, source)
        rows.num(f'{name} end {end} centered', 0, (box['min'][1]+box['max'][1])/2 if box else None, TOL, source)
        rows.num(f'{name} end {end} top', block['H']-top, box['max'][2] if box else None, TOL, source)
        rows.num(f'{name} end {end} bottom', block['H1']+bottom, box['min'][2] if box else None, TOL, source)
        rows.num(f'{name} end {end} length', (block['L']-block['L1'])/2, _span(box, 0), TOL, TABLE)
        rows.num(f'{name} end {end} join', 0, _less(box[inner][0] if box else None, join), TOL, TABLE)
    _mounting(rows, part, name, lo, hi, faces[0], floor_depth)
    _groove(rows, look, name, hi, faces[0])
    lubrication = [_along(f, 0) for f in faces[1:]]
    for end, bores in zip(('start', 'end'), lubrication):
        fitted = block['Gn'] is not None
        rows.eq(f'{name} lubrication {end} bore count', int(fitted), len(bores), TABLE)
        if fitted:
            bore = bores[0] if bores else None
            rows.num(f'{name} Gn nominal {end}', block['Gn'], 2*bore['radius'] if bore else None, TOL, TABLE)
            rows.num(f'{name} H2 {end}', block['H2'], _less(hi[2], bore['origin'][2] if bore else None), TOL, TABLE)
            rows.num(f'{name} lubrication center {end}', 0, bore['origin'][1] if bore else None, TOL, TABLE+'; end-view center line')
    lips = [boxes.get(f'Seal lip {number} {side}') for side in ('start', 'end')]
    if block['Lmax'] > block['L']:
        rows.num(name+' L Max', block['Lmax'], lips[1]['max'][0]-lips[0]['min'][0] if all(lips) else None, TOL, TABLE+', note 3')
        for end, lip, inner, face in (('start', lips[0], 'max', whole[0]), ('end', lips[1], 'min', whole[1])):
            rows.num(f'{name} seal lip {end} length', (block['Lmax']-block['L'])/2, _span(lip, 0), TOL, TABLE+', note 3; derived equal split')
            rows.num(f'{name} seal lip {end} join', 0, _less(lip[inner][0] if lip else None, face), TOL, TABLE+', note 3')
    else:
        rows.num(name+' L Max', block['Lmax'], _less(whole[1], whole[0]), TOL, TABLE+', note 3; equal to L')
        rows.eq(name+' seal lip count', 0, sum(lip is not None for lip in lips), TABLE)
    nipple = boxes.get(f'Grease nipple {number}')
    if block['G'] is not None:
        rows.num(name+' G', block['G'], _less(whole[0], nipple['min'][0] if nipple else None), TOL, TABLE)
        rows.num(name+' nipple join', 0, _less(nipple['max'][0] if nipple else None, whole[0]), TOL, TABLE+'; G starts at the L end face')
        rows.num(name+' nipple width', look['nipple_d'], _span(nipple, 1), TOL, DRAWN)
        rows.num(name+' nipple H2', block['H2'], _less(hi[2], (nipple['min'][2]+nipple['max'][2])/2 if nipple else None), TOL, TABLE)
    else:
        rows.eq(name+' nipple count', 0, int(nipple is not None), TABLE)


def _mounting(rows, part, name, lo, hi, faces, floor_depth):
    block = part.block
    holes = _along(faces, 2)
    sides = [0.0] if block['B'] is None else [-block['B']/2, block['B']/2]
    rows.eq(name+' mounting hole count', 2*len(sides), len(holes), TABLE+f'; {2*len(sides)}-Mxl')
    xs, ys = (uniq([h['origin'][a] for h in holes]) for a in (0, 1))
    rows.num(name+' C', block['C'], xs[1]-xs[0] if len(xs) == 2 else None, TOL, TABLE)
    if block['B'] is not None:
        rows.num(name+' B', block['B'], ys[1]-ys[0] if len(ys) == 2 else None, TOL, TABLE)
    # B1 is dimensioned from the left side; the right side follows from W and B (or from the center line of the two-hole blocks).
    rows.num(name+' B1', block['B1'], _less(hi[1], ys[-1] if ys else None), TOL, TABLE)
    rows.num(name+' B1 right', block['B1'], _less(ys[0] if ys else None, lo[1]), TOL, TABLE)
    margin = (block['L1']-block['C'])/2
    rows.num(name+' C margin start', margin, _less(xs[0] if xs else None, lo[0]), TOL, TABLE+'; C centered on L1')
    rows.num(name+' C margin end', margin, _less(hi[0], xs[-1] if xs else None), TOL, TABLE+'; C centered on L1')
    middle = (lo[0]+hi[0])/2 if lo[0] is not None else None
    for sx in (-1, 1):
        for y in sides:
            label = f'{"start" if sx < 0 else "end"} {y:g}'
            found = [h for h in holes if middle is not None and abs(h['origin'][0]-middle-sx*block['C']/2) <= TOL and abs(h['origin'][1]-y) <= TOL]
            rows.eq(f'{name} hole {label}', 1, len(found), TABLE)
            hole = found[0] if found else None
            rows.num(f'{name} M nominal {label}', float(block['M'][1:]), 2*hole['radius'] if hole else None, TOL, TABLE)
            depth = floor_depth(faces, block['H'], [hole['origin'][:2]])[0] if hole else None
            if block['M_depth'] is None:
                rows.true(f'{name} M through {label}', hole is not None and depth is None, TABLE+'; THRU, no floor')
            else:
                rows.num(f'{name} M depth {label}', block['M_depth'], depth, TOL, TABLE)


def _groove(rows, look, name, hi, faces):
    grooves = _along(faces, 0)
    fitted = look.get('groove_r') is not None
    rows.eq(name+' side groove count', int(fitted), len(grooves), DRAWN if fitted else 'S4 p.89; groove not measurable for this size, not modeled')
    if fitted:
        groove = grooves[0] if grooves else None
        y, z, r = (groove['origin'][1], groove['origin'][2], groove['radius']) if groove else (None, None, None)
        rows.num(name+' side groove radius', look['groove_r'], r, TOL, DRAWN)
        # A groove cut into the right side gives a depth of about the block width here, so the side is checked too.
        rows.num(name+' side groove depth, left side', look['groove_depth'], hi[1]-(y-r) if groove and hi[1] is not None else None, TOL, DRAWN)
        rows.num(name+' side groove height', look['groove_z'], z, TOL, DRAWN)


def _caps(rows, part, boxes):
    source = 'S4 p.82 Table 2-4-9'
    found = [box for name, box in boxes.items() if name.startswith('Rail cap')]
    rows.eq('bolt cap count', part.holes*len(part.hole_rows), len(found), source)
    for y in part.hole_rows:
        for j in range(part.holes):
            x = part.end_distance + j*part.rail['P']
            here = [b for b in found if abs((b['min'][0]+b['max'][0])/2-x) <= TOL and abs((b['min'][1]+b['max'][1])/2-y) <= TOL]
            box, label = here[0] if here else None, f'{x:g}, {y:g}'
            rows.eq(f'bolt cap at {label}', 1, len(here), source+'; on the rail hole')
            rows.num(f'bolt cap D at {label}', part.cap['D'], _span(box, 0), TOL, source)
            rows.num(f'bolt cap D across at {label}', part.cap['D'], _span(box, 1), TOL, source)
            rows.num(f'bolt cap H at {label}', part.cap['H'], _span(box, 2), TOL, source)
            rows.num(f'bolt cap seat at {label}', part.rail['HR'], box['max'][2] if box else None, TOL, source+'; flush with the rail top')
