"""End-view diagnostic overlays; printed labels take precedence over artwork."""
from .catalogue import parse
URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Original catalog PDF page index 91 = printed p.88. Local extracts use page 0.
# tools/proof strokes on both clips identifies the outline stroke as 0.46 pt.
DRAWINGS = {
    size: dict(url=URL, page=91, clip=clip, stroke_pt=.46,
               size_mm=(width,height), origin_mm=(-width/2,0))
    for size,width,height,clip in [
        ('7',17,8,[125,336,175,362]),
        ('9',20,10,[125,336,175,362]),
        ('12',27,13,[125,336,175,362]),
        ('15',32,16,[113,433,190,473])]
}

def drawing(code):
    p = parse(code)
    # First block's end face: the rail runs through it. x=0 contains only rail.
    at = p.rail_length/2-(p.n_blocks-1)*(p.block['L']+10)/2-p.block['L']/2
    return dict(DRAWINGS[p.size],plane='x',at=at,pad=.1,
                source_html='HIWIN G99TE24-2410 printed p.88 table (1)')

def dimensions(code, props, drw):
    p = parse(code)
    x0,x1,y0,y1 = props['bbox']
    return [dict(item=label,tier=1,printed=expected,drawing=None,ours=actual,tol=.005,
                 note='End section: block and rail assembly')
            for label,expected,actual in [('W',p.block['W'],x1-x0),('H',p.block['H'],y1-y0)]]

def independent(code, props, build):
    return []

def notes(code, props, drw):
    return [f"End-view x/y scale ratio: {drw.get('scale_x_vs_y',1):.6f}. p.88 draws one end view for MGN7, MGN9 and MGN12: it is to scale for MGN9 (0.999) and not for MGN7 (0.940) or MGN12 (0.962); MGN15 has its own (0.994).",
            'GAP: overlay is diagnostic. Raceway, end-region steps and screws are not modeled; no drawing-match claim.',
            'GAP: printed block kg and rail kg/m are listed in the checker; plastic end caps, seals and steel raceways are omitted; volume is diagnostic only.']
