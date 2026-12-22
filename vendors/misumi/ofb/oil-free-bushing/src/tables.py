"""Derive design lookup tables from cited catalog data."""
import csv
from pathlib import Path


def flange_choices(values, kind):
    """Select printed midpoints, reducing radius, extent, then guide for land."""
    import math
    b = float(values['param:bore_d'])/2
    outer = float(values['param:outer_d'])/2
    limit = float(values['param:mount_pcd'])/2-float(values['param:recess_d'])/2
    copper = kind == 'MPKZ'
    rounded = kind.startswith('SHT')
    from .end_details import details
    bands = {d['dimension']: d for d in details(kind)}
    def limits(label):
        d=bands[label]
        lo,hi=float(d['lower']),float(d['upper'])
        return (lo+hi)/2,lo
    guide, guide_min = limits('inlet guide axial length')
    chosen = {}
    notes = []
    for side in ('front', 'back'):
        plain = rounded or (copper and side == 'back')
        rmid,rmin = limits('bore end rounds (2)' if rounded else ('bore outlet radius' if plain else 'detail A radius'))
        emid,emin = (rmid,rmin) if plain else limits('detail A extent' if side=='front' else 'detail A opposite-side extent')
        found = None
        for land in (.2, .05):
            # Preserve the guide and extent before reducing either of them.
            guides = [guide] if side == 'front' or copper else [round(guide-i*.05, 8) for i in range(round((guide-guide_min)/.05)+1)]
            for g in guides:
                for e in [round(emid-i*.05, 8) for i in range(round((emid-emin)/.05)+1)]:
                    for r in [round(rmid-i*.05, 8) for i in range(round((rmid-rmin)/.05)+1)]:
                        plain = rounded or (copper and side == 'back')
                        rc = b+r if plain else b+(e-r)*math.tan(math.radians(10))+r/math.cos(math.radians(10))
                        if not plain and r*(1-math.sin(math.radians(10))) >= e:
                            continue
                        bound = limit if side == 'front' else outer-g*math.tan(math.radians(15))
                        if rc <= bound-land+1e-9:
                            found=(r, r if plain else e, rc, g, land)
                            break
                    if found: break
                if found: break
            if found: break
        if found is None:
            raise ValueError(f'{kind}: no end solution: bore radius {b}, outer radius {outer}, mounting limit {limit}')
        r,e,rc,g,land=found
        chosen.update({side+'_r':r, side+'_e':e, side+'_rc':rc})
        if side == 'back': guide=g
        notes.append(f'{side}: R{r:g} E{e:g}; flat >= {land:g} mm; '+('midpoint' if r==rmid and e==emid else 'reduced within printed range for end-face land'))
    chosen.update(guide_l=guide)
    return chosen, '; '.join(notes)


def flange_table(rows):
    base = Path(__file__).resolve().parent.parent/'data'
    configs = {}
    for filename in ('flange-sizes.csv','compact-flange-sizes.csv','bronze-flange-sizes.csv','thrust-flange-sizes.csv','g6-flange-sizes.csv'):
        with (base/filename).open(newline='') as stream:
            for r in csv.DictReader(stream):
                bore = float(r['size'])+(float(r['bore_lower_mm'])+float(r['bore_upper_mm']))/2
                outer = float(r['outer_mm'])+(float(r['outer_lower_mm'])+float(r['outer_upper_mm']))/2
                configs[r['type']+r['size']]={'param:bore_d':bore,'param:outer_d':outer,
                    'param:mount_pcd':r['pcd_mm'],'param:recess_d':r['counterbore_d_mm']}
    fields = ['front_r','front_e','front_rc','back_r','back_e','back_rc','guide_l']
    rows[0] += fields+['note']
    for row in rows[1:]:
        kind = row[0].rstrip('0123456789')
        values, note = flange_choices(configs[row[0]], kind)
        row += [format(values[k], '.10g') for k in fields]+[note]
    return {'sizes.csv': rows}


def tables(design):
    result = _tables(design)
    if design[-2:] in ('-2', '-4'):
        # The keys of the design with the other hole count: that design answers for them.
        holes = '4' if design.endswith('-2') else '2'
        result['other_hole_count.csv'] = [['key', 'holes']] + [
            [row[0], holes] for row in _tables(design[:-1] + holes)['sizes.csv'][1:]]
    return result


