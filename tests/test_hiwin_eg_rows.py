"""HIWIN EG: every configuration row of the recipe, with what it inherits, against the tables in data/.

A part inserted by code gets all of its sizes from the code reader; a row is what a member gets who picks it in the model, and what a saved part
reads for a value its code reader did not send."""
import csv
import json
import math
import re
import unittest
from pathlib import Path

GEN = Path(__file__).resolve().parents[1]/'vendors/hiwin/eg/guideway'


def table(name):
    with (GEN/'data'/f'{name}.csv').open(newline='') as stream:
        reader = csv.DictReader(stream)
        return {row[reader.fieldnames[0]]: row for row in reader}


def resolved():
    """(the parameter defaults, {row name: its values with those of the rows it comes from})."""
    commands = json.loads((GEN/'parametric/eg-guideway/eg-guideway.recipe.json').read_text(encoding='utf-8'))['commands']
    defaults = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    rows = {}
    for c in commands:
        if c['command'] == 'config.row':
            p = c['params']
            rows[p['name']] = {**rows.get(p.get('from'), {}), **p['values']}
    return defaults, rows


class ConfigurationRows(unittest.TestCase):
    def expected(self, name, row):
        """{parameter: value} that the tables give for a row, for the parameters the row draws with."""
        series, size, load, mount = re.match(r'EG([HWR])(\d\d)(?:([SC])([AB]))?', name).groups()
        rail = table('rails')[size]
        out = {'rail_w': rail['WR'], 'rail_h': rail['HR'],            # the block's rail channel is scaled by these too
               'grease_width': table('params')['grease_width']['value']}
        code = name.removesuffix('_H')
        sample = table('configurations').get(code)
        if sample is None:                      # EGW20SA1R500 has no table row: the length from the code, one block in the middle
            length = re.search(r'R(\d+)', code)[1]
            sample = {'rail_length': length, 'centre1': float(length)/2, 'centre2': float(length)/2}
        if not row.get('suppress:RailEnvelope'):
            length, pitch = float(sample['rail_length']), float(rail['P'])
            count = math.ceil(length/pitch)
            out.update(rail_d=rail['d'], rail_cb=rail['D'], rail_depth=rail['h'], rail_pitch=rail['P'], rail_length=length,
                       rail_count=count, rail_end=(length-(count-1)*pitch)/2)
        if series == 'R':
            return out
        block = table('egh' if series == 'H' else 'egw')[size]
        kind = 'sa' if load == 'S' else 'ca'
        out.update(block_w=block['W'], block_h=block['H'], block_bottom=block['H1'], hole_b=block['B'], block_length=block['L_'+kind],
                   steel_length=block['L1_'+kind], hole_c=0 if load == 'S' else block['C_ca'], grease_length=block['G'],
                   grease_drop=block['H2'], fastener_offset=block['K2'], fastener_drop=block['H3'],
                   top_fastener_offset=block['K1_'+kind], hole_d=block['hole_d_b'] if mount == 'B' else block['M'].removeprefix('M'))
        # The block positions of a sample set are kept as data/configurations.csv has them. They are an illustration, not a catalog
        # size: a code gets the gap G + 5 mm from the reader, the two-block sample rows were made with a smaller one.
        out.update(centre1=sample['centre1'], centre2=sample['centre2'])
        if series == 'H':
            out['hole_depth'] = block['l']
        else:
            walls = table('egw_walls')[size+mount]
            out.update(flange_thickness=block['T1'], wall_lower_width=walls['lower_width'], wall_upper_width=walls['upper_width'],
                       wall_lower_height=walls['lower_height'], wall_upper_height=walls['upper_height'])
            # Kept on purpose: the rows are part of shape revision 1 (README "Shape revisions"), which parts saved before 0.2.0 keep.
            # Revision 1 taps EGW-SA/CA only to T and cuts no pocket. Picked in the model, such a row draws that released shape; a code
            # sends the through depth H - H1 and revision 2, which cuts the pocket below the flange (T1). EGW-SB/CB is drilled through.
            out['hole_depth'] = block['T'] if mount == 'A' else float(block['H'])-float(block['H1'])
        if series == 'H' and not row.get('suppress:block1CornerSteel'):         # only the EGH profile reads the corner tables
            top, bottom = table('egh_corners')[size], table('egh_bottom_corners')[size]
            out.update(corner_run=top['run'], corner_drop=top['drop'], bottom_corner_run=bottom['run'], bottom_corner_drop=bottom['drop'])
        return out

    def test_every_row_matches_the_tables(self):
        defaults, rows = resolved()
        self.assertTrue(rows)
        for name, row in rows.items():
            for parameter, value in self.expected(name, row).items():
                with self.subTest(row=name, parameter=parameter):
                    self.assertAlmostEqual(float(row.get('param:'+parameter, defaults[parameter])), float(value), places=6)
            with self.subTest(row=name, parameter='revision 1'):
                self.assertFalse([k for k in row if k == 'param:shape_revision' or k.startswith('param:pocket')])

    def test_every_row_parameter_is_compared_somewhere(self):
        _, rows = resolved()
        compared = {p for name, row in rows.items() for p in self.expected(name, row)}
        own = {k.removeprefix('param:') for row in rows.values() for k in row if k.startswith('param:')}
        self.assertEqual(own-compared, set())


if __name__ == '__main__':
    unittest.main()
