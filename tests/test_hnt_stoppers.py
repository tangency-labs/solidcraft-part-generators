"""HNST, SHNTE and HNTASN8 (misumi.hnt.nut 0.3.0): availability, one reader per code, shared slot values, fillet fit, recipe traps
and the checker, without SolidCraft or PDF dependencies."""
import importlib
import json
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

PKG = 'vendors.misumi.hnt.nut.src.'
nut = importlib.import_module(PKG+'nut')
hnst = importlib.import_module(PKG+'hnst')
shnte = importlib.import_module(PKG+'shnte')
hntasn = importlib.import_module(PKG+'hntasn')
hnta = importlib.import_module(PKG+'hnta')
sc = importlib.import_module(PKG+'stopper_check')
tb = importlib.import_module(PKG+'tables')
ROOT = Path(__file__).resolve().parent.parent
GEN = nut.DATA.parent
DESIGNS = ('hnt-nut', 'hnta-nut', 'hnst-stopper', 'shnte-nut', 'hntasn8-nut', 'hntu-nut', 'hntp-nut', 'shntu8-nut', 'hnt6-post-nut', 'hnt6-lock-nut')
REFUSAL = re.escape(nut.REFUSAL)

UNIT_NAMES = {'m', 'mm', 'cm', 'in', 'deg', 'rad', 'ft', 'um', 'text'}
RESERVED = {'thread', 'fn', 'let', 'const', 'import', 'export', 'private', 'static', 'shared', 'go', 'spawn', 'sync', 'async', 'await',
            'yield', 'package', 'super', 'module', 'default', 'void', 'null', 'case', 'public', 'protected', 'new', 'use', 'with', 'is',
            'var', 'match', 'goto', 'exit', 'print', 'debug', 'eval'}


def readers():
    from runtime.fieldtemplate import load
    return {d: load(GEN/'parametric'/d) for d in DESIGNS}


def accepted(code):
    return [d for d, r in readers().items() if r.match(code)]


def recipe(design):
    return json.loads((GEN/'parametric'/design/(design+'.recipe.json')).read_text())['commands']


def fillet_fits(pts, radii):
    """Tangent lengths r / tan(angle / 2) of the two rounds on every edge must sum to less than the edge."""
    tangents = []
    for i, p in enumerate(pts):
        a = tuple(x-y for x, y in zip(pts[i-1], p))
        b = tuple(x-y for x, y in zip(pts[(i+1) % len(pts)], p))
        angle = math.acos(sum(x*y for x, y in zip(a, b))/math.hypot(*a)/math.hypot(*b))
        tangents.append(radii[i]/math.tan(angle/2))
    return [(i, tangents[i]+tangents[(i+1) % len(pts)], math.dist(p, pts[(i+1) % len(pts)]))
            for i, p in enumerate(pts) if tangents[i]+tangents[(i+1) % len(pts)] >= math.dist(p, pts[(i+1) % len(pts)])]


