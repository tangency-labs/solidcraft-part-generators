"""Measure only the region belonging to each feature; data/ is independent of recipe tables."""
import math
from .catalogue import DATA
from runtime.table import read_csv
from runtime.check import Rows, GAP, run_measure, hole_cylinders, uniq
EPS = 1e-5
TOLERANCES = read_csv(DATA / "tolerances.csv")
CHAMFER = float(read_csv(DATA / "rules.csv")[0]["value"])

def single(values):
    values = uniq(values, tol=EPS)
    return values[0] if len(values) == 1 else None

def general(value):
    for row in TOLERANCES:
        if float(row["over"]) < value <= float(row["to"]): return float(row["band"])
    return EPS  # No general tolerance printed below or at 2 mm; compare the nominal geometry only.

def limits(rows,name,nominal,low,high,got,source):
    rows.num(name,nominal+(low+high)/2,got,(high-low)/2,source)

def circles(edges):
    result=[]
    for e in edges:
        p=[e.get(k) for k in ("start","mid","end")]
        if not all(isinstance(v,(list,tuple)) and len(v)==3 for v in p): continue
        if max(math.dist(a,b) for a in p for b in p) < EPS: continue
        rs=[math.hypot(v[1],v[2]) for v in p]; xs=[v[0] for v in p]
        if max(rs)-min(rs)<EPS and max(xs)-min(xs)<EPS: result.append((rs[0],xs[0]))
    return result

