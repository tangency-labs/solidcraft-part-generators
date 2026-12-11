"""US availability, honest measurement failure and shared seating geometry."""
import importlib
import unittest

n = importlib.import_module('vendors.misumi.hnt.nut.src.nut')
c = importlib.import_module('vendors.misumi.hnt.nut.src.check')
t = importlib.import_module('vendors.misumi.hnt.nut.src.tables')


class HNT(unittest.TestCase):
    def test_every_printed_code_and_default(self):
        for s, threads in [('6', (3, 4, 5, 6)), ('8', (4, 5, 6, 8))]:
            for prefix in ('', 'PACK-'):
                for m in threads:
                    p = n.parse(prefix+'HNTT'+s+'-'+str(m))
                    self.assertEqual((p.size, p.m), (s, m))
                    self.assertEqual(n.TYPES[p.part_type]['material'], '1010 carbon steel')
            self.assertEqual(n.parse('HNTT'+s).m, int(s))
            self.assertIn(s, c.SPEC)

    def test_template_keeps_thread_separate_from_type(self):
        from runtime.fieldtemplate import load
        template = load(n.DATA.parent/'parametric/hnt-nut')
        for typ in n.TYPES:
            code = typ+'-'+n.TYPES[typ]['size']
            _, fields = template.match(code)
            self.assertEqual(fields['part_type'], typ)
            self.assertEqual(fields['m'], n.TYPES[typ]['size'])

    def test_material_and_finish_variants(self):
        for size in ('6', '8'):
            for typ in ('HNTTSS', 'HNTTZ'):
                p = n.parse(typ+size+'-'+size)
                self.assertEqual(p.m, int(size))
                with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                    n.parse(typ+size+'-4')
            self.assertIn('303', n.TYPES['HNTTSS'+size]['material'])

    def test_unsold_thread_sizes_and_packages(self):
        for s, sold in [('6', {3, 4, 5, 6}), ('8', {4, 5, 6, 8})]:
            for m in range(1, 13):
                if m in sold:
                    continue
                with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                    n.parse('HNTT'+s+'-'+str(m))
        for code in ['HNTT5-5', 'HNTT6-03', 'PACK-HNTT6', 'PACK-HNTT8']:
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                n.parse(code)

    def test_shared_series_not_duplicated_and_seating_clearances(self):
        for s, mouth in [('6', 8), ('8', 10)]:
            shared = n.series_values(s)
            spec = n.SIZES[s]
            self.assertEqual(shared['mouth'], mouth)
            self.assertLess(float(spec['neck']), shared['mouth'])
            self.assertLess(float(spec['width']), shared['cavity'])
            self.assertLessEqual(float(spec['thickness']), shared['depth'])
            self.assertFalse(set(spec) & {'mouth', 'lip', 'cavity', 'depth', 'core'})
            rows = t.tables('hnt-nut')['series.csv']
            row = next(r for r in rows[1:] if r[0] == s)
            self.assertEqual(row[1:], [shared[k] for k in rows[0][1:]])

    def test_missing_geometry_fails(self):
        rows = c.evaluate(n.parse('HNTT6-6'), {}, [], [None, None]).rows
        self.assertTrue(rows)
        self.assertTrue(all(not row[0] for row in rows))

    def test_printed_requirements_have_spec_rows(self):
        p = n.parse('HNTT8-8')
        rows = c.evaluate(p, {}, [], [None, None]).rows
        self.assertTrue(set(c.SPEC['8']).issubset({r[1] for r in rows}))
        self.assertIn('nominal thread hole M8', {r[1] for r in rows})
