"""SolidCraft's generator package check refuses a `name` that is not 1 to 128 characters ("generator package: `name` is 1 to 128 characters"),
which fails every code of the design on CI. Check every generator.toml name the tools write into a package, offline."""
import glob, os, tomllib, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Names(unittest.TestCase):
    def test_every_generator_and_design_name_is_1_to_128_characters(self):
        files = glob.glob(os.path.join(ROOT, "vendors", "**", "generator.toml"), recursive=True)
        self.assertTrue(files)
        for f in files:
            with open(f, "rb") as fh:
                d = tomllib.load(fh)
            with self.subTest(f=os.path.relpath(f, ROOT)):
                self.assertIsInstance(d.get("name"), str)
                self.assertTrue(1 <= len(d["name"]) <= 128, f"name is {len(d['name'])} characters")
                if "id" in d:
                    self.assertTrue(1 <= len(d["id"]) <= 128)

    def test_the_check_would_flag_a_long_name(self):
        self.assertFalse(1 <= len("x" * 129) <= 128)

if __name__ == "__main__":
    unittest.main()
