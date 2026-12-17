"""tools/proof hands the build record to a generator's dimensions() only when it asks for it."""
import types, unittest
from runtime.proof import dimension_rows


class DimensionRows(unittest.TestCase):
    def test_hook_without_build_gets_three_arguments(self):
        hook = types.SimpleNamespace(dimensions=lambda code, props, drw: [(code, props, drw)])
        self.assertEqual(dimension_rows(hook, "C", {"p": 1}, {"d": 2}, {"b": 3}), [("C", {"p": 1}, {"d": 2})])

    def test_hook_with_build_gets_the_build_record(self):
        def dimensions(code, props, drw, build=None):
            return [build["properties"]["bodies"][0]["bbox"]]
        hook = types.SimpleNamespace(dimensions=dimensions)
        build = {"properties": {"bodies": [{"bbox": {"min": [-20, -20, 0], "max": [20, 20, 12]}}]}}
        self.assertEqual(dimension_rows(hook, "C", {}, {}, build), [{"min": [-20, -20, 0], "max": [20, 20, 12]}])


if __name__ == "__main__":
    unittest.main()
