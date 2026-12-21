"""Every active printed table dimension retains an independent spec row.

This checks coverage and citation, not geometry. Missing measurements must
fail; omitted taps must remain GAPs. The checker's input is data/, never the
recipe or the design's packaged tables.
"""
import importlib
import unittest

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
check = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


class PrintedCoverage(unittest.TestCase):
    def test_every_supported_type_size_and_option(self):
        families = (support.AVAILABILITY, support.SQUARE_AVAILABILITY,
                    support.THICK_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY)
        for availability in families:
            for typ, sizes in availability.items():
                for size in sizes:
                    for suffix in ('', '-MB'):
                        if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                            continue
                        part = support.parse(typ+size+suffix)
                        with self.subTest(code=part.code):
                            self.verify(part)

    def verify(self, part):
        rows = check.evaluate(part, {}, []).rows
        rows += check.sleeve_end_rows(part, None).rows
        rows += check.sleeve_projection_rows(part, None).rows
        by_name = {row[1]: row for row in rows}
        self.assertEqual(len(by_name), len(rows), 'spec labels must be unique')
        long = part.type_spec['long_sleeve'] == 'true'
        # Printed D and H7 deviation are one bounded specification, not two
        # nominal dimensions. The nominal stays in the expected column and
        # the upper deviation is explicit in its tolerance column.
        bore = by_name['H7 bore nominal']
        self.assertEqual(float(bore[2]), float(part.size.rstrip('M')))
        self.assertEqual(bore[4], '+'+part.spec['bore_tol']+'/0')
        requirements = {
            'sleeve wall N': 'wall', 'sleeve diameter D1': 'sleeve_d',
            'flange diameter Y': 'flange_d', 'flange diameter Z': 'flange_d',
            'flange thickness T': 'flange_t',
            'length': 'long_length' if long else 'length',
            'sleeve end from mounting face '+('L1' if long else 'L'):
                'long_length' if long else 'length',
            'mounting pitch Y P': 'pitch', 'mounting pitch Z P': 'pitch',
            'set-screw axial station '+('l1' if long else 'l'):
                'long_screw_at' if long else 'screw_at',
            'set-screw thread M': 'thread_d',
        }
        if part.square:
            requirements['square flange width K'] = 'square_width'
        for name, field in requirements.items():
            row = by_name[name]
            self.assertEqual(float(row[2]), float(part.spec[field]), name)
            self.assertEqual(row[5], part.spec['source']+' p.'+part.spec['page'])
            self.assertIs(row[0], False, 'absent measurements must fail: '+name)
        for index in range(1, 5):
            row = by_name['mounting hole '+str(index)]
            if part.thick and not part.spec['hole_d']:
                self.assertEqual(row[0], 'GAP')
                self.assertEqual(row[2], '-')
                continue
            self.assertEqual(float(row[2]), part.mounting_d)
            self.assertIs(row[0], False)
        if part.part_type.endswith('T'):
            self.assertEqual(by_name['mounting thread M1 detail'][0], 'GAP')
        for field in ('material', 'surface'):
            row = by_name['support '+field]
            self.assertEqual(row[0], 'GAP')
            self.assertEqual(row[2], part.type_spec[field])
            self.assertEqual(row[5], part.type_spec['source']+' p.'+part.type_spec['page'])
        if part.screws:
            for field, expected in part.screws.items():
                row = by_name['MB supplied screw '+field]
                self.assertEqual(row[0], 'GAP')
                self.assertEqual(row[2], str(expected))
                self.assertEqual(row[5], 'S297 p.297' if part.thick else 'S295 p.295')
