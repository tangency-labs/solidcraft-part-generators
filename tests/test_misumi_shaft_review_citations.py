"""Citations corrected by the catalog re-read of the shafts and shaft holders (2019 US edition)."""
import csv
from pathlib import Path
import tomllib
import unittest

VENDOR = Path(__file__).resolve().parents[1] / 'vendors/misumi'
SHAFT = VENDOR / 'sfj/shaft'
HOLDER = VENDOR / 'shf/shaft-holder'
# M x P as printed: p.2409 for M2 to M12, p.2431 for M16 to M30.
PITCH = {'2': .4, '2.6': .45, '3': .5, '4': .7, '5': .8, '6': 1, '8': 1.25, '10': 1.5, '12': 1.75,
         '16': 2, '20': 2.5, '24': 3, '30': 3.5}


def rows(path):
    with path.open(newline='') as f:
        return {r['key']: r for r in csv.DictReader(f)}


def dimensions(folder):
    return {r['item']: r for r in tomllib.loads((folder/'sources.toml').read_text())['dimension']}


class ReviewCitationTests(unittest.TestCase):
    def test_flat_length_left_blank_on_p203_cites_p206(self):
        # The l1 cell for D18 to D25 is empty on p.203; p.206 prints 10 for D12 to D25.
        flats, dims = rows(SHAFT/'data/flats.csv'), dimensions(SHAFT)
        for size, row in flats.items():
            blank = size in ('18', '20', '25')
            with self.subTest(size=size):
                self.assertEqual((row['source'], row['page']), ('S1206', '206') if blank else ('S203', '203'))
                self.assertEqual(dims[f'D{size} SC axial length l1']['source'], ['S1206' if blank else 'S203'])

    def test_thread_pitches_cite_the_catalog_pages_that_print_them(self):
        threads, dims = rows(SHAFT/'data/threads.csv'), dimensions(SHAFT)
        self.assertEqual(set(threads), set(PITCH))
        for size, row in threads.items():
            page = '2409' if float(size) <= 12 else '2431'
            with self.subTest(size=size):
                self.assertEqual((row['source'], row['page']), ('S' + page, page))
                self.assertEqual(float(row['pitch']), PITCH[size])
                self.assertLess(abs(float(size) - PITCH[size] - float(row['pilot'])), .0501)
                for kind in ('pitch', 'tap drill'):
                    dim = dims[f'M{size} {kind}']
                    self.assertEqual(dim['source'], ['S' + page])
                    self.assertTrue(dim['page'].startswith(page))
                exact = abs(float(size) - PITCH[size] - float(row['pilot'])) < 1e-9
                self.assertEqual('not printed' in dims[f'M{size} tap drill']['page'], not exact)

    def test_clamp_lever_types_are_on_p312(self):
        types = rows(HOLDER/'data/not_modeled_types.csv')
        for key in ('SHSTBCL', 'SHSTMCL', 'SHSTSCL'):
            self.assertEqual((types[key]['source'], types[key]['page']), ('S312', '312'))


if __name__ == '__main__':
    unittest.main()