def evaluate(part,measurement,faces,edges):
    rows=Rows(); r={k:float(v) for k,v in part.row.items() if k not in ("source","page","status")}
    src="S1 2019 US p."+part.row["page"]; common="S2 2019 US p.853"
    bodies=measurement.get("bodies",[])
    rows.eq("one closed shaft",1,len(bodies) if all(b.get("closed") for b in bodies) else 0,src)
    box=bodies[0].get("bbox",{}) if len(bodies)==1 else {}
    lo,hi=box.get("min"),box.get("max")
    rows.num("left end X",0,lo[0] if lo else None,EPS,src)
    rows.num("L end to end",part.L,hi[0]-lo[0] if lo and hi else None,general(part.L),common)
    cs=hole_cylinders(faces,tol=EPS)
    outer=[c for c in cs if abs(c["axis"][0])>.99999 and math.hypot(c["origin"][1],c["origin"][2])<EPS]
    od=2*max((c["radius"] for c in outer),default=0) or None
    limits(rows,"D shaft cylinder",r["D"],r["D_lower"],r["D_upper"],od,src)
    for axis,label in ((1,"Y"),(2,"Z")):
        limits(rows,"D envelope "+label,r["D"],r["D_lower"],r["D_upper"],hi[axis]-lo[axis] if lo and hi else None,src)
    # +Z floor and +/-Y walls must belong to the closed keyway's own axial region.
    planes=[f for f in faces if f.get("surface_type")=="plane" and f.get("centroid") and f.get("plane_normal")]
    floors=[f["centroid"][2] for f in planes if abs(f["plane_normal"][2])>.99999 and part.KA-EPS < f["centroid"][0] < part.KA+part.A+EPS and abs(f["centroid"][1])<EPS and f["centroid"][2]>0]
    floor=single(floors)
    limits(rows,"t +Z crest to keyway floor",r["t"],0,r["t_upper"],od/2-floor if od and floor is not None else None,src)
    walls=[]
    for sign in (-1,1):
        wall=single([f["centroid"][1] for f in planes if abs(f["plane_normal"][1])>.99999 and sign*f["centroid"][1]>0 and part.KA-EPS < f["centroid"][0] < part.KA+part.A+EPS and f["centroid"][2]>0])
        walls.append(wall)
        limits(rows,f"b {sign:+}Y keyway wall from center",r["b"]/2,r["b_lower"]/2,r["b_upper"]/2,sign*wall if wall is not None else None,src)
    slot=[c for c in cs if abs(c["axis"][2])>.99999 and abs(c["origin"][1])<EPS and part.KA-r["b"] < c["origin"][0] < part.KA+part.A+r["b"]]
    slot.sort(key=lambda c:c["origin"][0])
    rows.eq("closed keyway end cylinders",2,len(slot),src)
    if len(slot)==2:
        left,right=slot
        a=left["origin"][0]-left["radius"]; b=right["origin"][0]+right["radius"]
    else: a=b=None
    rows.num("KA left end to keyway start",part.KA,a,general(part.KA),common)
    rows.num("A complete keyway length",part.A,b-a if a is not None else None,general(part.A),common)
    # Long root rounds have X axes displaced from the shaft axis; require their
    # centroids inside this keyway, so cylinder seams elsewhere cannot stand in.
    rounds=[]
    for face in faces:
        c=face.get("cylinder"); center=face.get("centroid")
        if not c or not center or abs(c["axis"][0]) < .99999: continue
        if not part.KA < center[0] < part.KA+part.A or center[2] <= 0: continue
        if abs(c["origin"][1]) < EPS or c["origin"][2] <= 0: continue
        rounds.append(c)
    root=single([c["radius"] for c in rounds])
    rows.eq("keyway root round walls",2,len(rounds),src)
    rows.true("r root rounds inside printed interval",root is not None and r["r_min"]-EPS <= root <= r["r_max"]+EPS,src)
    rows.gap("r chosen keyway root radius",(r["r_min"]+r["r_max"])/2,root,src,"chosen midpoint; never checked as an exact dimension")
    # A mirrored slot has no +Z floor and fails t, regardless of its envelope.
    rings=circles(edges)
    for side,end,sign in (("left",0,1),("right",part.L,-1)):
        rim=single([v for v,x in rings if abs(x-end)<EPS])
        shoulder=[sign*(x-end) for v,x in rings if od and abs(2*v-od)<EPS and sign*(x-end)>EPS]
        rows.num(f"C0.5 {side} radial leg",CHAMFER,od/2-rim if od and rim is not None else None,.005,src)
        rows.num(f"C0.5 {side} axial leg",CHAMFER,min(shoulder) if shoulder else None,.005,src)
    if part.grooves:
        for side,inner,sign in (("left",part.F,-1),("right",part.L-part.S,1)):
            # Pick by axial end region before measuring diameter, never by nearest expected radius.
            candidates=[(v,x) for v,x in rings if .5+EPS < x < part.L-.5-EPS and abs(x-inner)<r["groove_m"]+1 and od and 2*v<od-EPS]
            stations=uniq([x for v,x in candidates],tol=EPS)
            root=single([v for v,x in candidates])
            if len(stations)==2:
                wall=max(stations) if side=="left" else min(stations)
                width=stations[1]-stations[0]
            else: wall=width=None
            got=wall if side=="left" else part.L-wall if wall is not None else None
            rows.num("F left groove inner wall" if side=="left" else "S right groove inner wall",part.F if side=="left" else part.S,got,general(part.F if side=="left" else part.S),common)
            limits(rows,f"m {side} groove width",r["groove_m"],0,r["groove_upper_m"],width,common)
            limits(rows,f"d {side} groove root",r["groove_d"],r["groove_lower"],r["groove_upper"],2*root if root is not None else None,common)
    rows.rows.append((GAP,"material, finish and roughness","stated","-","",src,"not geometry; never checked"))
    return rows

def reply(value,key):
    if isinstance(value,list): value=value[0]
    return value.get(key,[])

def check(part,design,out):
    result=run_measure(design,[{"command":"inspect.measure","params":{}},{"command":"model.faces","params":{"body":part.code}},{"command":"model.edges","params":{"body":part.code}}],out,"keyway-shaft")
    return evaluate(part,result[0],reply(result[1],"faces"),reply(result[2],"edges"))
