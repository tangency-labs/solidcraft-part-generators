"""Unavailable ordering cells must never become printed dimension claims."""
import importlib
from pathlib import Path
import tomllib
import unittest

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')


class SourceDimensions(unittest.TestCase):
    def test_no_unavailable_long_sleeve_dimension_is_claimed(self):
        source = Path(support.__file__).parents[1] / 'sources.toml'
        rows = tomllib.loads(source.read_text())['dimension']
        for row in rows:
            if row['item'].endswith((' long_length', ' long_screw_at')):
                with self.subTest(item=row['item']):
                    self.assertGreater(row['value'], 0)
                    self.assertEqual(row['status'], 'labelled')

    def test_unavailable_lengths_are_rejected_in_all_current_families(self):
        families = ((support.TYPES, support.SIZES),
                    (support.THICK_TYPES, support.THICK_SIZES),
                    (support.SQUARE_TYPES, support.SQUARE_SIZES),
                    (support.THICK_SQUARE_TYPES, support.THICK_SQUARE_SIZES))
        for types, sizes in families:
            for typ, spec in types.items():
                if spec['long_sleeve'] != 'true':
                    continue
                for size, row in sizes.items():
                    if float(row['long_length']) != 0:
                        continue
                    for suffix in ('', '-MB'):
                        with self.subTest(code=typ+size+suffix):
                            with self.assertRaises(ValueError):
                                support.parse(typ+size+suffix)