class Availability(unittest.TestCase):
    def test_every_printed_code_has_exactly_one_reader(self):
        sold = ['HNST6', 'HNST8']
        sold += [f'SHNTE6-{m}' for m in (3, 4, 5, 6)] + [f'SHNTE8-{m}' for m in (3, 4, 5, 6, 8)]
        sold += [f'{p}HNTASN8-{m}' for p in ('', 'PACK-') for m in (4, 5, 6, 8)]
        for code in sold:
            with self.subTest(code=code):
                self.assertEqual(len(accepted(code)), 1, accepted(code))
                self.assertEqual(nut.parse(code).code, code)
        self.assertEqual(accepted('HNST6'), ['hnst-stopper'])
        self.assertEqual(accepted('SHNTE8-3'), ['shnte-nut'])
        self.assertEqual(accepted('PACK-HNTASN8-8'), ['hntasn8-nut'])

    def test_codes_txt_codes_each_have_one_design_or_none(self):
        for line in (GEN/'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code or code.startswith('!'):
                continue
            with self.subTest(code=code):
                self.assertEqual(len(accepted(code)), 1, accepted(code))

    def test_existing_hntt_and_hnta_codes_keep_their_reader(self):
        self.assertEqual(accepted('HNTT6-6'), ['hnt-nut'])
        self.assertEqual(accepted('HNTT8'), ['hnt-nut'])
        self.assertEqual(accepted('HNTA8-8'), ['hnta-nut'])
        self.assertEqual(accepted('HNTASN6-6'), ['hnta-nut'])
        self.assertEqual(accepted('PACK-HNTASN6-3'), ['hnta-nut'])
        self.assertEqual(accepted('HNTASN8'), ['hntasn8-nut'])   # the template takes it, the reader refuses the missing thread
        self.assertEqual(nut.parse('HNTASN6-6').part_type, 'HNTASN6')

    def test_unlisted_codes_are_refused_as_not_sold(self):
        refused = ['HNST6-6', 'HNST8-8', 'HNST5-5', 'SHNTE6', 'SHNTE8', 'SHNTE6-2', 'SHNTE6-7', 'SHNTE6-8', 'SHNTE8-2', 'SHNTE8-9',
                   'HNTASN8', 'PACK-HNTASN8', 'HNTASN8-3', 'HNTASN8-7', 'PACK-HNTASN8-3', 'PACK-HNTASN8-9', 'HNTASN7-6']
        for code in refused:
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, REFUSAL):
                    nut.parse(code)

    def test_thread_lists_are_the_printed_ones(self):
        self.assertEqual(shnte.SIZES['6']['threads'], '3|4|5|6')
        self.assertEqual(shnte.SIZES['8']['threads'], '3|4|5|6|8')     # SHNTE8 lists M3; HNTE8 does not
        self.assertEqual(hntasn.SIZES['8']['threads'], '4|5|6|8')
        self.assertEqual(hntasn.TYPES['PACK-HNTASN8']['package_qty'], '100')
        self.assertEqual(hntasn.SIZES['8']['thickness'], '6')           # printed T = 6.0, not HNTA8's 6.5
        self.assertEqual(hnta.SIZES['8']['thickness'], '6.5')

    def test_shnst_is_not_modelled(self):
        # HNST5 is printed on 2019 US p.2711, so it is not "not sold". The stopper design's template takes these codes only so that its
        # reader can give the reason.
        for code in ('HNST5', 'SHNST5', 'SHNST6', 'SHNST8'):
            with self.assertRaisesRegex(ValueError, 'not modeled'):
                nut.parse(code)
            self.assertEqual(accepted(code), ['hnst-stopper'])

    def test_the_bulk_hntasn8_geometry_equals_the_plain_part(self):
        self.assertEqual(nut.parse('PACK-HNTASN8-8').spec, nut.parse('HNTASN8-8').spec)


class SharedSlotValues(unittest.TestCase):
    """Ruling E: slot values live in the HFS series table only; the nut data may agree with them but never repeats them."""
    def test_series_values_are_read_not_copied(self):
        for mod in (hnst, shnte, hntasn):
            for size, spec in mod.SIZES.items():
                shared = mod.series_values(size)
                self.assertEqual(set(shared), {'mouth', 'lip', 'cavity', 'depth', 'core'})
                self.assertFalse(set(spec) & set(shared))
        self.assertEqual(hnst.series_values('6')['cavity'], 16.5)
        self.assertEqual(hnst.series_values('8')['cavity'], 20.0)

    def test_stopper_outline_agrees_with_the_slot_cavity(self):
        for mod in (hnst, shnte):
            for size, spec in mod.SIZES.items():
                shared = mod.series_values(size)
                self.assertEqual(float(spec['frame_length']), shared['cavity'])
                self.assertLessEqual(float(spec['frame_width']), shared['cavity'])
                self.assertLess(float(spec['thickness']), shared['depth'])

    def test_nut_clears_the_slot(self):
        for mod in (shnte, hntasn):
            for size, spec in mod.SIZES.items():
                shared = mod.series_values(size)
                self.assertLess(float(spec['neck']), shared['mouth'])
                self.assertLess(float(spec['width']), shared['cavity'])
                self.assertLessEqual(float(spec['thickness']), shared['depth'])

    def test_design_tables_hold_the_shared_values_of_the_series_file(self):
        for design, mod in (('hnst-stopper', hnst), ('shnte-nut', shnte), ('hntasn8-nut', hntasn)):
            rows = tb.tables(design)['series.csv']
            for size, *vals in rows[1:]:
                shared = mod.series_values(size)
                self.assertEqual(vals, [shared[k] for k in rows[0][1:]])

    def test_hntasn8_reads_the_hnta8_drawn_values_once(self):
        got = {r[2]: r for r in tb.tables('hntasn8-nut')['outline.csv'][1:]}
        want = {r['name']: r for r in hnta.read(hnta.DATA/'hnta-outline.csv') if r['size'] == '8'}
        self.assertEqual({k: v[3] for k, v in got.items()}, {k: v['value'] for k, v in want.items()})
        self.assertEqual(sorted(p.name for p in (nut.DATA).glob('*outline*.csv')),
                         ['hnst-outline.csv', 'hnt6-outline.csv', 'hnta-outline.csv', 'hntp-outline.csv', 'hntu-outline.csv', 'outline.csv', 'shnte-outline.csv'])