def _tables(design):
    families = {
        'ofb-straight': ('straight-sizes.csv', ('MPBZ', 'MPBZU')),
        'ofb-bronze-straight': ('bronze-sizes.csv', ('SHBZ', 'SHBR')),
        'ofb-bronze-shoulder': ('bronze-sizes.csv', ('SHFZ', 'MPGZ')),
    }
    from .g6_flange import SIZES as g6_sizes
    if design in ('ofb-compact-2', 'ofb-compact-4'):
        path = Path(__file__).resolve().parent.parent / 'data/compact-flange-sizes.csv'
        with path.open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        with (path.parent / 'flange-sizes.csv').open(newline='') as stream:
            rows += [r for r in csv.DictReader(stream) if r['type'] == 'MPTNZ']
        rows += [r for r in g6_sizes.values() if r['type'] == 'MPTNP' and r['hole_count'] == design[-1]]
        return flange_table([['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
            [r['type'] + r['size'], r['size'], r['outer_mm'], r['lengths_mm'],
             r['source'], r['page']] for r in rows if r['hole_count'] == design[-1]])
    if design == 'ofb-square':
        path = Path(__file__).resolve().parent.parent / 'data/flange-sizes.csv'
        with path.open(newline='') as stream:
            rows = [r for r in csv.DictReader(stream) if r['type'] == 'MPTSZ']
        return flange_table([['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
            [r['type'] + r['size'], r['size'], r['outer_mm'], r['lengths_mm'],
             r['source'], r['page']] for r in rows])
    if design in ('ofb-round-2', 'ofb-round-4'):
        path = Path(__file__).resolve().parent.parent / 'data/flange-sizes.csv'
        with path.open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        with (path.parent / 'bronze-flange-sizes.csv').open(newline='') as stream:
            rows += list(csv.DictReader(stream))
        with (path.parent / 'thrust-flange-sizes.csv').open(newline='') as stream:
            rows += list(csv.DictReader(stream))
        rows = [r for r in rows if r['type'] in ('MPTZ', 'SHTZ', 'MPKZ') and r['hole_count'] == design[-1]]
        rows += [r for r in g6_sizes.values() if r['type'] == 'MPTP' and r['hole_count'] == design[-1]]
        return flange_table([['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
            [r['type'] + r['size'], r['size'], r['outer_mm'], r['lengths_mm'],
             r['source'], r['page']] for r in rows])
    if design not in families:
        raise ValueError(design)
    filename, types = families[design]
    path = Path(__file__).resolve().parent.parent / 'data' / filename
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if design == 'ofb-bronze-shoulder':
        with (path.parent / 'copper-shoulder-sizes.csv').open(newline='') as stream:
            rows += list(csv.DictReader(stream))
    result = [['key', 'bore', 'outside', 'lengths', 'source', 'page']]
    selected = [r for r in rows if r['type'] in types]
    result += [[r['type'] + r['size'], r['bore_mm'], r['outer_mm'], r['lengths_mm'],
                r['source'], r['page']] for r in selected]
    if design == 'ofb-bronze-straight':
        from .end_details import details
        labels = {r['dimension']: r for r in details('SHBZ')}
        values = [format((float(labels[k]['lower']) + float(labels[k]['upper']))/2, 'g')
                  for k in ('bore end rounds (2)', 'outside end chamfer',
                            'inlet guide axial length')]
        result[0] += ['end_r', 'end_c', 'guide_l', 'note']
        for output in result[1:]:
            output += values + ['S449 section view: midpoint printed end ranges; right outside guide 15 deg']
    if design == 'ofb-straight':
        from .end_details import details
        guide = next(r for r in details('MPBZU') if r['dimension'] ==
                     'inlet guide diameter deviation from nominal D')
        deviation = (float(guide['lower']) + float(guide['upper']))/2
        result[0].append('guide_d')
        for output, row in zip(result[1:], selected):
            diameter = float(row['outer_mm']) + (deviation if row['type'] == 'MPBZU'
                else (float(row['outer_lower_mm']) + float(row['outer_upper_mm']))/2)
            output.append(f'{diameter:.4f}')
    if design in ('ofb-straight', 'ofb-bronze-shoulder'):
        with (path.parent / 'end-profile-values.csv').open(newline='') as stream:
            choices = {r['key']: r for r in csv.DictReader(stream)}
        fields = ['end_inner_r', 'end_outer_r', 'end_detail_r', 'note']
        result[0] += fields
        for output in result[1:]:
            output += [choices[output[0]][k] for k in fields]
    return {'sizes.csv': result}
