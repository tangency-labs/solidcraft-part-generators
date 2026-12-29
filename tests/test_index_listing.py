"""The parts-index listing helpers of tools/release (no GitHub)."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime import index_listing as il

LIB = {"library": "part-generators", "publisher": "tangency-labs", "repo": "tangency-labs/solidcraft-part-generators"}


class IndexListing(unittest.TestCase):
    def test_versions_order_numerically(self):
        self.assertEqual(il.newest(["v0.3.0", "v0.4.3", "v0.10.0", "v0.4.10", "nightly"]), "v0.10.0")
        self.assertEqual(il.newest([]), None)
        self.assertLess(il.vtuple("v0.4.3"), il.vtuple("v0.4.10"))

    def test_only_the_release_block_changes(self):
        text = json.dumps({"$schema": "s", "id": "x", "release": {"tag": "v0.3.0", "size": 1}, "tags": [], "tier": "unverified"},
                          indent=2) + "\n"
        out = il.with_release(text, {"tag": "v0.4.3", "size": 2})
        self.assertEqual(list(json.loads(out)), ["$schema", "id", "release", "tags", "tier"])
        self.assertEqual(json.loads(out)["release"], {"tag": "v0.4.3", "size": 2})
        self.assertEqual(len(out.splitlines()), len(text.splitlines()))

    def test_branch_and_path(self):
        self.assertEqual(il.branch(LIB), "part-generators-listing")
        self.assertEqual(il.listing_path(LIB), "libraries/tangency-labs/part-generators.json")

    def test_verdict(self):
        self.assertTrue(il.verdict("v0.4.3", "v0.4.3", None)[0])
        self.assertTrue(il.verdict("v0.4.3", None, None)[0])
        ok, msg = il.verdict("v0.3.0", "v0.4.3", "https://example/pull/4")
        self.assertTrue(ok); self.assertIn("pull/4", msg)
        ok, msg = il.verdict("v0.3.0", "v0.4.3", None)
        self.assertFalse(ok); self.assertIn("BEHIND", msg); self.assertIn("--open-index-pr", msg)
        self.assertFalse(il.verdict(None, "v0.1.0", None)[0])

    def test_tracking_verdict(self):
        self.assertTrue(il.tracking_verdict("v0.4.3", "v0.4.3", 30)[0])
        ok, msg = il.tracking_verdict("v0.4.3", "v0.4.4", 0.5)
        self.assertTrue(ok); self.assertIn("not pinned it yet", msg)
        ok, msg = il.tracking_verdict("v0.4.3", "v0.4.4", il.RESOLVE_GRACE_HOURS + 1)
        self.assertFalse(ok); self.assertIn("BEHIND", msg)
        self.assertTrue(il.tracking_verdict(None, None, None)[0])
        self.assertTrue(il.tracks({"release": {"track": "latest", "asset_glob": "a-*.zip"}}))
        self.assertFalse(il.tracks({"release": {"tag": "v1"}}))
        self.assertFalse(il.tracks(None))

    def test_a_tracking_listing_needs_no_pull_request(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "part-generators.json"; m.write_text(json.dumps({"release": {"tag": "v9.9.9"}}))
            with patch.object(il, "listing", return_value={"release": {"track": "latest"}}), \
                 patch.object(il.subprocess, "run", side_effect=AssertionError("ran")), patch.dict(os.environ, {"GH_TOKEN": "x"}):
                self.assertEqual(il.open_pr(LIB, m), 0)

    def test_ci_without_token_refuses_before_any_command(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "part-generators.json"; m.write_text(json.dumps({"release": {"tag": "v9.9.9"}}))
            env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
            env["GITHUB_ACTIONS"] = "true"
            with patch.dict(os.environ, env, clear=True), patch.object(il.subprocess, "run", side_effect=AssertionError("ran")), \
                 patch.object(il, "listing", return_value={"release": {"tag": "v9.9.8"}}):
                self.assertEqual(il.open_pr(LIB, m), 1)


    def test_pinned_tag(self):
        self.assertEqual(il.pinned_tag(json.dumps({"release": {"tag": "v0.4.7"}})), "v0.4.7")
        self.assertIsNone(il.pinned_tag(json.dumps({"release": {"track": "latest"}})))
        self.assertIsNone(il.pinned_tag(None))

    def test_the_one_listing_pull_request_is_found_by_its_file_not_its_branch(self):
        path = il.listing_path(LIB)
        prs = [{"number": 5, "headRefName": "tracking-latest", "files": [{"path": path}]},
               {"number": 10, "headRefName": "part-generators-0.4.7", "files": [{"path": path}]},
               {"number": 11, "headRefName": "other", "files": [{"path": "libraries/x/y.json"}]}]
        pins = {"tracking-latest": None, "part-generators-0.4.7": "v0.4.7", "other": "v1.0.0"}
        self.assertEqual(il.pick_listing_pr(prs, path, pins.get)["number"], 10)
        self.assertIsNone(il.pick_listing_pr(prs[:1], path, pins.get))

    def test_a_pull_request_that_also_changes_the_index_gets_no_version(self):
        path = il.listing_path(LIB)
        both = {"number": 5, "headRefName": "tracking", "files": [{"path": path}, {"path": "schema/library.schema.json"}]}
        only = {"number": 10, "headRefName": "pin", "files": [{"path": path}]}
        pins = {"tracking": "v0.5.9", "pin": "v0.4.7"}
        self.assertEqual(il.pick_listing_pr([both, only], path, pins.get)["number"], 10)
        self.assertIsNone(il.pick_listing_pr([both], path, pins.get))

    def test_keys_the_index_does_not_know_are_left_out(self):
        rel = {"tag": "v1.0.0", "asset": "a.zip", "sha256": "0", "size": 1, "commit": "0", "artwork": {"asset": "a.png"}}
        pinned = {"required": ["tag", "asset", "sha256"], "properties": dict.fromkeys(["tag", "asset", "sha256", "size", "commit"], {})}
        track = {"required": ["track"], "properties": {"track": {}, "artwork": {}}}
        def schema(*forms):
            return json.dumps({"properties": {"release": {"oneOf": list(forms)} if len(forms) > 1 else forms[0]}})
        plain = {k: v for k, v in rel.items() if k != "artwork"}
        self.assertEqual(il.accepted(rel, schema(pinned)), plain)
        self.assertEqual(il.accepted(rel, schema(pinned, track)), plain)
        pinned["properties"]["artwork"] = {}
        self.assertEqual(il.accepted(rel, schema(pinned)), rel)
        self.assertEqual(il.accepted(rel, None), rel)

    def test_a_new_release_updates_the_open_pull_request_in_place(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        calls, runs = [], []
        def gh(*args, check=True):
            calls.append(args)
            if args[:2] == ("repo", "clone"):
                f = Path(args[3]) / il.listing_path(LIB); f.parent.mkdir(parents=True)
                f.write_text(json.dumps({"id": "x", "release": {"tag": "v0.4.7"}}, indent=2) + "\n")
            return ""
        pr = {"number": 10, "url": "https://example/pull/10", "headRefName": "part-generators-0.4.7"}
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "part-generators.json"; m.write_text(json.dumps({"release": {"tag": "v0.4.8"}}))
            with patch.object(il, "listing", return_value={"release": {"tag": "v0.3.0"}}), \
                 patch.object(il, "_listing_pr", return_value=(pr, "v0.4.7")), patch.object(il, "_gh", side_effect=gh), \
                 patch.object(il.subprocess, "run", side_effect=lambda a, **k: runs.append(a)), \
                 patch.dict(os.environ, {"GH_TOKEN": "x", "GITHUB_ACTIONS": ""}):
                self.assertEqual(il.open_pr(LIB, m), 0)
        self.assertIn("--branch", calls[0]); self.assertIn("part-generators-0.4.7", calls[0])
        self.assertFalse(any(r[3:5] == ["checkout", "-q"] for r in runs))
        self.assertIn(["git", "-C", runs[0][2], "push", "-q", "origin", "HEAD:part-generators-0.4.7"], runs)
        self.assertEqual(calls[-1][:3], ("pr", "edit", "10"))
        self.assertFalse(any(c[:2] == ("pr", "create") for c in calls))


if __name__ == "__main__":
    unittest.main()
