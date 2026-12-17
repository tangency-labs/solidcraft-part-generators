"""Offline contract checks for the HG generator."""
import importlib
import json
from pathlib import Path
import unittest

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'


class GuidewayTests(unittest.TestCase):
    def test_sample_acceptance_and_refusals(self):
        for line in (ROOT/'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        HG.parse(code[1:])
                else:
                    part = HG.parse(code)
                    if part.kind != 'block':
                        self.assertAlmostEqual(part.rail_length, (part.holes-1)*part.rail['P']+2*part.end_distance)

    def test_no_fillets_need_edge_clearance(self):
        recipe = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        self.assertFalse(any(c['command'] in ('sketch.fillet', 'solid.fillet') for c in recipe['commands']))

    def test_proof_import_has_no_pdf_dependency(self):
        proof = importlib.import_module('vendors.hiwin.hg.guideway.src.proof')
        self.assertEqual(set(proof.DRAWINGS), set(HG.SIZES))
        self.assertEqual(proof.drawing('HGR20R1000')['at'], 0)
        self.assertIn('table (1)', proof.drawing('HGH20CA')['source_html'])


class MountingMeasurementTests(unittest.TestCase):
    def test_rail_datums_reject_translation_for_every_size_and_mount(self):
        from runtime.check import Rows
        check = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        for size in HG.SIZES:
            for mount in ('R', 'T'):
                rail = HG.RAILS[size]
                length = 10*rail['P']+2*rail['Es']
                part = HG.parse('HGR'+size+mount+f'{length:g}')
                lo = [0, -part.rail['WR']/2, 0]
                hi = [part.rail_length, part.rail['WR']/2, part.rail['HR']]
                with self.subTest(size=size, mount=mount):
                    rows = Rows()
                    check.rail_datums(rows, part, dict(min=lo, max=hi))
                    self.assertTrue(all(r[0] is True for r in rows.rows))
                    for axis in range(3):
                        # Preserve every extent while translating the body.
                        shifted_lo, shifted_hi = lo.copy(), hi.copy()
                        shifted_lo[axis] += 1
                        shifted_hi[axis] += 1
                        rows = Rows()
                        check.rail_datums(rows, part, dict(min=shifted_lo, max=shifted_hi))
                        self.assertIs(rows.rows[axis][0], False)
                    rows = Rows()
                    check.rail_datums(rows, part, None)
                    self.assertTrue(all(r[0] is False for r in rows.rows))

    def test_missing_faces_fail(self):
        check = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        from runtime.check import Rows
        rows = Rows()
        check.mounting(rows, [], HG.parse('HGR20R1000'))
        self.assertTrue(rows.rows)
        self.assertTrue(all(row[0] is False for row in rows.rows))

    def test_measures_rail_axes_and_detects_pitch_error(self):
        check = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        from runtime.check import Rows
        part = HG.parse('HGR20R1000')
        faces = [dict(cylinder=dict(radius=d/2, axis=[0,0,1], origin=[20+i*60,0,0]))
                 for i in range(part.holes) for d in (6,9.5)]
        rows = Rows()
        check.mounting(rows, faces, part)
        self.assertTrue(all(r[0] is True for r in rows.rows))
        faces[2]['cylinder']['origin'][0] += 1
        rows = Rows()
        check.mounting(rows, faces, part)
        self.assertTrue(any(r[0] is False and 'P ' in r[1] for r in rows.rows))

    def test_nominal_holes_do_not_request_threads(self):
        recipe = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        holes = [c['params'] for c in recipe['commands'] if c['command']=='solid.hole']
        self.assertTrue(holes)
        self.assertTrue(all('thread' not in h and 'diameter' in h for h in holes))


class PrintedAuditTests(unittest.TestCase):
    def test_each_sample_has_printed_detail_and_mass_rows(self):
        from runtime.check import Rows
        checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        for line in (ROOT/'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code or code.startswith('!'):
                continue
            with self.subTest(code=code):
                part = HG.parse(code)
                rows = Rows()
                checker.catalogue_gaps(rows, part)
                labels = [r[1] for r in rows.rows]
                if part.kind != 'rail':
                    # T, T1 and T2 are measured from the model, so they are not omissions.
                    self.assertFalse({'block T', 'block T1', 'block T2', 'block H3'} & set(labels))
                    self.assertIn('block mass kg', labels)
                if part.kind != 'block':
                    self.assertIn('rail mass kg/m', labels)

    def test_top_and_bottom_rail_mass_are_distinct(self):
        from runtime.table import read_csv
        rows = {r['key']: r for r in read_csv(ROOT/'data/rail-masses.csv')}
        for size in HG.SIZES:
            self.assertGreater(float(rows['HGR'+size+'T']['mass_kg_m']),
                               float(rows['HGR'+size+'R']['mass_kg_m']))


class DeclaredOmissionTests(unittest.TestCase):
    def test_every_sample_omission_is_gap_without_fabricated_actual(self):
        from runtime.check import GAP, Rows
        checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        for line in (ROOT/'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code or code.startswith('!'):
                continue
            with self.subTest(code=code):
                rows = Rows()
                checker.catalogue_gaps(rows, HG.parse(code))
                self.assertTrue(rows.rows)
                self.assertTrue(all(r[0] == GAP for r in rows.rows))
                self.assertTrue(all(r[3] == '-' for r in rows.rows))
                self.assertTrue(all(r[5] and r[6] for r in rows.rows))

    def test_missing_model_still_fails_despite_declared_omissions(self):
        from unittest.mock import patch
        from runtime.check import GAP
        checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        with patch.object(checker, 'run_measure', return_value=[{'bodies': []}]):
            rows = checker.check(HG.parse('HGR20R1000'), 'unused', 'unused')
        self.assertTrue(any(r[0] is False for r in rows.rows))
        self.assertTrue(any(r[0] == GAP for r in rows.rows))
        outline = next(r for r in rows.rows if r[1] == 'catalog outline')
        self.assertEqual(outline[0], GAP)
        self.assertEqual(outline[3], '-')

    def test_omission_requires_explanation(self):
        from runtime.check import Rows
        checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        with self.assertRaises(ValueError):
            checker.omission(Rows(), 'unimplemented', 1, 'S7 p.38', ' ')


class OrderingRuleTests(unittest.TestCase):
    def test_interchangeable_accuracy_and_preload_limits(self):
        for code in ('HGR20R1000SP', 'HGR20R1000UP', 'HGH20CAZB', 'HGH20CASP'):
            with self.subTest(code=code), self.assertRaises(HG.CodeError):
                HG.parse(code)
        self.assertEqual(HG.parse('HGH20CA2R1000ZBUP').precision, 'UP')

    def test_specials_and_accessories_are_not_standard_geometry(self):
        for code in ('HGH20CAE', 'HGR20R1000E', 'HGH20CA2R1000II',
                     'HGR20R1000+RC'):
            with self.subTest(code=code), self.assertRaises(HG.NotModelled):
                HG.parse(code)
        for code in ('HGH20CA+BOGUS', 'HGH20CA+DD/KK', 'HGR20R1000+DD',
                     'HGH20CA+', 'HGH20CA+DD/DD'):
            with self.subTest(code=code), self.assertRaises(HG.CodeError) as raised:
                HG.parse(code)
            self.assertNotIsInstance(raised.exception, HG.NotModelled)

    def test_case_and_spacing_preserve_catalogue_fields(self):
        part = HG.parse('hg h 20 c a 2 r 1000 za h')
        self.assertEqual((part.size, part.preload, part.precision), ('20', 'ZA', 'H'))

    def test_seal_options_preserve_envelope(self):
        reference = HG.parse('HGH20CA')
        for option in ('ZZ', 'KK', 'DD', 'DD/E2', 'SE'):
            part = HG.parse('HGH20CA+'+option)
            self.assertEqual(part.block, reference.block)
            self.assertEqual(part.options, option)


class HoleDepthTests(unittest.TestCase):
    def measure(self, code, depth, missing=False, shifted=False, z_shift=0, edge_scale=1, bore_shift=0, bore_missing=False):
        from math import pi
        from runtime.check import Rows
        checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        part = HG.parse(code)
        block = part.block if part.kind == 'block' else None
        diameter = float(block['M'][1:]) if block else (part.rail['D'] if part.rail_mount == 'R' else float(part.rail['S'][1:]))
        count = 4 if block else part.holes
        nominal = block['M_depth'] if block else (part.rail['h'] if part.rail_mount == 'R' else part.rail['hT'])
        top = block['H'] if block else (part.rail['HR'] if part.rail_mount == 'R' else nominal)
        base = top-nominal+z_shift
        faces, edges = [], []
        for i in range(count):
            x = i*60
            faces.append(dict(cylinder=dict(radius=diameter/2, axis=[0,0,1], origin=[x,0,0])))
            for z in ([0] if missing else [0, depth]):
                z += base
                centre = x+1 if shifted else x
                edges.append(dict(start=[centre+edge_scale*diameter/2,0,z], end=[centre+edge_scale*diameter/2,0,z],
                                  mid=[centre-edge_scale*diameter/2,0,z], length=pi*diameter))
        if block is None and part.rail_mount == 'R':
            d = part.rail['d']
            for i in range(count):
                x = i*60
                faces.append(dict(cylinder=dict(radius=d/2, axis=[0,0,1], origin=[x,0,0])))
                levels = [0] if bore_missing else [0, part.rail['HR']-part.rail['h']]
                for z in levels:
                    z += bore_shift
                    edges.append(dict(start=[x+d/2,0,z], end=[x+d/2,0,z],
                                      mid=[x-d/2,0,z], length=pi*d))
        rows = Rows()
        checker.hole_depths(rows, edges, faces, part, block)
        return rows.rows

    def test_catalogue_depth_and_wrong_depth(self):
        for code, depth in [('HGR20R1000', 8.5), ('HGR25T640', 12), ('HGH20CA', 6)]:
            with self.subTest(code=code):
                self.assertTrue(all(r[0] is True for r in self.measure(code, depth)))
                self.assertTrue(any(r[0] is False for r in self.measure(code, depth+1)))

    def test_missing_or_wrong_axis_boundaries_fail(self):
        self.assertTrue(any(r[0] is False for r in self.measure('HGR20R1000', 8.5, missing=True)))
        self.assertTrue(any(r[0] is False for r in self.measure('HGR20R1000', 8.5, shifted=True)))

    def test_depth_does_not_hide_displaced_boundaries(self):
        for code, depth in [('HGR20R1000', 8.5), ('HGR25T640', 12), ('HGH20CA', 6), ('HGW30CA', 16)]:
            with self.subTest(code=code):
                rows = self.measure(code, depth, z_shift=1)
                self.assertTrue(any(r[0] is False and ' Z' in r[1] for r in rows))
                self.assertTrue(all(r[0] is True for r in rows if ' Z' not in r[1]))

    def test_boundary_radius_must_match_cylinder(self):
        rows = self.measure('HGR20R1000', 8.5, edge_scale=.5)
        self.assertTrue(any(r[0] is False for r in rows))

    def test_boundary_datums_for_every_size(self):
        for size in HG.SIZES:
            rail = HG.RAILS[size]
            length = format(4*rail['P']+2*rail['Es'], 'g')
            for code in ('HGR'+size+'R'+length, 'HGR'+size+'T'+length,
                         'HGH'+size+'CA', 'HGW'+size+'CA'):
                with self.subTest(code=code):
                    part = HG.parse(code)
                    depth = (part.block['M_depth'] if part.kind == 'block'
                             else part.rail['h'] if part.rail_mount == 'R'
                             else part.rail['hT'])
                    self.assertTrue(all(r[0] is True for r in self.measure(code, depth)))
                    self.assertTrue(any(r[0] is False for r in self.measure(code, depth, z_shift=-1)))

    def test_clearance_bore_boundaries_for_every_size(self):
        for size in HG.SIZES:
            rail = HG.RAILS[size]
            code = 'HGR'+size+'R'+format(4*rail['P']+2*rail['Es'], 'g')
            with self.subTest(code=code):
                correct = self.measure(code, rail['h'])
                self.assertTrue(all(r[0] is True for r in correct))
                for changed in ({'bore_shift': 1}, {'bore_missing': True}):
                    rows = self.measure(code, rail['h'], **changed)
                    self.assertTrue(any(r[0] is False and 'd bore' in r[1] for r in rows))
                    self.assertTrue(all(r[0] is True for r in rows if 'd bore' not in r[1]))


class ReaderLookupTests(unittest.TestCase):
    def test_normalization_keeps_string_after_rhai_mutator(self):
        reader = (ROOT/'parametric/hg-guideway/generator.rhai').read_text()
        # replace() returns unit in Rhai. Assigning its result loses the key
        # even though Python's similarly named method returns a string.
        self.assertNotRegex(reader, r'let\s+code\s*=[^;]*\.replace\(')
        self.assertRegex(reader, r'let code = \(fields.series \+ fields.ordering_code\).to_upper\(\);\s*code.replace\(" ", ""\);')
        self.assertIn('block_or_set(code)', reader)
        self.assertNotIn('table("codes"', reader)

    def test_topologies_have_recipe_and_manifest_rows(self):
        import tomllib
        design = ROOT/'parametric/hg-guideway'
        recipe = json.loads((design/'hg-guideway.recipe.json').read_text())
        configs = {c['params']['name'] for c in recipe['commands'] if c['command']=='config.row'}
        manifest = tomllib.loads((design/'generator.toml').read_text())
        for topology in ('blockS','blockF','setRS','setRF','setTS','setTF'):
            self.assertIn(topology, configs)
            self.assertIn(topology, manifest['rows'])


class BlockPatternDatumTests(unittest.TestCase):
    def measure(self, code, dx=0, dy=0, diagonal=False, rail_shift=0,
                missing_rail=False):
        from runtime.check import Rows
        checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        part = HG.parse(code)
        b = part.block
        radius = b['hole_d']/2 if b['hole'] == 'through' else float(b['M'][1:])/2
        faces = [dict(cylinder=dict(radius=radius, axis=[0, 0, 1],
                     origin=[sx*b['C']/2+dx, sy*b['B']/2+dy, b['H']]))
                 for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1))]
        if diagonal:
            faces[1] = faces[0]
            faces[2] = faces[3]
        box = dict(min=[-b['L1']/2, -b['W']/2, b['H1']],
                   max=[b['L1']/2, b['W']/2, b['H']])
        rail_box = None if missing_rail else dict(
            min=[0, -part.rail['WR']/2+rail_shift, 0],
            max=[part.rail_length, part.rail['WR']/2+rail_shift, part.rail['HR']])
        rows = Rows()
        checker.mounting(rows, faces, part, b, box, rail_box)
        return rows.rows

    def test_every_block_table_pattern_and_translations(self):
        from runtime.check import GAP
        for size in HG.SIZES:
            for kind, mounts in (('H', 'A'), ('W', 'ABC')):
                for load in ('C', 'H') if size != '15' else ('C',):
                    for mount in mounts:
                        code = 'HG'+kind+size+load+mount
                        with self.subTest(code=code):
                            rows = self.measure(code)
                            self.assertTrue(all(r[0] is True or r[0] == GAP for r in rows))
                            # Channel N is measured separately from boundary edges.
                            self.assertEqual([r[1] for r in rows if r[0] == GAP], [])
                            for change, label in ((dict(dx=1), 'C end margin'),
                                                  (dict(dy=1), 'B1'),
                                                  (dict(diagonal=True), 'grid')):
                                bad = self.measure(code, **change)
                                self.assertTrue(any(r[0] is False and label in r[1] for r in bad))

    def test_assembly_N_uses_both_measured_rail_edges(self):
        for size in HG.SIZES:
            r = HG.RAILS[size]
            code = 'HGH'+size+'CA1R'+format(8*r['P']+2*r['Es'], 'g')
            with self.subTest(code=code):
                self.assertTrue(all(row[0] is True for row in self.measure(code)))
                for changes in (dict(rail_shift=1), dict(missing_rail=True)):
                    rows = self.measure(code, **changes)
                    failures = [row for row in rows if row[0] is False]
                    self.assertEqual(len(failures), 2)
                    self.assertTrue(all('assembly N' in row[1] for row in failures))
