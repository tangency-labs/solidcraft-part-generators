"""Offline release packaging in a temporary repository; no SolidCraft or GitHub."""
import hashlib, json, tempfile, unittest, zipfile
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write
from test_gen import fixture, generator


class Release(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        fixture(self.root, "release")
        self.d = generator(self.root)
        write(self.root, "library.toml", '''version = "2.3.4"
library = "parts"
publisher = "example"
folder = "Catalog"
name = "Example parts"
description = "Catalog parts for testing."
license = "MIT"
homepage = "https://example.org/parts"
repo = "example/parts"
manifest_version = 1
tags = ["parts"]
''')
        write(self.root, "LICENSE", "Test licence\n")
        # Fail closed if a future tool revision adds any publication command.
        for name in ("git", "gh"):
            p = write(self.root, f"bin/{name}", "#!/bin/sh\necho 'unexpected publication command' >&2\nexit 99\n")
            p.chmod(0o755)

    def run_(self, *args, **extra):
        import os
        return run_tool(self.root, "release", *args, SOURCE_DATE_EPOCH="946684800",
                        PATH=str(self.root / "bin") + os.pathsep + os.environ["PATH"], **extra)

    def manifest(self):
        return json.loads((self.root / "dist/example/parts.json").read_text())

    def test_archive_reproducible_across_folders_and_file_times(self):
        import os
        import shutil
        other = self.root / 'other-checkout'
        shutil.copytree(self.root, other)
        digests = []
        for root, timestamp in ((self.root, 946684800), (other, 1700000000)):
            for path in root.rglob('*'):
                if path.is_file():
                    os.utime(path, (timestamp, timestamp))
                    path.chmod(0o755)
            result = run_tool(root, 'release', '--out', str(root / 'packed'),
                              SOURCE_DATE_EPOCH='')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            archive = root / 'packed/parts-2.3.4.zip'
            digests.append(hashlib.sha256(archive.read_bytes()).hexdigest())
            with zipfile.ZipFile(archive) as packed:
                self.assertEqual(packed.namelist(), sorted(packed.namelist()))
                for info in packed.infolist():
                    self.assertEqual(info.create_system, 3)
                    self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                    self.assertEqual(info.extra, b'')
                    self.assertEqual(info.comment, b'')
        self.assertEqual(*digests)

    def test_index_pr_without_actions_token_is_a_notice(self):
        # Any index access fails, proving the skip happens before remote work.
        write(self.root, "runtime/index_listing.py", 'raise AssertionError("unexpected index access")\n')
        for manifest in ("dist/example/parts.json", "downloaded release/parts.json"):
            with self.subTest(manifest=manifest):
                r = self.run_("--open-index-pr", manifest, GITHUB_ACTIONS="true",
                              GH_TOKEN="", GITHUB_TOKEN="")
                import shlex
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout, "::notice::No index pull request was opened because "
                                 "PARTS_INDEX_TOKEN is empty. Run locally: tools/release --open-index-pr "
                                 + shlex.quote(manifest) + "\n")
                self.assertEqual(r.stderr, "")
                self.assertFalse((self.root / "dist").exists())

    def test_index_pr_with_token_keeps_existing_behavior(self):
        write(self.root, "runtime/index_listing.py", '''def open_pr(lib, manifest):
    print(f"open_pr: {lib['library']} {manifest}")
    return 7
''')
        for gh_token, github_token, actions in (("test-token", "", "true"),
                                                ("", "test-token", "true"),
                                                ("", "", "")):
            with self.subTest(gh_token=bool(gh_token), github_token=bool(github_token), actions=actions):
                r = self.run_("--open-index-pr", "dist/example/parts.json", GITHUB_ACTIONS=actions,
                              GH_TOKEN=gh_token, GITHUB_TOKEN=github_token)
                self.assertEqual(r.returncode, 7, r.stderr)
                self.assertEqual(r.stdout, "open_pr: parts dist/example/parts.json\n")
                self.assertEqual(r.stderr, "")

    def test_archive_manifest_notes_checksum_and_cleanup(self):
        r = self.run_("--tag", "v2.3.4", "--commit", "a" * 40)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("PACK  AB-1   1/1 passed\n", r.stdout)
        self.assertIn("2 part files,", r.stdout)
        zpath = self.root / "dist/parts-2.3.4.zip"
        digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
        self.assertEqual((self.root / "dist/parts-2.3.4.zip.sha256").read_text(), digest + "  parts-2.3.4.zip\n")
        m = self.manifest()
        self.assertEqual(m, {
            "$schema": "../../schema/library.schema.json", "manifest_version": 1,
            "id": "example.parts", "name": "Example parts", "publisher": "example", "repo": "example/parts",
            "release": {"tag": "v2.3.4", "asset": "parts-2.3.4.zip", "sha256": digest,
                        "size": zpath.stat().st_size, "commit": "a" * 40},
            "format": "folder", "format_version": 1, "min_solidcraft": "0.57.0", "license": "MIT",
            "description": "Catalog parts for testing.", "tags": ["parts"],
            "homepage": "https://example.org/parts", "tier": "unverified"})
        with zipfile.ZipFile(zpath) as z:
            self.assertEqual(set(z.namelist()), {"Catalog/", "Catalog/V/", "Catalog/V/S g/",
                "Catalog/LICENSE", "Catalog/README.md", "Catalog/V/S g/README.md",
                "Catalog/V/S g/AB-1.sc", "Catalog/V/S g/AB-1.step"})
            self.assertEqual(z.read("Catalog/LICENSE"), b"Test licence\n")
            self.assertEqual(z.read("Catalog/V/S g/README.md"), b"Catalog citation fixture.\n")
            self.assertEqual(z.read("Catalog/V/S g/AB-1.sc"), b"native fixture")
            notes = z.read("Catalog/README.md").decode()
            for text in ("# Example parts\n", "Version 2.3.4, built with SolidCraft 0.57.0.",
                         "| V/S g | `v.s.g` 1.2.3 | Checked | 1 |", "License: MIT (LICENSE)."):
                self.assertIn(text, notes)
            for info in z.infolist():
                self.assertEqual(info.date_time, (2000, 1, 1, 0, 0, 0))
                self.assertEqual(info.external_attr >> 16, 0o40755 if info.is_dir() else 0o100644)
        self.assertFalse((self.root / "dist/.work").exists())
        self.assertFalse((self.root / "dist/parts-2.3.4").exists())
        before = zpath.read_bytes()
        self.assertEqual(self.run_().returncode, 0)
        self.assertEqual(zpath.read_bytes(), before)
        self.assertNotIn("commit", self.manifest()["release"])
        self.assertNotIn("artwork", self.manifest()["release"])

    def test_generator_packages_ship_in_generators_folder(self):
        # a design folder (parametric/<id>/) ships whole under <folder>/Generators/<id>/, the files tools/workshop zips,
        # so a Parts Library install also gives Insert From Ordering Code its packages (solidcraft#32549)
        self.package_fixture()
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with zipfile.ZipFile(self.root / "dist/parts-2.3.4.zip") as z:
            names = set(z.namelist())
            for name in ("generator.toml", "ab-part.sc", "generator.rhai", "tables/sizes.csv", "PROVENANCE.md"):
                self.assertIn("Catalog/Generators/ab-part/" + name, names)
            self.assertNotIn("Catalog/Generators/ab-part/ab-part.recipe.json", names)
            self.assertEqual(z.read("Catalog/Generators/ab-part/ab-part.sc"), b"model fixture")
            self.assertIn("Generators/ holds the generator packages (ab-part)", z.read("Catalog/README.md").decode())

    def package_fixture(self):
        toolrepo.copy_tools(self.root, ["workshop"])
        model = self.root / "runtime/model.py"
        model.write_text(model.read_text() + """
def package_dirs(gen):
    return sorted(p.parent for p in (gen.dir / "parametric").glob("*/generator.toml"))

def build_design(pkg, force=False):
    import tomllib
    out = Path(pkg) / tomllib.loads((Path(pkg) / "generator.toml").read_text())["model"]
    out.write_text("model fixture")
    return out
""")
        pkg = self.d + "/parametric/ab-part"
        write(self.root, pkg + "/generator.toml", 'format = "solidcraft-generator/2"\nid = "ab-part"\nname = "AB part"\n'
              'model = "ab-part.sc"\nscript = "generator.rhai"\n[[template]]\npattern = "AB-{n: int 1..9}"\n')
        write(self.root, pkg + "/ab-part.recipe.json", '{"commands": []}\n')
        write(self.root, pkg + "/generator.rhai", "fn resolve(fields) { fields }\n")
        write(self.root, pkg + "/tables/sizes.csv", "key,a\n1,2\n")
        write(self.root, self.d + "/sources.toml", "[[source]]\nid = \"S1\"\ncatalogue = \"Catalog\"\nurl = \"https://example.org/c.pdf\"\n")
        return self.root / pkg

    def test_package_without_ordering_code_prefix_is_refused(self):
        pkg = self.package_fixture()
        manifest = pkg / "generator.toml"
        valid = manifest.read_text()
        for pattern in ("{n: int 1..9}", "[-AB]{n: int 1..9}"):
            with self.subTest(pattern=pattern):
                manifest.write_text(valid + '\n[[template]]\npattern = "' + pattern + '"\n')
                r = self.run_()
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn(f"REFUSED  v.s.g package ab-part: package ab-part template 2 {pattern!r}: "
                              "must yield non-empty ordering-code prefixes", r.stdout)
                self.assertFalse((self.root / "dist/parts-2.3.4.zip").exists())
                self.assertFalse((self.root / "dist/example/parts.json").exists())

    def _card(self, width, height, pad=0):
        import struct, zlib
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        raw = b"".join(b"\x00" + b"\x80\x80\x80" * width for _ in range(height))
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"tEXt", b"pad\x00" + b"x" * pad) + chunk(b"IEND", b""))
        (self.root / "library-card.png").write_bytes(png)
        toml = self.root / "library.toml"
        if "card =" not in toml.read_text():
            toml.write_text(toml.read_text() + 'card = "library-card.png"\n')
        return png

    def test_card_picture_is_attached_and_pinned_as_artwork(self):
        png = self._card(128, 64)
        r = self.run_("--tag", "v2.3.4")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.root / "dist/parts-card-2.3.4.png").read_bytes(), png)
        self.assertEqual(self.manifest()["release"]["artwork"], {
            "asset": "parts-card-2.3.4.png", "sha256": hashlib.sha256(png).hexdigest(), "size": len(png),
            "width": 128, "height": 64})

    def test_card_picture_outside_the_index_limits_is_refused(self):
        for w, h, pad, why in ((32, 64, 0, "each side must be 64 to 1024"), (128, 64, 300_000, "at most 262144")):
            with self.subTest(why=why):
                self._card(w, h, pad)
                r = self.run_()
                self.assertNotEqual(r.returncode, 0)
                self.assertIn(why, r.stdout + r.stderr)
        (self.root / "library-card.png").write_bytes(b"GIF89a not a png at all.")
        r = self.run_()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a PNG file", r.stdout + r.stderr)

    def test_keep_custom_out_vendor_preview_and_options(self):
        write(self.root, "vendors/v/vendor.toml", 'name = "Example Vendor"\n')
        write(self.root, f"{self.d}/preview.png", "preview fixture")
        write(self.root, f"{self.d}/codes.txt", "AB-1 zebra alpha\n!AB-0\n")
        write(self.root, f"{self.d}/checks/0.57.0/AB-1-alpha-zebra.txt", "1/1 passed\n")
        r = self.run_("--keep", "--out", "packed parts")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        top = self.root / "packed parts/parts-2.3.4/Catalog/Example Vendor/S g"
        self.assertEqual((top / "AB-1 (alpha) (zebra).step").read_text(), "step fixture")
        self.assertEqual((top / "preview.png").read_text(), "preview fixture")

    def test_mismatched_tag_refused_before_creating_output(self):
        for tag in ("2.3.4", "v2.3.5", ""):
            with self.subTest(tag=tag):
                r = self.run_("--tag", tag)
                # An empty tag is treated as omitted.
                if not tag:
                    self.assertEqual(r.returncode, 0)
                    continue
                self.assertEqual(r.returncode, 1)
                self.assertEqual(r.stderr, f"tag {tag!r} does not match library.toml version '2.3.4' (expected v2.3.4)\n")
                self.assertFalse((self.root / "dist").exists())

    def test_unchecked_generator_skipped_and_empty_release_refused(self):
        (self.root / self.d / "checks/0.57.0/AB-1.txt").unlink()
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("SKIP  v.s.g: spec check not passing / missing on 0.57.0 for: AB-1", r.stdout)
        self.assertEqual(r.stderr, "no generator is at the Checked level: nothing to release\n")
        self.assertFalse((self.root / "dist/parts-2.3.4.zip").exists())

    def test_build_and_spec_failures_refuse_release(self):
        for extra, message in [({"INSERT_ERROR": "value"}, "unsupported length"),
                               ({"INSERT_ERROR": "model"}, "recipe failed"),
                               ({"CHECK_FAIL": "1"}, "spec check fails on the built design (0/1 passed)")]:
            with self.subTest(extra=extra):
                r = self.run_(**extra)
                self.assertEqual(r.returncode, 1)
                self.assertIn("REFUSED  v.s.g AB-1: " + message, r.stdout)
                self.assertEqual(r.stderr, "1 code(s) failed: no release written\n")
                self.assertFalse((self.root / "dist/parts-2.3.4.zip").exists())

    def test_schema_refuses_invalid_commit(self):
        r = self.run_("--commit", "short")
        self.assertEqual(r.returncode, 1)
        self.assertIn("manifest does not match the parts index schema:", r.stderr)
        self.assertIn("commit", r.stderr)
        self.assertFalse((self.root / "dist/example/parts.json").exists())

    def test_empty_repository(self):
        import shutil
        shutil.rmtree(self.root / "vendors")
        r = self.run_()
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (1, "", "no generator is at the Checked level: nothing to release\n"))

    def test_unchecked_generator_does_not_block_checked_one(self):
        d = generator(self.root, "unchecked")
        (self.root / d / "checks/0.57.0/AB-1.txt").unlink()
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("SKIP  v.s.unchecked:", r.stdout)
        with zipfile.ZipFile(self.root / "dist/parts-2.3.4.zip") as z:
            self.assertFalse(any("unchecked" in n for n in z.namelist()))

    def test_epoch_clamped_and_constant_fallback(self):
        import os
        for epoch, git_output, expected in [("1", "", (1980, 1, 1, 0, 0, 0)),
                                             ("", "946684800", (1980, 1, 1, 0, 0, 0)),
                                             ("", "", (1980, 1, 1, 0, 0, 0))]:
            with self.subTest(epoch=epoch, git_output=git_output):
                write(self.root, "bin/git", "#!/bin/sh\necho '" + git_output + "'\n")
                r = run_tool(self.root, "release", SOURCE_DATE_EPOCH=epoch,
                             PATH=str(self.root / "bin") + os.pathsep + os.environ["PATH"])
                self.assertEqual(r.returncode, 0, r.stderr)
                with zipfile.ZipFile(self.root / "dist/parts-2.3.4.zip") as z:
                    self.assertTrue(all(i.date_time == expected for i in z.infolist()))

    def test_parse_refusal_is_reported(self):
        write(self.root, f"{self.d}/src/reader.py",
              'def parse(code, **opts): raise SystemExit("catalog size unavailable")\n')
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("REFUSED  v.s.g AB-1: catalog size unavailable", r.stdout)
        self.assertEqual(r.stderr, "1 code(s) failed: no release written\n")

    def test_parts_built_side_by_side_match_one_at_a_time(self):
        codes = [f"AB-{n}" for n in range(1, 8)]
        write(self.root, f"{self.d}/codes.txt", "\n".join(codes) + "\n!AB-0\n")
        for c in codes:
            write(self.root, f"{self.d}/checks/0.57.0/{c}.txt", "PASS  length\n1/1 passed\n")
        packed = []
        for jobs in ("1", "3"):
            r = self.run_("--jobs", jobs, "--out", "packed" + jobs)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual([l.split()[1] for l in r.stdout.splitlines() if l.startswith("PACK")], codes)
            packed.append((self.root / f"packed{jobs}/parts-2.3.4.zip").read_bytes())
        self.assertEqual(*packed)

    def test_every_failing_part_is_reported_when_built_side_by_side(self):
        write(self.root, f"{self.d}/codes.txt", "AB-1\nAB-2\nAB-3\n!AB-0\n")
        for n in (2, 3):
            write(self.root, f"{self.d}/checks/0.57.0/AB-{n}.txt", "PASS  length\n1/1 passed\n")
        r = self.run_("--jobs", "2", CHECK_FAIL="1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout.count("REFUSED  v.s.g AB-"), 3, r.stdout)
        self.assertFalse((self.root / "dist/parts-2.3.4.zip").exists())

    def compare_(self, *args):
        toolrepo.copy_tools(self.root, ["release-compare"])
        return run_tool(self.root, "release-compare", *args)

    def test_compare_finds_a_part_that_differs(self):
        write(self.root, "runtime/check/__init__.py", "def run_measure(path, cmds, out, name):\n    return open(path).read()\n")
        self.assertEqual(self.run_().returncode, 0)
        zpath = self.root / "dist/parts-2.3.4.zip"
        r = self.compare_(str(zpath))
        self.assertEqual((r.returncode, r.stdout), (0, "SAME  v.s.g AB-1\n1 compared, 0 different\n"), r.stderr)
        with zipfile.ZipFile(zpath) as z:
            files = {n: z.read(n) for n in z.namelist()}
        for ending, new, why in ((".sc", b"another part", "measured body"), (".step", b"DATA;other", "STEP geometry"),
                                 (".sc", None, "not in the zip")):
            with self.subTest(why=why):
                with zipfile.ZipFile(self.root / "changed.zip", "w") as z:
                    for n, data in files.items():
                        if n.endswith("/AB-1" + ending):
                            if new is None:
                                continue
                            data = new
                        z.writestr(n, data)
                r = self.compare_(str(self.root / "changed.zip"))
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn("DIFF  v.s.g AB-1: " + why, r.stdout)

    def test_two_codes_with_one_file_name_are_refused(self):
        write(self.root, f"{self.d}/codes.txt", "AB+1\nAB/1\n!AB-0\n")
        for f in (self.root / self.d / "checks/0.57.0").glob("*.txt"):
            f.unlink()
        write(self.root, f"{self.d}/checks/0.57.0/AB_1.txt", "PASS  length\n1/1 passed\n")
        r = self.run_()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("AB/1: same file name as AB+1", r.stdout)
        self.assertFalse((self.root / "dist/parts-2.3.4.zip").exists())

    def test_sample_takes_codes_from_the_whole_list(self):
        from runtime.release_build import sample
        self.assertEqual(sample(list(range(9)), 1), [4])
        self.assertEqual(sample(list(range(9)), 3), [1, 4, 7])
        self.assertEqual(sample([5], 3), [5])
        self.assertEqual(sample([], 1), [])

    PACKS = '''[[pack]]
id = "first"
name = "First makers"
series = ["v/s"]
[[pack]]
id = "rest"
name = "The rest"
vendors = ["w"]
'''

    def two_vendors(self):
        """Two makers with a generator package each, split over two packs."""
        import shutil
        self.package_fixture()
        other = self.root / "vendors/w/s/g"
        shutil.copytree(self.root / self.d, other)
        for f in other.rglob("*"):
            if f.is_file() and f.suffix in (".toml", ".json"):
                f.write_text(f.read_text().replace("v.s.g", "w.s.g").replace("ab-part", "cd-part").replace("AB-{n", "CD-{n"))
        for f in list((other / "parametric/ab-part").iterdir()):
            f.rename(f.with_name(f.name.replace("ab-part", "cd-part")))
        (other / "parametric/ab-part").rename(other / "parametric/cd-part")
        codes = self.root / self.d / "codes.txt"
        codes.write_text(codes.read_text().rstrip("\n") + "\nAB-2\nAB-3\n")
        for n in (2, 3):
            write(self.root, f"{self.d}/checks/0.57.0/AB-{n}.txt", "PASS  length\n1/1 passed\n")
        write(self.root, "release-packs.toml", self.PACKS)
        gen = self.root / "runtime/model.py"
        gen.write_text(gen.read_text().replace("return path, None", 'return path, {"design": "ab-part" if g.id == "v.s.g" else "cd-part"}'))

    def test_packs_hold_the_parts_and_the_library_the_packages(self):
        self.two_vendors()
        for args in ((), ("--pack", "first"), ("--pack", "rest")):
            r = self.run_(*args)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        names = {}
        for f in ("parts-2.3.4", "catalog-parts-first-2.3.4", "catalog-parts-rest-2.3.4"):
            with zipfile.ZipFile(self.root / f"dist/{f}.zip") as z:
                names[f] = {n for n in z.namelist() if not n.endswith("/")}
        library = names["parts-2.3.4"]
        parts = {n for n in library if n.endswith((".sc", ".step")) and not n.startswith("Catalog/Generators/")}
        self.assertEqual({n.split("/")[1] for n in parts}, {"V", "W"})
        self.assertEqual(len(parts), 2, "one design of each family, no STEP file")
        self.assertIn("Catalog/V/S g/AB-2.sc", parts)
        self.assertLessEqual({"Catalog/Generators/ab-part/ab-part.sc", "Catalog/Generators/cd-part/cd-part.sc"}, library)
        self.assertEqual(names["catalog-parts-first-2.3.4"], {"Catalog/README first.md", "Catalog/LICENSE", "Catalog/V/S g/README.md",
                                                              *(f"Catalog/V/S g/AB-{n}.{ext}" for n in (1, 2, 3) for ext in ("sc", "step"))})
        self.assertEqual({n.split("/")[1] for n in names["catalog-parts-rest-2.3.4"]}, {"README rest.md", "LICENSE", "W"})
        self.assertEqual(self.manifest()["release"]["asset"], "parts-2.3.4.zip")        # a pack writes no listing
        r = self.run_("--summary", "dist")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout.count("| catalog-parts-"), 2)
        report = self.root / "dist/parts-2.3.4.zip.report.json"
        report.write_text(report.read_text().replace('"cd-part"', '"another"'))
        (self.root / "dist/catalog-parts-first-2.3.4.zip").unlink()
        r = self.run_("--summary", "dist")
        self.assertEqual(r.returncode, 1)
        self.assertIn("REFUSED  missing: catalog-parts-first-2.3.4.zip", r.stdout)
        self.assertIn("REFUSED  catalog-parts-rest-2.3.4.zip: w.s.g parts were made by package cd-part", r.stdout)

    def test_packs_that_miss_or_repeat_a_family_are_refused(self):
        self.two_vendors()
        more = '[[pack]]\nid = "more"\nname = "More"\n'
        for text, why in ((self.PACKS.replace('"w"', '"x"'), "w.s.g is in no pack"),
                          (self.PACKS.replace('"w"', '"w", "x"'), "no such vendor or series folder: x"),
                          (self.PACKS + more + 'series = ["v/s"]\n', "v/s is in first and in more"),
                          (self.PACKS + more, "pack more takes nothing")):
            with self.subTest(why=why):
                write(self.root, "release-packs.toml", text)
                r = self.run_("--packs")
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(why, r.stderr)
        write(self.root, "release-packs.toml", self.PACKS)
        self.assertIn("has no pack 'none'", self.run_("--pack", "none").stderr)

    def test_zips_solidcraft_would_not_take_are_refused(self):
        self.two_vendors()
        limits = self.root / "runtime/release_packs.py"
        text = limits.read_text()
        for old, new, args, why in (("MAX_PACKAGES = 256", "MAX_PACKAGES = 1", (), "2 generator packages; SolidCraft lists 1 "),
                                    ("MAX_ENTRIES = 20_000", "MAX_ENTRIES = 7", ("--pack", "first"), "12 entries; SolidCraft installs a library of at most 7"),
                                    ("MAX_UNPACKED = 4 * 1024**3", "MAX_UNPACKED = 9", ("--pack", "first"), "bytes unpacked; SolidCraft installs at most 9")):
            with self.subTest(why=why):
                self.assertIn(old, text)
                limits.write_text(text.replace(old, new))
                r = self.run_(*args)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(why, r.stderr)
                self.assertFalse(list((self.root / "dist").glob("*.zip")))

    def test_a_rehearsal_packs_too_many_packages_and_the_summary_refuses_them(self):
        self.two_vendors()
        limits = self.root / "runtime/release_packs.py"
        limits.write_text(limits.read_text().replace("MAX_PACKAGES = 256", "MAX_PACKAGES = 1"))
        for args in (("--rehearsal",), ("--pack", "first"), ("--pack", "rest")):
            r = self.run_(*args)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.run_("--summary", "dist")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("REFUSED  parts-2.3.4.zip: 2 generator packages; SolidCraft lists 1 ", r.stdout)
        self.assertEqual(r.stdout.count("| catalog-parts-"), 2)

    def test_every_family_of_this_repository_is_in_one_pack(self):
        r = run_tool(toolrepo.REPO, "release", "--packs")
        self.assertEqual(r.returncode, 0, r.stderr)
        for p in json.loads(r.stdout):
            # two files per code; a folder with its note and picture per family
            self.assertLess(2 * p["codes"] + 3 * p["generators"] + 20, 20_000, p["id"])

    def test_jobs_below_one_is_refused(self):
        self.assertEqual(self.run_("--jobs", "0").returncode, 2)

    def test_no_dry_run_option(self):
        r = self.run_("--dry-run")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unrecognized arguments: --dry-run", r.stderr)


if __name__ == "__main__":
    unittest.main()
