"""tools/build-index on a temporary repository holding small generator folders. No SolidCraft needed."""
import json, re, tempfile, tomllib, unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write


def manifest(gid="t.s.g", pattern=r"^AB-(?P<n>\d+)$", examples=("AB-1",), negatives=("CD-1",), confidence="exact", extra="", declares_extra=""):
    ex = json.dumps(list(examples)); ng = json.dumps(list(negatives))
    return f'''id = "{gid}"
name = "Test generator"
version = "0.1.0"
kind = "generator"
min_host_version = "0.55.0"
preview_code = "AB-1"
{extra}
[entry]
parse = "ext:parse"
check = "check:check"
shots = "shots"

[declares]
labels = ["Test"]
keywords = ["thing"]
vendor = "Test"
{declares_extra}
[[declares.matches]]
id = "m1"
generator = "g"
pattern = '{pattern}'
confidence = "{confidence}"
params = {{ n = "{{n}}" }}
examples = {ex}
negative_examples = {ng}

[guarantee]
not_guaranteed = ["nothing"]

[inputs]
n = {{ min = 1, max = 9 }}
'''


class BuildIndex(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        toolrepo.copy_tools(self.root, ["build-index"], runtime=True, schema=True)
        write(self.root, "README.md", "Before\n<!-- generators:start -->\nold table\n<!-- generators:end -->\nAfter\n")

    def gen(self, name="g", checked=True, codes="AB-1\n", **kw):
        gid = kw.get("gid", f"t.s.{name}")
        kw["gid"] = gid
        d = f"vendors/t/s/{name}"
        write(self.root, f"{d}/generator.toml", manifest(**kw))
        write(self.root, f"{d}/codes.txt", codes)
        write(self.root, f"{d}/sources.toml", "")
        write(self.root, f"{d}/data/a.csv", "a\n1\n")
        write(self.root, f"{d}/parametric/one/generator.toml",
              'format = "solidcraft-generator/2"\n[[template]]\npattern = "AB-{n: int 1..9}"\n')
        if checked:
            write(self.root, f"{d}/checks/0.57.0/AB-1.txt", "PASS  x\n1/1 passed\n")
        return d

    def run_(self, *a):
        return run_tool(self.root, "build-index", *a)

    def refused(self, r):
        return [l[len("REFUSED  "):] for l in r.stdout.splitlines() if l.startswith("REFUSED  ")]

    def test_checked_generator_is_published(self):
        self.gen()
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        cat = json.loads((self.root / "index/catalog.json").read_text())
        (e,) = cat["generators"]
        self.assertEqual((e["id"], e["level"], e["path"]), ("t.s.g", "Checked", "vendors/t/s/g"))
        self.assertEqual(e["prefixes"], ["AB"])
        self.assertEqual(self.run_("--check").returncode, 0)

    def test_readme_table_written_and_stale_check_is_read_only(self):
        self.gen(codes="AB-1\n!ZZ-9\n")
        self.assertEqual(self.run_().returncode, 0)
        p = self.root / "README.md"
        text = p.read_text()
        self.assertTrue(text.startswith("Before\n<!-- generators:start -->"))
        self.assertTrue(text.endswith("<!-- generators:end -->\nAfter\n"))
        self.assertIn("[Test generator](vendors/t/s/g/) | t.s.g | 0.1.0 | Checked | 1 | AB |", text)
        self.assertNotIn("old table", text)
        stale = text.replace("Checked | 1", "Checked | 99")
        p.write_text(stale)
        result = self.run_("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("STALE  README.md generator table", result.stdout)
        self.assertEqual(p.read_text(), stale)
        self.assertEqual(self.run_().returncode, 0)
        self.assertEqual(p.read_text(), text)

    def test_bad_readme_markers_refuse_without_writing(self):
        self.gen()
        for text in ("none", "<!-- generators:start -->", "<!-- generators:end -->",
                     "<!-- generators:end --><!-- generators:start -->",
                     "<!-- generators:start --><!-- generators:start --><!-- generators:end -->"):
            for args in ((), ("--check",)):
                with self.subTest(text=text, args=args):
                    write(self.root, "README.md", text)
                    result = self.run_(*args)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("REFUSED  README.md", result.stdout)
                    self.assertEqual((self.root / "README.md").read_text(), text)
                    self.assertFalse((self.root / "index/catalog.json").exists())

    def test_prefixes_union_designs_and_templates_in_order(self):
        d = self.gen()
        write(self.root, f"{d}/parametric/one/generator.toml",
              'format = "solidcraft-generator/2"\n'
              '[[template]]\npattern = "ab-{kind: c|D}{n: int 1..9}"\n'
              '[[template]]\npattern = "AB-C{tail: rest}"\n')
        write(self.root, f"{d}/parametric/two/generator.toml",
              'format = "solidcraft-generator/2"\n'
              '[[template]]\npattern = "{kind}{n: int 1..9}"\n'
              '[parameters.kind]\ntype = "choice"\nvalues = ["ab-d", "EF"]\n')
        result = self.run_()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        entry, = json.loads((self.root / "index/catalog.json").read_text())["generators"]
        self.assertEqual(entry["prefixes"], ["ABC", "ABD", "AB-D", "EF"])

    def test_below_checked_is_refused_and_not_written(self):
        self.gen(checked=False)
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("t.s.g: below Checked, not publishable: no checks/", r.stdout)
        self.assertFalse((self.root / "index/catalog.json").exists())

    def test_failing_check_is_below_checked(self):
        d = self.gen()
        write(self.root, f"{d}/checks/0.57.0/AB-1.txt", "FAIL  x\n0/1 passed\n")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("spec check not passing", r.stdout)

    def test_code_missing_a_check_result_is_below_checked(self):
        self.gen(codes="AB-1\nAB-2\n")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("below Checked", r.stdout)
        self.assertIn("AB-2", r.stdout)

    def test_negative_example_that_matches_is_refused(self):
        self.gen(negatives=("CD-1", "AB-7"))
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("t.s.g: m1: negative example 'AB-7' matches", self.refused(r))

    def test_example_that_does_not_match_is_refused(self):
        self.gen(examples=("AB-1", "ZZ"))
        self.assertIn("t.s.g: m1: example 'ZZ' does not match", self.refused(self.run_()))

    def test_examples_and_negatives_are_required(self):
        self.gen(negatives=())
        self.assertIn("t.s.g: m1: examples and negative_examples are required", self.refused(self.run_()))

    def test_only_anchored_pattern_may_claim_exact(self):
        self.gen(pattern=r"AB-(?P<n>\d+)")
        self.assertIn("t.s.g: m1: only an anchored pattern may claim exact", self.refused(self.run_()))
        self.gen(pattern=r"AB-(?P<n>\d+)", confidence="likely")
        self.assertNotIn("only an anchored", self.run_().stdout)

    def test_lookaround_and_backreference_refused(self):
        self.gen(pattern=r"^AB-(?P<n>\d+)(?!x)$")
        self.assertIn("lookaround or backreference", self.run_().stdout)
        self.gen(pattern=r"^(A)\1B-(?P<n>\d+)$", examples=("AAB-1",))
        self.assertIn("lookaround or backreference", self.run_().stdout)

    def test_bad_regex_refused(self):
        self.gen(pattern="^AB-(")
        self.assertIn("m1: bad pattern", self.run_().stdout)

    def test_bad_regex_is_reported_not_a_crash_even_beside_a_good_generator(self):
        self.gen("g", pattern="^AB-(")
        self.gen("h")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("t.s.g: m1: bad pattern", self.refused(r)[0] if self.refused(r) else "")

    def test_param_naming_a_missing_capture_is_refused(self):
        self.gen()
        p = self.root / "vendors/t/s/g/generator.toml"
        p.write_text(p.read_text().replace('{n}"', '{missing}"'))
        self.assertIn("params.n names capture 'missing', which the pattern lacks", self.run_().stdout)

    def test_pattern_longer_than_400_characters_is_refused(self):
        self.gen(pattern="^AB-(?P<n>\\d+)" + "(?:x|y)?" * 60 + "$")
        self.assertIn("pattern over 400 characters", self.run_().stdout)

    def test_more_than_16_captures_is_refused(self):
        self.gen(pattern="^AB-(?P<n>\\d+)" + "(x)?" * 16 + "$")
        self.assertIn("more than 16 captures", self.run_().stdout)

    def test_keyword_repeating_an_input_choice_is_refused(self):
        self.gen()
        p = self.root / "vendors/t/s/g/generator.toml"
        p.write_text(p.read_text().replace("n = { min = 1, max = 9 }", 'n = { choices = ["Thing"] }'))
        self.assertIn("keyword 'thing' repeats an input choice", self.run_().stdout)

    def test_code_in_codes_txt_matching_no_pattern_is_refused(self):
        self.gen(codes="AB-1\nZZ-9\n")
        self.assertIn("codes.txt: 'ZZ-9' matches none of this generator's patterns", self.run_().stdout)

    def test_rejected_code_need_not_match(self):
        self.gen(codes="AB-1\n!ZZ-9  # no\n")
        self.assertEqual(self.run_().returncode, 0)

    def test_two_generators_claiming_the_same_example_exact(self):
        self.gen("g")
        self.gen("h")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("example 'AB-1' is also claimed exact by", r.stdout)

    def test_supersedes_or_coexists_allows_a_shared_example(self):
        self.gen("g", declares_extra='supersedes = ["t.s.old"]\ncoexists = ["t.s.h"]\n')
        self.gen("h", declares_extra='supersedes = ["t.s.old"]\ncoexists = ["t.s.g"]\n')
        r = self.run_()
        self.assertNotIn("also claimed exact", r.stdout)

    def test_one_refused_generator_keeps_others_out_of_the_write(self):
        self.gen("g")
        self.gen("h", checked=False, examples=("AB-1",), confidence="likely")
        self.assertEqual(self.run_().returncode, 1)
        self.assertFalse((self.root / "index/catalog.json").exists())

    def test_check_is_read_only_for_missing_and_stale_index(self):
        self.gen()
        p = self.root / "index/catalog.json"
        for contents in (None, "outdated\n"):
            with self.subTest(contents=contents):
                if contents is not None:
                    write(self.root, "index/catalog.json", contents)
                r = self.run_("--check")
                self.assertEqual((r.returncode, r.stdout, r.stderr),
                                 (1, "STALE  index/catalog.json\nSTALE  README.md generator table\n", ""))
                self.assertEqual(p.read_text() if p.exists() else None, contents)

    def test_newest_incomplete_checks_refuse_both_modes_without_overwriting(self):
        d = self.gen()
        self.assertEqual(self.run_().returncode, 0)
        p = self.root / "index/catalog.json"
        original = p.read_bytes()
        (self.root / d / "checks/0.58.0").mkdir()
        for args in ((), ("--check",)):
            with self.subTest(args=args):
                r = self.run_(*args)
                self.assertEqual((r.returncode, r.stdout, r.stderr),
                                 (1, "REFUSED  t.s.g: below Checked, not publishable: spec check not passing / missing on 0.58.0 for: AB-1\n", ""))
                self.assertEqual(p.read_bytes(), original)

    def test_schema_error_preserves_existing_index(self):
        d = self.gen()
        self.assertEqual(self.run_().returncode, 0)
        p = self.root / "index/catalog.json"
        original = p.read_bytes()
        m = self.root / d / "generator.toml"
        m.write_text(m.read_text().replace('kind = "generator"', 'kind = "unknown"'))
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("REFUSED  t.s.g:", r.stdout)
        self.assertIn("kind", r.stdout)
        self.assertEqual(p.read_bytes(), original)

    def test_empty_repository_writes_empty_catalogue(self):
        r = self.run_()
        self.assertEqual((r.returncode, r.stdout), (0, "wrote index/catalog.json: 0 generators\n"))
        self.assertEqual(json.loads((self.root / "index/catalog.json").read_text()),
                         {"schema": 1, "generators": []})
        self.assertEqual(self.run_("--check").stdout, "index/catalog.json and README.md generator table are up to date\n")


class RepoPatterns(unittest.TestCase):
    """Every match pattern in the repo must run in an engine without lookaround and backreferences."""

    BANNED = re.compile(r"\(\?(?:[=!]|<[=!]|P=)|\\[1-9]|\\k<")

    def test_no_pattern_uses_lookaround_or_backreference(self):
        files = sorted((Path(__file__).resolve().parent.parent / "vendors").glob("*/*/*/generator.toml"))
        self.assertGreater(len(files), 50)
        bad = [f"{f.parent.name}: {m['id']}" for f in files
               for m in tomllib.loads(f.read_text()).get("declares", {}).get("matches", []) if self.BANNED.search(m["pattern"])]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()

    def test_only_preserves_unselected_index_entry_and_readme_row(self):
        first = self.gen()
        other = self.gen(name="h", pattern=r"^CD-(?P<n>\d+)$",
                         examples=("CD-1",), negatives=("AB-1",), codes="CD-1\n")
        write(self.root, other + '/checks/0.57.0/CD-1.txt', 'PASS x\n1/1 passed\n')
        self.assertEqual(self.run_().returncode, 0)
        index = self.root / 'index/catalog.json'
        before = json.loads(index.read_text())['generators'][1]
        row = next(line for line in (self.root / 'README.md').read_text().splitlines()
                   if '| t.s.h |' in line)
        for directory in (first, other):
            path = self.root / directory / 'generator.toml'
            path.write_text(path.read_text().replace('0.1.0', '0.1.1'))
        result = self.run_('--only', 't.s.g')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        entries = json.loads(index.read_text())['generators']
        self.assertEqual(entries[0]['version'], '0.1.1')
        self.assertEqual(entries[1], before)
        self.assertIn(row, (self.root / 'README.md').read_text())