class Geometry(unittest.TestCase):
    def test_hnst_rounds_fit_every_size(self):
        for size, s in hnst.SIZES.items():
            fl, fw, r = float(s['frame_length']), float(s['frame_width']), hnst.OUTLINE[(size, 'corner_round')]
            pts = [(-fl/2, -fw/2), (fl/2, -fw/2), (fl/2, fw/2), (-fl/2, fw/2)]
            self.assertEqual(fillet_fits(pts, [r]*4), [], size)
            # The sharp inner corner of the opening stays inside the rounded outer wall.
            ox, oy = float(s['open_length'])/2, float(s['open_width'])/2
            cx, cy = fl/2-r, fw/2-r
            self.assertLess(math.hypot(max(ox-cx, 0), max(oy-cy, 0)), r, size)
            self.assertLess(float(s['open_length']), fl)
            self.assertLess(float(s['open_width']), fw)

    def test_shnte_rounds_fit_every_size(self):
        for size, s in shnte.SIZES.items():
            v = {k: float(s[k]) for k in ('width', 'neck', 'shoulder', 'thickness')}
            v.update({n: shnte.OUTLINE[(size, n)] for n in ('bottom_half', 'crest_z', 'back_round', 'tip_round')})
            w, nk, h, tb_, b, c = v['width'], v['neck'], v['shoulder'], v['thickness'], v['bottom_half'], v['crest_z']
            pts = [(-b, 0), (-w/2, c), (-w/2, h), (-nk/2, h), (-nk/2, tb_), (nk/2, tb_), (nk/2, h), (w/2, h), (w/2, c), (b, 0)]
            r = v['back_round'], v['tip_round']
            radii = [r[0], 0, 0, 0, r[1], r[1], 0, 0, 0, r[0]]
            self.assertEqual(fillet_fits(pts, radii), [], size)
            self.assertLess(b, w/2)
            self.assertLess(0, c)
            self.assertLess(c, h)
            self.assertLess(h, tb_)
            self.assertLess(nk, w)

    def test_shnte_stopper_walls_and_overlap(self):
        lap = float([c for c in recipe('shnte-nut') if c['command'] == 'parameters.add' and c['params']['name'] == 'lap'][0]['params']['expression'])
        for size, s in shnte.SIZES.items():
            length, width, fl, fw = (float(s[k]) for k in ('length', 'width', 'frame_length', 'frame_width'))
            self.assertGreater(fl, length)
            self.assertGreater(fw, width)
            self.assertLess(lap, length/2-max(int(m) for m in s['threads'].split('|'))/2)   # the overlap stays clear of the thread hole
            self.assertLess(lap, width/2)
            self.assertLess(float(max(s['threads'].split('|'), key=int)), float(s['neck']))

    def test_hntasn8_rounds_fit(self):
        s = hntasn.SIZES['8']
        v = {k: float(s[k]) for k in ('width', 'neck', 'shoulder', 'thickness')}
        v.update({r['name']: float(r['value']) for r in hnta.read(hnta.DATA/'hnta-outline.csv') if r['size'] == '8'})
        w, nk, h, tb_, b, e = (v[k] for k in ('width', 'neck', 'shoulder', 'thickness', 'bottom_half', 'bevel_inset'))
        pts = [(-b, 0), (-w/2, h-e), (-w/2, h), (-nk/2, h), (-nk/2, tb_), (nk/2, tb_), (nk/2, h), (w/2, h), (w/2, h-e), (b, 0)]
        radii = [v['back_round'], v['crest_round'], v['tip_round'], 0, v['tip_round'], v['tip_round'], 0, v['tip_round'], v['crest_round'], v['back_round']]
        self.assertEqual(fillet_fits(pts, radii), [])
        self.assertLess(tb_-h, h)       # the neck rises above the shoulder

    def test_back_solves_stay_inside_their_uncertainty(self):
        for r in hnta.read(hnta.DATA/'hnta-outline.csv'):
            if r['status'] == 'derived':
                # HNTA8's tip round, and the two 5-series rounds derived (inside their uncertainty) to fit the rounds on the flank step.
                measured = {('8', 'tip_round'): None, ('5', 'tip_round'): 0.154525, ('5', 'crest_round'): 0.770012}
                self.assertIn((r['size'], r['name']), measured)
                if measured[(r['size'], r['name'])] is not None:
                    self.assertLessEqual(abs(float(r['value'])-measured[(r['size'], r['name'])]), float(r['uncertainty']))
        for name in ('hnst-outline.csv', 'shnte-outline.csv'):
            self.assertTrue(all(r['status'] == 'measured' for r in hnta.read(nut.DATA/name)), name)   # nothing back-solved here


