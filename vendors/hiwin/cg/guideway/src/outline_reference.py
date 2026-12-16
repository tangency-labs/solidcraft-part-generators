"""Recipe end-outline diagnostic, without building a part.

Only prismatic stock and cutters contribute to the projected fit outline.
Local holes, lubrication ports and the nipple do not change that silhouette.
This is a recipe-to-vector comparison, not a substitute for kernel checks.
"""
import math
from . import recipe
from .guideway import parse, sealed_length


def polygons(code):
    part = parse(code)
    design = 'cg-guideway' if part.kind == 'rail' else 'cg-block'
    key = f'CGR{part.size}' if part.kind == 'rail' else part.model
    values, suppressed, _, _ = recipe.configurations(design)[key]
    env = {k: float(v) for k,v in values.items()}
    env.update({k: float(v) for k,v,_ in recipe.reader_parameters(design)})
    if part.kind == 'block':
        env['seal_extra'] = sealed_length(part.model, part.options)-float(recipe.blocks()[part.model]['L'])
        env.update({k: float(v['value']) for k,v in recipe.rows('profile-allowance.csv', 'name').items()})
        for command in recipe.channel_parameters():
            p = command['params']
            env[p['name']] = eval(p['expression'], {'__builtins__': {}}, env)
    def number(value):
        return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, env)) if isinstance(value,str) else float(value)
    result = []
    for command in recipe.recipe(design)['commands']:
        kind, p = command['command'], command['params']
        if suppressed.get(p.get('name')):
            continue
        if kind == 'sketch.create':
            start = number(p['plane']['origin'][1])
        elif kind == 'sketch.line':
            points = [(-number(x),number(z)) for x,z in p['points']]
        elif kind == 'solid.extrude':
            result.append((p.get('operation','new'), start, start+number(p['distance']), points))
        elif kind == 'solid.box':
            x,y,z = map(number,p['corner'])
            dx,dy,dz = (number(p[k]) for k in ('length','width','height'))
            result.append((p.get('operation','new'), y,y+dy,
                           [(x,z),(x+dx,z),(x+dx,z+dz),(x,z+dz)]))
    return result


def inside(point, polygon):
    x,z = point
    hit = False
    for (a,b),(c,d) in zip(polygon,polygon[1:]+polygon[:1]):
        if (b > z) != (d > z) and x < a+(c-a)*(z-b)/(d-b):
            hit = not hit
    return hit


def boundary(operations):
    """Boundary of the union of all Y slices, splitting every crossing.

    Classification tests both sides of each candidate segment. Thus hidden
    cap/core seams and pocket edges disappear instead of inflating distances.
    """
    levels = sorted({v for _,a,b,_ in operations for v in (a,b)})
    slices = [(a+b)/2 for a,b in zip(levels,levels[1:])]
    def material(point):
        hits = [inside(point, poly) for _,_,_,poly in operations]
        for y in slices:
            present = False
            for (op,a,b,_),hit in zip(operations,hits):
                if a < y < b and hit:
                    present = op != 'cut'
            if present:
                return True
        return False
    segments = [(a,b) for _,_,_,poly in operations for a,b in zip(poly,poly[1:]+poly[:1])
                if math.dist(a,b) > 1e-9]
    cross = lambda a,b: a[0]*b[1]-a[1]*b[0]
    sub = lambda a,b: (a[0]-b[0],a[1]-b[1])
    result = {}
    for a,b in segments:
        ab = sub(b,a)
        marks = {0.,1.}
        for c,d in segments:
            cd,ac = sub(d,c),sub(c,a)
            den = cross(ab,cd)
            if abs(den) > 1e-12:
                t,u = cross(ac,cd)/den,cross(ac,ab)/den
                if -1e-10 <= t <= 1+1e-10 and -1e-10 <= u <= 1+1e-10:
                    marks.add(max(0.,min(1.,t)))
            elif abs(cross(ac,ab)) < 1e-9:
                length2 = sum(v*v for v in ab)
                for q in (c,d):
                    aq = sub(q,a)
                    t = sum(v*w for v,w in zip(aq,ab))/length2
                    if 0 < t < 1:
                        marks.add(t)
        marks = sorted(marks)
        for t,u in zip(marks,marks[1:]):
            if u-t < 1e-10:
                continue
            p,q = [(a[0]+v*ab[0],a[1]+v*ab[1]) for v in (t,u)]
            length = math.dist(p,q)
            mid = ((p[0]+q[0])/2,(p[1]+q[1])/2)
            normal = (-(q[1]-p[1])/length*1e-6,(q[0]-p[0])/length*1e-6)
            left = material((mid[0]+normal[0],mid[1]+normal[1]))
            right = material((mid[0]-normal[0],mid[1]-normal[1]))
            if left == right:
                continue
            if right:
                p,q = q,p
            key = tuple(sorted((tuple(round(v,8) for v in p),tuple(round(v,8) for v in q))))
            result[key] = (p,q)
    return list(result.values())


def properties(code):
    from runtime.proof.section import properties as section_properties
    # The proof frame is (Z,X). These are outline reference edges, never
    # fabricated SolidCraft replies or a generated model.
    segments = boundary(polygons(code))
    edges = []
    for i, (a,b) in enumerate(segments):
        start,end = [a[0],0,a[1]],[b[0],0,b[1]]
        edges.append(dict(index=i,start=start,end=end,
                          mid=[(x+y)/2 for x,y in zip(start,end)],length=math.dist(a,b)))
    result = section_properties({'edges': edges},'y',0)
    result['reference_label'] = 'Recipe full end outline; diagnostic comparison, not measured kernel geometry'
    result['plane'] = 'Recipe full end outline (diagnostic; not a measured kernel section)'
    return result
