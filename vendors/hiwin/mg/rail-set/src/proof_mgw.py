"""Rail end-face overlays of the MGW sizes on the p.89 end views (printed p.89 is PDF page 92, zero-based index 91).

The views are drawn at one scale in x and y, to the printed dimensions of MGW2C, MGW3C, MGW9C, MGW14C and MGW15C. The MGW9 view also
stands for MGW7 and MGW12, so for those two it is a borrowed view and the overlay says nothing about their size.
"""
from .mgw import RAILS

PAGE = 91
# view: the scale (pt per mm, the drawn W over the printed W), the left side of the block and the rail base, in page points.
_VIEWS = {'2': (4.1138, 204.388, 138.109), '3': (4.1137, 200.435, 209.175), '9': (2.0580, 193.855, 294.957),
          '14': (2.2563, 169.256, 391.817), '15': (2.0332, 164.145, 488.503)}
_BLOCK = {'2': (10, 3, 4), '3': (12, 3, 4.5), '9': (30, 6, 12), '14': (50, 10, 15), '15': (60, 9, 16)}       # printed W, N, H of the view
EDGE = .03        # the seal line runs 0.05 mm (0.1 pt) outside the rail: the box must stay inside it


def view(size):
    drawn = size if size in _VIEWS else '9'
    scale, left, base = _VIEWS[drawn]
    width, side, height = _BLOCK[drawn]
    rail = RAILS[drawn]
    x0 = left + side*scale
    return dict(page=PAGE, stroke_pt=.391, split=True,
                clip=[left-1, base-height*scale-1, left+width*scale+1, base+1],
                rail=[x0-EDGE, base-rail['HR']*scale-EDGE, x0+rail['WR']*scale+EDGE, base+EDGE],
                size_mm=(RAILS[size]['WR'], RAILS[size]['HR']), origin_mm=(0, RAILS[size]['HR']/2),
                borrowed_drawing=None if drawn == size else dict(vendor='HIWIN', drawn='MGW9', requested='MGW'+size, page=89))


def notes(part, scale_note):
    block, rail = part.block, part.rail
    name = f'MGW{part.size}{part.block_type}'
    groove = (f"The side groove on the left of the block (seen from the front end) is measured: radius {part.look['groove_r']:g} mm, "
              f"depth {part.look['groove_depth']:g} mm, center {part.look['groove_z']:g} mm above the rail base."
              if part.look.get('groove_r') else
              'GAP: the side groove of the block is not modeled for this size: p.89 does not show it at a measurable size.')
    return [scale_note,
            'The MGW7, MGW9, MGW12 view is drawn to MGW9C; the other views are drawn to their own C block.',
            'GAP: envelope-only comparison. The raceway grooves, chamfers, the mark on the rail underside and the MGW15 bottom recess are drawn '
            'without a dimension and not modeled. They stay visible in the overlay; no full-profile match is claimed.',
            groove,
            'The block is not in this section; its printed dimensions are spec rows.',
            f"GAP: HIWIN G99TE24-2410 printed p.89 table 2-4-19 (2) publishes {block['block_kg']:g} kg per {name} block and "
            f"{rail['rail_kgm']:g} kg/m for the rail. End caps, seals and raceways are omitted, so no mass comparison is made."]