class Recipes(unittest.TestCase):
    def test_parameters_are_not_unit_or_reserved_names_and_rows_match(self):
        for design in DESIGNS[2:]:
            cmds = recipe(design)
            names = [c['params']['name'] for c in cmds if c['command'] == 'parameters.add']
            self.assertEqual(len(names), len(set(names)))
            self.assertFalse(set(names) & (UNIT_NAMES - {'text'}), design)
            self.assertFalse(set(names) & RESERVED, design)
            configure = next(c for c in cmds if c['command'] == 'config.configure')['params']['params']
            self.assertEqual(set(configure), set(names) - {'part_type', 'lap', 'shape_revision'}, design)      # shape_revision: tests/test_hnt_shape_revision.py
            rows = [c for c in cmds if c['command'] == 'config.row']
            self.assertTrue(rows)
            for row in rows:
                self.assertEqual(set(row['params']['values']), {'param:'+n for n in configure}, design)
            tomlrows = importlib.import_module('tomllib').loads((GEN/'parametric'/design/'generator.toml').read_text())['rows']
            self.assertEqual({r['params']['name'] for r in rows}, set(tomlrows))

    def test_expressions_use_declared_parameters_only(self):
        keys = ('points', 'distance', 'length', 'width', 'height', 'corner', 'base', 'radius', 'diameter')

        def strings(x):
            if isinstance(x, str):
                yield x
            elif isinstance(x, list):
                for y in x:
                    yield from strings(y)
        for design in DESIGNS[2:]:
            cmds = recipe(design)
            names = {c['params']['name'] for c in cmds if c['command'] == 'parameters.add'}
            for c in cmds:
                if c['command'] in ('parameters.add', 'config.row', 'config.configure'):
                    continue
                for key in keys:
                    for text in strings(c['params'].get(key, [])):
                        if re.fullmatch(r'l\d+\.(start|end)', text):
                            continue
                        for ident in re.findall(r'[A-Za-z_]\w*', text):
                            self.assertIn(ident, names, (design, c['command'], key, text))

    def test_no_empty_parameter_values_and_loops_start_on_a_line(self):
        for design in DESIGNS[2:]:
            for c in recipe(design):
                for k, v in c['params'].items():
                    if (k, c['params'].get('name')) == ('unit', 'shape_revision'):      # a plain number
                        continue
                    self.assertNotEqual(v, '', (design, c['command'], k))
                if c['command'] == 'config.row':
                    self.assertTrue(all(v != '' for v in c['params']['values'].values()))

    def test_readers_use_no_reserved_word_as_a_key(self):
        for design in DESIGNS[2:]:
            text = (GEN/'parametric'/design/'generator.rhai').read_text()
            for key in re.findall(r'(\w+)\s*:\s', ' '.join(re.findall(r'#\{(.*?)\}', text, re.S))):
                self.assertNotIn(key, RESERVED, design)
            self.assertNotRegex(text, r'\blet\s+(?:%s)\b' % '|'.join(sorted(RESERVED - {'let'})), design)
            self.assertNotRegex(text, r'#\{[^}]*\bif\b', design)      # no inline if inside a map literal

    def test_numeric_cells_are_converted_to_text_in_the_readers(self):
        for design in DESIGNS[2:]:
            text = (GEN/'parametric'/design/'generator.rhai').read_text()
            self.assertIn('size.to_string()', text, design)
            self.assertIn('.to_string()', text)


