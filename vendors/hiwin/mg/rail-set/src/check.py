"""Independent catalog checks of inserted recipe geometry."""
from runtime.check import GAP, Rows, run_measure, cyl_groups, uniq, hole_cylinders
from runtime.sc import slug, run_script
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1]/'parametric/mg-set'
DESIGNS = {'MGN': DESIGN, 'MGW': DESIGN.with_name('mgw-set')}

def insert_with_caps(part, out):
    """Insert the code again with the caps order option: tools/check's own
    insert passes the ordering code only."""
    command = {'command': 'generator.insert', 'params': {
        'generator': str(DESIGNS[part.series]), 'code': part.code, 'options': {'caps': True}}}
    return run_script([command], str(out), slug(part.code)+'-caps')[0]

def declared_gap(rows, name, spec, diagnostic, source, reason):
    """Keep omissions as GAP even when their optional diagnostic is absent.

    Body-count and dimension rows independently fail for missing geometry.
    Diagnostic volume is never evidence for a length or mass requirement.
    """
    rows.gap(name, spec, diagnostic, source, reason)
    row = rows.rows[-1]
    rows.rows[-1] = (GAP, *row[1:])


def floor_depth(faces, top, centres):
    """Depths from horizontal planar floors at measured cylinder axes.

    A missing floor stays missing; the expected catalog depth never selects
    the face. Counterbore annuli and blind-hole disks have their centroid on
    the axis. The outside top face is excluded by its height.
    """
    floors = [f['centroid'] for f in faces
              if f.get('plane_normal') and abs(f['plane_normal'][2]) > .999
              and f.get('centroid') and f['centroid'][2] < top-.005]
    return [top-max(c[2] for c in matches) if matches else None
            for x,y in centres
            for matches in [[c for c in floors
                             if abs(c[0]-x) < .005 and abs(c[1]-y) < .005]]]

