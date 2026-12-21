"""Recover the free-end inlet guide from exact coaxial edge stations."""
import math
from .end_measure import axial_circles
from .end_details import details


def inlet_guide(rows, spec, edges, faces, length):
    """Measure axial extent and slope; absent tangent circles fail both checks."""
    from runtime.check import hole_cylinders
    cylinders = [c for c in hole_cylinders(faces)
                 if abs(c['axis'][0]) > .999
                 and math.hypot(c['origin'][1], c['origin'][2]) < .005]
    radii = sorted({c['radius'] for c in cylinders})
    circles = axial_circles(edges)
    axial = radial = None
    if len(radii) >= 2 and length is not None:
        outer = radii[1]
        stations = [x for x, r in circles if abs(r-outer) < .005]
        end = [r for x, r in circles if abs(x-length) < .005]
        if stations and end:
            axial = length-max(stations)
            radial = outer-max(end)
    values = {'inlet guide axial length': axial,
              'inlet guide angle': math.degrees(math.atan2(radial, axial))
              if radial is not None and axial else None}
    for detail in details(spec['type']):
        label = detail['dimension']
        if label not in values:
            continue
        lo, hi = float(detail['lower']), float(detail['upper'])
        rows.num(label, (lo+hi)/2, values[label], max((hi-lo)/2, .005),
                 detail['source']+' 2019 US p.'+detail['page'],
                 'Measured from free-end coaxial tangent circles.')


def flange_ends(rows, spec, edges, faces, length):
    """Recover detail A and bore-round dimensions from coaxial tangent circles."""
    from runtime.check import hole_cylinders
    from .end_measure_straight import meridians
    profile = meridians(edges)[0]
    circles = axial_circles(edges)
    radii = sorted({c['radius'] for c in hole_cylinders(faces)
                    if abs(c['axis'][0]) > .999 and math.hypot(*c['origin'][1:]) < .005})
    bore = radii[0] if radii else None
    bands = {d['dimension']: d for d in details(spec['type'])}
    def check(label, value, suffix=''):
        d=bands[label]; lo,hi=float(d['lower']),float(d['upper'])
        rows.num(label+suffix,(lo+hi)/2,value,max((hi-lo)/2, .005),
                 d['source']+' 2019 US p.'+d['page'], 'Measured from exact coaxial edge stations.')
    for side in ('front','back'):
        stations = sorted((x if side=='front' else length-x,r) for x,r in circles) if length is not None else []
        face = [r for x,r in stations if abs(x)<.005 and bore is not None and r>bore+.005]
        face_r = min(face) if face else None
        plain = spec['type'].startswith('SHT') or (spec['type']=='MPKZ' and side=='back')
        tangent = sorted((x,r) for x,r in stations if x>.005 and (length is None or x<length/2) and bore is not None and abs(r-bore)<.005)
        extent = tangent[0][0] if tangent else None
        if plain:
            label='bore outlet radius' if spec['type']=='MPKZ' else 'bore end rounds (2)'
            check(label,face_r-bore if face_r is not None else None,' '+side+' radial')
            check(label,extent,' '+side+' axial')
        else:
            # The cone is the straight profile edge that starts where the bore ends;
            # other circles (the barrel, a counterbore) may lie beside it.
            local = [[(x if side=='front' else length-x, r) for x,r in line] for line in profile] if length is not None else []
            cone = [far for line in local for near,far in (line, line[::-1])
                    if extent is not None and math.dist(near,(extent,bore))<.005 and far[1]>bore+.005 and far[0]<extent]
            t = cone[0] if len(cone)==1 else None
            slope = (t[1]-bore)/(extent-t[0]) if t else None
            angle = math.degrees(math.atan(slope)) if slope is not None else None
            # Face tangent and cone tangent determine the blending circle.
            radius = (t[0]**2+(t[1]-face_r)**2)/(2*t[0]) if t and face_r is not None else None
            check('detail A radius',radius,' '+side)
            check('detail A angle',angle,' '+side)
            check('detail A opposite-side extent' if side=='back' else 'detail A extent',extent,' '+side)
    if spec['type']=='MPKZ':
        outer = radii[1] if len(radii)>1 else None
        flange = radii[-1] if len(radii)>2 else None
        front = [r for x,r in circles if abs(x)<.005]
        check('flange rim radius',flange-max(front) if flange is not None and front else None)
        rim_stations=[x for x,r in circles if flange is not None and abs(r-flange)<.005 and x>.005]
        check('flange rim radius',min(rim_stations) if rim_stations else None,' axial')
        # Root radial tangent lies in the flange back plane.
        thickness=float(spec['flange_t_mm'])+(float(spec['flange_t_lower_mm'])+float(spec['flange_t_upper_mm']))/2 if 'flange_t_lower_mm' in spec else float(spec['flange_t_mm'])
        roots=[r-outer for x,r in circles if outer is not None and abs(x-thickness)<.005 and r>outer+.005 and (flange is None or r<flange-.005)]
        check('shoulder root radius',min(roots) if roots else None)
        root_stations=[x-thickness for x,r in circles if outer is not None and abs(r-outer)<.005 and x>thickness+.005]
        check('shoulder root radius',min(root_stations) if root_stations else None,' axial')
