"""Competing real-format surfaces must not establish unrelated dimensions."""
import csv
import unittest
from pathlib import Path
from qe_reply_fixture import steel
from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'

class RealSelection(unittest.TestCase):
    def test_complete_steel_sections_and_independent_steps(self):
        with (ROOT/'data/blocks.csv').open() as f:
            records = list(csv.DictReader(f))
        for row in records:
            with self.subTest(model=row['key']):
                part = parse(row['key']+'ZAC')
                measure, reply, edges = steel(row)
                faces = reply['faces']
                self.assertTrue(edges['edges'])
                actual = check.block_step_measurements(part, measure, faces)
                for label in ('T','T1'):
                    if row[label]=='NONE':
                        continue
                    self.assertAlmostEqual(actual[label], float(row[label]))
                    # Remove or move only this land. Leave bottoms, tunnel roof,
                    # blind floors, split cylinders and the other land intact.
                    z = float(row['H'])-float(row[label])
                    selected = [f for f in faces if f.get('plane_normal')==[0,0,-1]
                                and abs(f['centroid'][2]-z)<1e-6]
                    self.assertTrue(selected)
                    for missing in (False,True):
                        changed = []
                        for face in faces:
                            if face in selected:
                                if missing:
                                    continue
                                face = dict(face, centroid=[*face['centroid'][:2],z-.1])
                            changed.append(face)
                        wrong = check.block_step_measurements(part, measure, changed)
                        self.assertFalse(next(r[0] for r in check.evaluate(part,wrong).rows if r[1]==label))
                # Arbitrary on-surface points can be near an edge. Classification
                # follows the centroid, never a point chosen by the kernel.
                changed = [dict(f, point=[0,0,f['centroid'][2]]) if 'plane_normal' in f else f for f in faces]
                self.assertEqual(actual, check.block_step_measurements(part, measure, changed))

    def test_negative_end_port_intersects_cap_for_every_recipe(self):
        import json
        for path in ROOT.glob('parametric/*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            ports = [c['params'] for c in commands if c['command']=='solid.cylinder'
                     and 'EndPort-1' in c['params'].get('name','')]
            self.assertTrue(ports)
            for port in ports:
                self.assertIn('-seal_length/2+0.5',port['base'][1])
                self.assertEqual(port['height'],'0.8')

    def test_each_mounting_feature_fails_with_other_surfaces_present(self):
        from copy import deepcopy
        with (ROOT/'data/blocks.csv').open() as f:
            records = list(csv.DictReader(f))
        for row in records:
            part = parse(row['key']+'ZAC')
            measure, reply, _ = steel(row)
            nominal = check.block_hole_measurements(part, measure, reply['faces'])
            for label in ('B','B1','C','hole_d'):
                if row[label]=='NONE':
                    continue
                self.assertAlmostEqual(nominal[label],float(row[label]))
                faces = deepcopy(reply['faces'])
                cylinders = [f for f in faces if 'cylinder' in f]
                # Change both split patches of one wall only.
                origin = cylinders[0]['cylinder']['origin'][:]
                for face in cylinders:
                    c = face['cylinder']
                    if c['origin']==origin:
                        if label=='hole_d':
                            c['radius'] += .1
                        else:
                            c['origin'][1 if label=='C' else 0] += .1
                wrong = check.block_hole_measurements(part,measure,faces)
                self.assertFalse(next(r[0] for r in check.evaluate(part,wrong).rows if r[1]==label))
                missing = [f for f in reply['faces'] if f.get('cylinder',{}).get('origin')!=origin]
                self.assertNotIn(label,check.block_hole_measurements(part,measure,missing))

    def test_fixture_uses_only_observed_host_fields(self):
        with (ROOT/'data/blocks.csv').open() as f:
            row = next(csv.DictReader(f))
        _, faces, edges = steel(row)
        for face in faces['faces']:
            self.assertLessEqual(set(face), {'index','name','exact','surface_type',
                                 'area','centroid','point','plane_normal','cylinder'})
        for edge in edges['edges']:
            self.assertEqual(set(edge), {'index','name','start','mid','end','length'})