def check(part, design, out):
    from .catalogue import LOOK, CAP_SIZES
    if part.caps:
        design = insert_with_caps(part, out)
    if part.series == 'MGW':
        from .check_mgw import check_mgw
        return check_mgw(part, design, out, run_measure, floor_depth, declared_gap)
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':'Rail'}}]
    commands += [{'command':'model.faces','params':{'body':name}}
                 for i in range(part.n_blocks)
                 for name in (f'Block {i+1}', f'End region {i+1} start', f'End region {i+1} end')]
    result = run_measure(design, commands, out, slug(part.code))
    bodies = {b['name']:b for b in result[0]['bodies']}
    rows = Rows()
    src = 'S4 p.88 table 2-4-19 (1)'
    look = LOOK[(part.size,part.block_type)]
    per_block = 5 + (look['G'] is not None)
    rows.eq('body count', per_block*part.n_blocks+1+(part.holes if part.caps else 0),
            len(bodies), src)
    # Central and end-region solids retain separate measurable L1 faces.
    envelopes = dict(bodies)
    for i in range(part.n_blocks):
        names = (f'Block {i+1}', f'End region {i+1} start', f'End region {i+1} end')
        boxes = [bodies.get(n, {}).get('bbox') for n in names]
        if all(boxes):
            envelopes[names[0]] = dict(bbox={
                'min':[min(b['min'][a] for b in boxes) for a in range(3)],
                'max':[max(b['max'][a] for b in boxes) for a in range(3)]})
        else:
            envelopes[names[0]] = {}
    extents = [('Rail', ('length', 'WR', 'HR'),
                (part.rail_length, part.rail['WR'], part.rail['HR']))]
    extents += [(f'Block {i+1}', ('L', 'W', 'H-H1'),
                 (part.block['L'], part.block['W'], part.block['H']-part.block['H1']))
                for i in range(part.n_blocks)]
    for name, labels, expected in extents:
        box = envelopes.get(name,{}).get('bbox')
        for axis, (label, value) in enumerate(zip(labels, expected)):
            got = box['max'][axis]-box['min'][axis] if box else None
            rows.num(name+' '+label, value, got, .005, src)
    rail_box = bodies.get('Rail', {}).get('bbox')
    for axis, label, expected in [(0, 'start', 0), (1, 'left', -part.rail['WR']/2),
                                  (2, 'base', 0)]:
        rows.num('rail '+label, expected,
                 rail_box['min'][axis] if rail_box else None, .005, src)
    rail_faces = result[1]['faces']
    groups = cyl_groups(rail_faces)
    # Classify the two rail bore diameters by measured size, independently
    # of the expected values. Selecting by the catalog radius would hide a
    # wrong diameter behind a missing-hole count instead of measuring it.
    measured_radii = sorted(radius for radius, axes in groups.items()
                            if any(abs(axis[2]) > .999 for _, axis in axes))
    rows.eq('rail bore diameter groups', 2, len(measured_radii), src)
    for index, label in enumerate(('d', 'D')):
        actual = 2*measured_radii[index] if len(measured_radii) == 2 else None
        rows.num('rail '+label+' diameter', part.rail[label], actual, .005, src)
    for key in ('d','D'):
        holes = groups.get(round(part.rail[key]/2,3),[])
        vertical = [o for o,a in holes if abs(a[2]) > .999]
        xs = uniq([o[0] for o in vertical])
        for j, origin in enumerate(vertical):
            rows.num('rail '+key+' transverse center '+str(j),0,origin[1],.005,src)
        rows.eq('rail '+key+' hole count',part.holes,len(xs),src)
        # Independent distances use measured bounds, so a translated or short
        # rail cannot pass merely because the cylinder axes match parameters.
        box = bodies.get('Rail', {}).get('bbox')
        first = xs[0]-box['min'][0] if xs and box else None
        last = box['max'][0]-xs[-1] if xs and box else None
        for end, actual in [('start', first), ('end', last)]:
            rows.num('rail '+key+' E '+end,part.end_distance,actual,.005,
                     'S4 p.85 Eq.2.4')
        if part.holes > 1:
            for j in range(max(1, len(xs)-1)):
                pitch = xs[j+1]-xs[j] if j+1 < len(xs) else None
                rows.num('rail '+key+' P '+str(j),part.rail['P'],pitch,.005,
                         'S4 p.85 table 2-4-15')
        for i, x in enumerate(xs):
            rows.num('rail '+key+' position '+str(i),part.end_distance+i*part.rail['P'],x,.005,'S4 p.85 Eq.2.4')
    rail_axes = hole_cylinders(rail_faces)
    cb_axes = [h['origin'][:2] for h in rail_axes
               if abs(h['axis'][2]) > .999 and abs(2*h['radius']-part.rail['D']) < .005]
    depths = floor_depth(rail_faces,part.rail['HR'],cb_axes)
    rows.eq('rail counterbore floor count',part.holes,len(depths),src)
    for j,depth in enumerate(depths + [None]*max(0, part.holes-len(depths))):
        rows.num('rail h '+str(j),part.rail['h'],depth,.005,src)
    # Measure mounting axes from each body's surfaces, never design parameters.
    for i in range(part.n_blocks):
        name = f'Block {i+1}'
        box = bodies.get(name, {}).get('bbox')
        lo, hi = (box['min'], box['max']) if box else ([None]*3, [None]*3)
        for label, expected, got in [
            ('H',part.block['H'],hi[2]), ('H1',part.block['H1'],lo[2])]:
            rows.num(name+' '+label,expected,got,.005,src)
        rows.num(name+' L1', part.block['L1'],
                 hi[0]-lo[0] if box else None, .005, src)
        # Each end region must independently retain the printed assembly
        # width and height; their union can hide an undersized end region.
        for side in ('start', 'end'):
            end_box = bodies.get(f'End region {i+1} {side}', {}).get('bbox')
            for label, expected, actual in [
                ('W', part.block['W'], end_box['max'][1]-end_box['min'][1] if end_box else None),
                ('H', part.block['H'], end_box['max'][2] if end_box else None),
                ('H1', part.block['H1'], end_box['min'][2] if end_box else None),
                ('length', (part.block['L']-part.block['L1'])/2,
                 end_box['max'][0]-end_box['min'][0] if end_box else None)]:
                rows.num(name+' end '+side+' '+label, expected, actual, .005, src)
            boundary = end_box['max'][0] if end_box and side == 'start' else end_box['min'][0] if end_box else None
            join = lo[0] if side == 'start' else hi[0]
            rows.num(name+' end '+side+' join', 0,
                     boundary-join if boundary is not None and join is not None else None, .005, src)
        holes = [h for h in hole_cylinders(result[3*i+2]['faces']) if abs(h['axis'][2]) > .999]
        rows.eq(name+' mounting hole count',4,len(holes),src)
        xs = uniq([h['origin'][0] for h in holes])
        ys = uniq([h['origin'][1] for h in holes])
        for label, expected, values in [('B',part.block['B'],ys),('C',part.block['C'],xs)]:
            rows.num(name+' '+label,expected,values[-1]-values[0] if len(values)==2 else None,.005,src)
        # Axis projections alone cannot prove a rectangular four-hole pattern:
        # check every corner, including multiplicity, against the measured body.
        for sx in (-1, 1):
            for sy in (-1, 1):
                matches = []
                if box:
                    x = (lo[0]+hi[0])/2 + sx*part.block['C']/2
                    y = (lo[1]+hi[1])/2 + sy*part.block['B']/2
                    matches = [h for h in holes
                               if abs(h['origin'][0]-x) <= .005
                               and abs(h['origin'][1]-y) <= .005]
                rows.eq(name+' mounting corner '+str(sx)+','+str(sy),
                        1,len(matches),src+'; symmetric B/C pattern in top view')
        # Both margins are printed B1. Checking only the left margin and
        # pitch can miss a mounting pattern displaced along the rail.
        for side, actual in [
            ('start', xs[0]-lo[0] if xs and box else None),
            ('end', hi[0]-xs[-1] if xs and box else None)]:
            rows.num(name+' C margin '+side,(part.block['L1']-part.block['C'])/2,
                     actual,.005,src+'; symmetric C pattern in top view')
        for side, actual in [
            ('left', ys[0]-lo[1] if ys and box else None),
            ('right', hi[1]-ys[-1] if ys and box else None)]:
            rows.num(name+' B1 '+side,part.block['B1'],actual,.005,src)
        rows.num(name+' N',part.block['N'],
                 (-part.rail['WR']/2-lo[1]) if lo[1] is not None else None,.005,src)
        for j,hole in enumerate(holes + [None]*max(0, 4-len(holes))):
            diameter = 2*hole['radius'] if hole else None
            rows.num(name+' M nominal '+str(j),float(part.block['M'][1:]),diameter,.005,src)
        depths = floor_depth(result[3*i+2]['faces'],part.block['H'],
                             [h['origin'][:2] for h in holes])
        for j,depth in enumerate(depths + [None]*max(0, 4-len(depths))):
            rows.num(name+' M depth '+str(j),part.block['M_depth'],depth,.005,src)
        # Deduplicate within each body: opposite end bores are coaxial but
        # belong to separate solids and must each be checked.
        lube = []
        for side, measured in zip(('start', 'end'), result[3*i+3:3*i+5]):
            end_bores = [h for h in hole_cylinders(measured['faces'])
                         if abs(h['axis'][0]) > .999]
            rows.eq(name+' lubrication '+side+' axis count', 1, len(end_bores), src)
            lube.extend(end_bores)
        rows.eq(name+' lubrication axis count',2,len(lube),src)
        for j,hole in enumerate(lube + [None]*max(0, 2-len(lube))):
            rows.num(name+' Gn nominal '+str(j),look['Gn'],
                     2*hole['radius'] if hole else None,.005,src)
            rows.num(name+' H2 '+str(j),look['H2'],hi[2]-hole['origin'][2] if box and hole else None,.005,src)
            rows.num(name+' lubrication transverse center '+str(j),0,
                     hole['origin'][1] if hole else None,.005,src+'; end-view centerline')
        # L Max: measured over the two seal lip bodies (p.88 note 3).
        lips = [bodies.get(f'Seal lip {i+1} {side}', {}).get('bbox') for side in ('start','end')]
        rows.num(name+' L Max', look['Lmax'],
                 lips[1]['max'][0]-lips[0]['min'][0] if all(lips) else None, .005, src+', note 3')
        whole = envelopes.get(name, {}).get('bbox')
        # The printed total alone cannot locate the two derived lip bodies:
        # translating both preserves L Max. Check their joins and equal split
        # against the measured envelope, without checking appearance sections.
        for side, lip in zip(('start', 'end'), lips):
            rows.num(name+' seal lip '+side+' length', (look['Lmax']-part.block['L'])/2,
                     lip['max'][0]-lip['min'][0] if lip else None, .005,
                     src+', note 3; derived equal split of L Max - L')
            boundary = lip['max'][0] if lip and side == 'start' else lip['min'][0] if lip else None
            join = whole['min'][0] if whole and side == 'start' else whole['max'][0] if whole else None
            rows.num(name+' seal lip '+side+' join', 0,
                     boundary-join if boundary is not None and join is not None else None, .005,
                     src+', note 3; lip adjoining the L envelope')
        if look['G'] is not None:
            nipple = bodies.get(f'Grease nipple {i+1}', {}).get('bbox')
            rows.num(name+' G', look['G'],
                     whole['min'][0]-nipple['min'][0] if whole and nipple else None, .005, src)
            # A correct tip projection alone permits a detached or shortened
            # nipple. Its opposite end must meet the measured L envelope.
            rows.num(name+' nipple join', 0,
                     nipple['max'][0]-whole['min'][0] if whole and nipple else None,
                     .005, src+'; G measured from the L end face')
        declared_gap(rows,name+' mass kg (volume mm3 shown)',look['block_kg'],
                 bodies.get(name,{}).get('volume_mm3'),src,
                 'Plastic end caps, seals and steel raceways are omitted. A single steel density cannot represent this assembly; measured volume is diagnostic only, not kg.')
    declared_gap(rows,'rail mass kg/m (volume mm3 shown)',part.rail['rail_kgm'],
             bodies.get('Rail',{}).get('volume_mm3'),src,
             'Raceways are omitted from the envelope rail. Measured volume is diagnostic only, not kg/m; no mass comparison or fitted density.')
    if part.caps:
        cap = CAP_SIZES[part.size]
        src_cap = 'S4 p.82 table 2-4-9'
        found = sorted((b['bbox'] for n, b in bodies.items() if n.startswith('Rail cap')),
                       key=lambda box: box['min'][0])
        rows.eq('bolt cap count', part.holes, len(found), src_cap)
        for j, box in enumerate(found + [None]*max(0, part.holes-len(found))):
            size = [box['max'][a]-box['min'][a] for a in range(3)] if box else [None]*3
            rows.num('bolt cap D '+str(j), cap['D'], size[0], .005, src_cap)
            rows.num('bolt cap D across '+str(j), cap['D'], size[1], .005, src_cap)
            rows.num('bolt cap H '+str(j), cap['H'], size[2], .005, src_cap)
            rows.num('bolt cap position '+str(j), part.end_distance+j*part.rail['P'],
                     (box['min'][0]+box['max'][0])/2 if box else None, .005, 'S4 p.85 Eq.2.4')
            rows.num('bolt cap transverse center '+str(j), 0,
                     (box['min'][1]+box['max'][1])/2 if box else None, .005, src_cap+'; seated on rail mounting axis')
            rows.num('bolt cap seat '+str(j), part.rail['HR'], box['max'][2] if box else None, .005,
                     src_cap+'; flush with the rail top')
    return rows
