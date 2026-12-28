"""Measure the unshrunk tube, never a modeled recovery state."""
import math
from runtime.check import Rows, GAP, hole_cylinders, run_measure

def evaluate(part, measurement, faces, edges=()):
    rows = Rows()
    r = part.row
    src = "S1 2019 US p.1980"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed unshrunk tube", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("Length, axial end to axial end", r["length"], hi[0]-lo[0] if lo and hi else None, .005, src)
    cyls = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < 1e-6]
    radii = sorted(c["radius"] for c in cyls)
    rows.eq("inner and outer coaxial walls", 2, len(radii), src)
    bore, outer = radii if len(radii) == 2 else (None, None)
    rows.num("Inner Dia., unshrunk bore", r["inner_d"], 2*bore if bore else None, r["inner_tolerance"], src)
    rows.num("Thickness, unshrunk wall", r["thick"], outer-bore if outer and bore else None, .005, src)
    planes = [f for f in faces if f.get("surface_type") == "plane"]
    rows.eq("two annular end faces", 2, len(planes), src)
    for side,x in (("start",0),("far",r["length"])):
        ends = [f["centroid"][0] for f in planes if abs(f.get("plane_normal",[0])[0]) > .999999 and abs(f["centroid"][0]-x) < .005]
        rows.num(side + " axial end", x, ends[0] if len(ends) == 1 else None, .005, src)
    rows.rows.append((GAP,"after-shrinking limits",str(r["recovered_max"]),"-","",src,"different physical state; never checked"))
    rows.rows.append((GAP,"material and color","catalog description","-","",src,"not geometry; never checked"))
    return rows

def _reply(result, key):
    return (result[0] if isinstance(result,list) else result).get(key,[])

def check(part, design, out):
    result = run_measure(design,[{"command":"inspect.measure","params":{}},{"command":"model.faces","params":{"body":part.code}}],out,"unshrunk-tube")
    return evaluate(part,result[0],_reply(result[1],"faces"))
