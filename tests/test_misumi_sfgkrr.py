"""Catalog size, reader agreement, recipe, and feature-location regression tests. No CAD build."""
import copy
import csv
import json
from pathlib import Path
import unittest
from runtime import registry, recipe_static, row_check, fieldtemplate
from tests import rhai_reader
ID = "misumi.sfgkrr.grooved-keyway-shaft"
GEN = next(g for g in registry.generators() if g.id == ID)
CAT = GEN.module("catalogue")
CHECK = GEN.module("check")
PKG = GEN.dir / "parametric" / CAT.DESIGN
READER = rhai_reader.readers(GEN.dir)[CAT.DESIGN]

def sample(part):
    """Independent synthetic measurement fixture: nominal fit surfaces, not generated geometry."""
    r={k:float(v) for k,v in part.row.items() if k not in ("source","page","status")}
    d=r["D"]+(r["D_lower"]+r["D_upper"])/2
    b=r["b"]+(r["b_lower"]+r["b_upper"])/2
    z=d/2-r["t"]
    faces=[{"cylinder":{"radius":d/2,"axis":[1,0,0],"origin":[0,0,0]}}]
    def plane(c,n): faces.append({"surface_type":"plane","centroid":c,"plane_normal":n})
    plane([part.KA+part.A/2,0,z],[0,0,1])
    plane([part.KA+part.A/2,-b/2,z+.4],[0,1,0])
    plane([part.KA+part.A/2,b/2,z+.4],[0,-1,0])
    for x in (part.KA+b/2,part.KA+part.A-b/2): faces.append({"cylinder":{"radius":b/2,"axis":[0,0,1],"origin":[x,0,z]}})
    root=(r["r_min"]+r["r_max"])/2
    for side in (-1,1):
        faces.append({"surface_type":"cylinder","centroid":[part.KA+part.A/2,side*(b/2-root),z+root],"cylinder":{"radius":root,"axis":[1,0,0],"origin":[0,side*(b/2-root),z+root]}})
    circles=[(0,d/2-.5),(.5,d/2),(part.L-.5,d/2),(part.L,d/2-.5)]
    if part.grooves:
        circles += [(part.F-r["groove_m"],r["groove_d"]/2),(part.F,r["groove_d"]/2),(part.L-part.S,r["groove_d"]/2),(part.L-part.S+r["groove_m"],r["groove_d"]/2)]
    edges=[{"start":[x,r,0],"mid":[x,-r,0],"end":[x,r,0]} for x,r in circles]
    body={"closed":True,"bbox":{"min":[0,-d/2,-d/2],"max":[part.L,d/2,d/2]}}
    return {"bodies":[body]},faces,edges

def verdict(part,fixture=None):
    rows=CHECK.evaluate(part,*(fixture or sample(part)))
    return {r[1]:r[0] for r in rows.rows}