class Checker(unittest.TestCase):
    def test_every_check_measures_through_the_entry_module(self):
        entry = importlib.import_module(PKG+'check')

        class Seen(Exception):
            pass

        def fake(design, commands, out, name):
            raise Seen(name)
        for code, name in (('HNST6', 'hnst-stopper'), ('SHNTE8-8', 'shnte-nut'), ('HNTASN8-6', 'hntasn8-nut'), ('PACK-HNTASN8-8', 'hntasn8-nut')):
            with mock.patch.object(entry, 'run_measure', fake):
                with self.assertRaises(Seen) as got:
                    entry.check(nut.parse(code), 'design.sc', 'out')
            self.assertEqual(str(got.exception), name)

    def test_missing_geometry_fails_every_measured_row(self):
        for part, rows in ((nut.parse('HNST8'), sc.evaluate_hnst(nut.parse('HNST8'), {}, [None, None])),
                           (nut.parse('SHNTE6-5'), sc.evaluate_shnte(nut.parse('SHNTE6-5'), {}, [], [None]*3))):
            self.assertTrue(any(not r[0] for r in rows.rows), part.code)

    def test_every_printed_dimension_has_a_spec_row(self):
        rows = sc.evaluate_hnst(nut.parse('HNST6'), {}, [None, None]).rows
        names = {r[1] for r in rows}
        for key in ('frame length', 'frame width', 'thickness', 'opening length', 'opening width'):
            self.assertIn(key, names)
        rows = sc.evaluate_shnte(nut.parse('SHNTE8-8'), {}, [], [None]*3).rows
        names = {r[1] for r in rows}
        for key in ('stopper length', 'stopper width', 'thickness', 'length', 'neck', 'shoulder', 'nominal thread hole M8', 'hole center 0', 'hole center 1'):
            self.assertIn(key, names)

    def test_hntasn8_uses_its_own_thickness_in_the_hnta_rows(self):
        hc = importlib.import_module(PKG+'hnta_check')
        rows = hc.evaluate(nut.parse('HNTASN8-8'), {}, [], [None, None]).rows
        self.assertEqual(next(r[2] for r in rows if r[1] == 'thickness'), '6')
        rows = hc.evaluate(nut.parse('HNTA8-8'), {}, [], [None, None]).rows
        self.assertEqual(next(r[2] for r in rows if r[1] == 'thickness'), '6.5')

    def test_a_complete_measurement_passes(self):
        part = nut.parse('HNST6')
        s = {k: float(part.spec[k]) for k in ('frame_length', 'frame_width', 'open_length', 'open_width', 'thickness')}
        m = {'bodies': [{'closed': True, 'bbox': {'min': [-s['frame_length']/2, -s['frame_width']/2, 0], 'max': [s['frame_length']/2, s['frame_width']/2, s['thickness']]}}]}
        rows = sc.evaluate_hnst(part, m, [s['open_length'], s['open_width']]).rows
        self.assertTrue(all(r[0] for r in rows if 'corner' not in r[1]))


class ProofHooks(unittest.TestCase):
    def test_proof_import_needs_no_pypdf(self):
        with mock.patch.dict(sys.modules, {'pypdf': None}):
            proof = importlib.import_module(PKG+'proof')
            sp = importlib.import_module(PKG+'stopper_proof')
            for code in ('HNST6', 'HNST8', 'SHNTE6-6', 'SHNTE8-8', 'HNTASN8-8', 'HNTT6-6', 'HNTA8-8'):
                self.assertIn('url', proof.drawing(code))
            self.assertEqual(proof.drawing('HNST6')['plane'], 'z')
            self.assertEqual(proof.drawing('HNTASN8-8')['at'], 0)
            self.assertEqual(proof.drawing('HNST8')['at'], float(hnst.SIZES['8']['thickness']))
            self.assertEqual(proof.drawing('SHNTE8-8')['at'], shnte.OUTLINE[('8', 'crest_z')])
            self.assertEqual(proof.drawing('SHNTE6-3')['origin_mm'], (7.0, 0.0))
            self.assertEqual(sp.DRAWINGS[('hnst', '6')]['page'], 0)

    def test_the_section_plane_is_a_face_the_recipe_makes(self):
        # HNST: the top of the extruded frame; SHNTE: the underside of the stopper boxes (corner z = crest_z).
        cmds = recipe('shnte-nut')
        self.assertTrue(all(c['params']['corner'][2] == 'crest_z' for c in cmds if c['command'] == 'solid.box' and c['params']['name'].startswith('Stopper')))
        self.assertEqual(next(c for c in recipe('hnst-stopper') if c['command'] == 'solid.extrude')['params']['distance'], 'thickness')


if __name__ == '__main__':
    unittest.main()