class Family(unittest.TestCase):
    def test_d10_groove_width_uses_common_p853_upper_deviation(self):
        part=GEN.parse('SFGKRR10-200-F10-S15-KA30-A50')
        self.assertEqual(float(part.row['groove_upper_m']),.14)
        # Keep inner walls fixed and move each outer wall: 1.27 is above
        # the old 1.25 limit but within the printed 1.15 + 0.14 interval.
        for width,valid in ((1.15,True),(1.27,True),(1.29,True),(1.30,False),(1.14,False)):
            m,f,e=sample(part)
            for edge in e[4:]:
                x=edge['start'][0]
                station=part.F-width if x<part.F else part.L-part.S+width if x>part.L-part.S else x
                for point in edge.values(): point[0]=station
            rows=verdict(part,(m,f,e))
            self.assertEqual(rows['m left groove width'],valid,width)
            self.assertEqual(rows['m right groove width'],valid,width)

    def test_restored_sizes_use_corroborated_fit_signs_for_all_sold_types(self):
        expected={'6':(-.012,-.004)}
        for key,limits in expected.items():
            self.assertNotIn(key,CAT.REFUSALS)
            row=CAT.SIZES[key]
            self.assertEqual((float(row['D_lower']),float(row['D_upper'])),limits)
            for typ in CAT.TYPES:
                code=typ+key+'-200-F10-S15-KA30-A50'
                with self.subTest(code=code):
                    part=GEN.parse(code)
                    self.assertTrue(any(c.valid and c.code==code for c in GEN.codes()))
                    self.assertEqual(READER.parse(code)[0]['configuration'],key)
                    self.assertFalse([v for v in verdict(part).values() if v is False])

    def test_readme_discloses_coarser_availability_grids(self):
        self.assertIn('Lengths follow the ordering tables; the availability grids on pp.857 and 861 are coarser.',(GEN.dir/'README.md').read_text())

    def test_every_printed_diameter_and_tolerance(self):
        expected=[6, 8, 10, 12, 13, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40, 50]
        self.assertEqual({int(k) for k in CAT.SIZES},set(expected))
        for key,r in CAT.SIZES.items():
            self.assertLess(float(r["D_lower"]),float(r["D_upper"]))
            if CAT.FIT=="g6": self.assertLess(float(r["D_upper"]),0)
            else: self.assertEqual(float(r["D_upper"]),0)
            d=int(key)
            self.assertEqual(float(r["l_max"]),500 if d<=8 else 800 if d==10 else 900 if d in (12,13) else 1000)
        self.assertEqual(float(CAT.SIZES["20"]["b"]),6)
        self.assertEqual(float(CAT.SIZES["20"]["t"]),3.5)
        if CAT.GROOVES:
            self.assertEqual(float(CAT.SIZES["20"]["groove_m"]),1.35)
            self.assertEqual(float(CAT.SIZES["20"]["groove_d"]),19)
            self.assertEqual(float(CAT.SIZES["50"]["groove_m"]),2.2) if "50" in CAT.SIZES else None

    def test_all_samples_and_refusals_agree_with_reader(self):
        rows=set()
        for entry in GEN.codes():
            with self.subTest(code=entry.code):
                if entry.valid:
                    p=GEN.parse(entry.code)
                    result=READER.parse(entry.code)[0]
                    self.assertEqual(result["properties"]["part_number"],p.code)
                    self.assertEqual(result["configuration"],p.no)
                    self.assertEqual(result["parameters"]["key_at"],p.KA)
                    rows.add(p.no)
                else:
                    with self.assertRaises(ValueError) as e: GEN.parse(entry.code)
                    got,why=rhai_reader.read(GEN.dir,entry.code)
                    self.assertIsNone(got)
                    if why == 'no template':
                        self.assertRegex(str(e.exception),r'^`.*` is not a .* ordering code$')
                    else: self.assertEqual(why,str(e.exception))
                    self.assertIn('  # '+str(e.exception),(GEN.dir/"codes.txt").read_text())
        self.assertEqual(rows,set(CAT.SIZES))

    def test_each_range_boundary(self):
        typ="SFGKRR"
        for key,r in CAT.SIZES.items():
            f=int(float(r["fs_min"])) if CAT.GROOVES else 0
            tail=f"-F{f}-S{f}-KA{f+1}-A" if CAT.GROOVES else "-KA1-A"
            tail+=str(int(float(r["b"])))
            for length,inside in ((float(r["l_min"]),True),(float(r["l_min"])-.1,False),(float(r["l_max"]),True),(float(r["l_max"])+.1,False)):
                code=f"{typ}{key}-{length:g}{tail}"
                if inside: self.assertEqual(READER.parse(code)[0]["properties"]["part_number"],GEN.parse(code).code)
                else:
                    with self.assertRaises(ValueError): GEN.parse(code)
                    self.assertIsNone(rhai_reader.read(GEN.dir,code)[0])

    def test_tables_and_recipe_rows_match_data(self):
        for name,want in GEN.module("tables").tables(CAT.DESIGN).items():
            with (PKG/"tables"/name).open(newline="") as f: self.assertEqual(list(csv.reader(f)),want)
        self.assertEqual(recipe_static.check(PKG),[])
        result=row_check.check(GEN)
        self.assertEqual(result.findings,[])
        self.assertEqual(result.unmapped,[])
        commands=json.loads((PKG/(CAT.DESIGN+".recipe.json")).read_text())["commands"]
        self.assertLessEqual(sum(c['command']=='parameters.add' for c in commands),64)
        self.assertEqual(commands[-1]['command'],'config.activate')
        self.assertNotIn('g',[c['params']['name'] for c in commands if c['command']=='parameters.add'])

    def test_new_codes_have_no_foreign_template(self):
        # A prefix can only exclude a design when it is complete; long choice
        # lists and empty prefixes conservatively fall back to the full matcher.
        def normalized(text):
            return ''.join(c for c in text.upper() if c not in fieldtemplate.SEPARATORS)
        foreign=[]
        for gen in registry.generators():
            if gen.id == ID: continue
            for manifest in gen.dir.glob('parametric/*/generator.toml'):
                templates=fieldtemplate.load(manifest.parent)
                prefixes=[]
                for template in templates.templates:
                    large=any(n[0]=='field' and n[1].kind in ('choice','map') and len(n[1].values if n[1].kind=='choice' else n[1].map)>64 for n in template.nodes)
                    prefixes += [''] if large else (fieldtemplate.prefixes(template) or [''])
                foreign.append((manifest.parent,templates,[normalized(p) for p in prefixes]))
        for code in (c.code for c in GEN.codes() if c.valid):
            norm=normalized(code)
            for path,templates,prefixes in foreign:
                if any(norm.startswith(p) for p in prefixes):
                    self.assertIsNone(templates.match(code),f'{code} is read by {path}')

    def test_checker_rejects_mirror_swaps_and_changed_features(self):
        part=GEN.parse("SFGKRR20-200-F10-S15-KA30-A50")
        good=sample(part)
        self.assertTrue(all(verdict(part,good).values()))
        # Mirror +Z to -Z: no keyway floor remains on the specified side.
        moved=copy.deepcopy(good)
        for f in moved[1]:
            if f.get('centroid'): f['centroid'][2]=-f['centroid'][2]
        self.assertFalse(verdict(part,moved)['t +Z crest to keyway floor'])
        # A cylindrical seam or unrelated flat outside the feature must not satisfy a missing floor.
        moved=copy.deepcopy(good); moved[1][1]['surface_type']='cylinder'
        self.assertFalse(verdict(part,moved)['t +Z crest to keyway floor'])
        moved=copy.deepcopy(good); moved[1][1]['centroid'][0]=part.L+10
        self.assertFalse(verdict(part,moved)['t +Z crest to keyway floor'])
        moved=copy.deepcopy(good); moved[1][1]['centroid'][2]-=.3
        self.assertFalse(verdict(part,moved)['t +Z crest to keyway floor'])
        moved=copy.deepcopy(good); moved[1][2]['centroid'][1]-=.1
        self.assertFalse(verdict(part,moved)['b -1Y keyway wall from center'])
        moved=copy.deepcopy(good)
        moved[1][:]=[f for f in moved[1] if not (f.get('cylinder') and f.get('centroid'))]
        self.assertFalse(verdict(part,moved)['keyway root round walls'])
        self.assertFalse(verdict(part,moved)['r chosen keyway root radius'])
        # Swap KA and A: the endpoint cylinders move without borrowing expected dimensions.
        moved=copy.deepcopy(good)
        for f in moved[1]:
            c=f.get('cylinder')
            if c and abs(c['axis'][2])>.99:
                if c['origin'][0]<part.KA+part.A/2: c['origin'][0]+=part.A-part.KA
        self.assertFalse(verdict(part,moved)['KA left end to keyway start'])
        self.assertFalse(verdict(part,moved)['A complete keyway length'])
        if part.grooves:
            moved=copy.deepcopy(good)
            for edge in moved[2][4:]:
                for point in edge.values(): point[0] += part.S-part.F if point[0]<part.L/2 else part.S-part.F
            got=verdict(part,moved)
            self.assertFalse(got['F left groove inner wall']); self.assertFalse(got['S right groove inner wall'])
            # Change only one end's root diameter: its own named row must fail.
            moved=copy.deepcopy(good)
            for edge in moved[2][4:6]:
                for point in edge.values(): point[1]*=.9
            self.assertFalse(verdict(part,moved)['d left groove root'])
            self.assertTrue(verdict(part,moved)['d right groove root'])

if __name__ == "__main__": unittest.main()
