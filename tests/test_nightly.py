"""Which generators a nightly spec check runs, how they are split into jobs, and what the workflows do with it (runtime/nightly.py)."""
import json
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from runtime import nightly
from toolrepo import copy_tools, git, run_tool, write

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 23)
GENERATORS = [f"vendors/maker/s{n}/part" for n in range(40)]


def run(number, day, sha, conclusion="success", status="completed", event="schedule"):
    return {"run_number": number, "created_at": f"{day}T02:17:00Z", "head_sha": sha, "status": status, "conclusion": conclusion,
            "event": event, "html_url": f"https://example.com/{number}"}


class Tree(unittest.TestCase):
    """Forty small generators and the shared code one spec check imports."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        write(self.root, "tools/check", "from runtime import registry, model\n")
        write(self.root, "runtime/__init__.py", "")
        write(self.root, "runtime/registry.py", "def f():\n    from runtime.sc import slug\n")
        write(self.root, "runtime/model.py", "from . import sc\n")
        write(self.root, "runtime/sc.py", "import os\n")
        write(self.root, "runtime/screw.py", "")
        write(self.root, "runtime/lonely.py", "")
        for d in GENERATORS:
            write(self.root, d + "/generator.toml", '[entry]\nparse = "catalog:parse"\ncheck = "check:check"\nshots = "shots"\n')
            write(self.root, d + "/codes.txt", "# codes\n\nA1\n!B1  # refused\n")
            write(self.root, d + "/src/catalog.py", "")
            write(self.root, d + "/src/check.py", "from .catalog import parse\n")
        write(self.root, GENERATORS[3] + "/src/catalog.py", "from . import sizes\n")
        write(self.root, GENERATORS[3] + "/src/sizes.py", "from runtime import screw\n")

    def plan(self, runs, head="b" * 40, changes=([], False), today=TODAY, number=100):
        self.compared = []

        def diff(sha):
            self.compared.append(sha)
            return changes
        return nightly.plan_night(self.root, runs, number, today, head, diff)

    def turn(self, *days):
        return {d for d in GENERATORS if any(nightly.due(d, day) for day in days)}


class Selection(Tree):
    YESTERDAY = TODAY - timedelta(1)

    def test_same_commit_after_a_pass_runs_only_the_rotation(self):
        plan = self.plan([run(99, self.YESTERDAY, "a" * 40)], head="a" * 40)
        self.assertEqual(set(plan.chosen), self.turn(TODAY))
        self.assertTrue(plan.repeat)
        self.assertEqual(self.compared, [])
        self.assertEqual(set(plan.chosen) | set(plan.others), set(GENERATORS))

    def test_same_commit_after_a_night_that_did_not_pass_skips_nothing(self):
        for conclusion, status in (("failure", "completed"), ("cancelled", "completed"), ("timed_out", "completed"), (None, "in_progress")):
            with self.subTest(conclusion=conclusion, status=status):
                plan = self.plan([run(99, self.YESTERDAY, "a" * 40, conclusion, status),
                                  run(98, TODAY - timedelta(2), "a" * 40)], head="a" * 40)
                self.assertFalse(plan.repeat)
                self.assertEqual(set(plan.chosen), self.turn(TODAY, self.YESTERDAY))
                self.assertEqual(nightly.skipped_jobs(plan), [])

    def test_changes_are_taken_from_the_last_pass_not_from_the_last_run(self):
        self.plan([run(98, TODAY - timedelta(2), "a" * 40), run(99, self.YESTERDAY, "c" * 40, "failure")])
        self.assertEqual(self.compared, ["a" * 40])

    def test_changed_generator_is_checked_besides_the_rotation(self):
        changed = next(d for d in GENERATORS if d not in self.turn(TODAY))
        plan = self.plan([run(99, self.YESTERDAY, "a" * 40)], changes=([changed + "/data/sizes.csv", "docs/designs.md"], False))
        self.assertEqual(set(plan.chosen), self.turn(TODAY) | {changed})
        self.assertEqual(plan.chosen[changed], "changed")
        self.assertFalse(plan.repeat)

    def test_no_earlier_pass_checks_everything(self):
        for runs in ([], [run(99, self.YESTERDAY, "a" * 40, "failure")]):
            self.assertEqual(set(self.plan(runs).chosen), set(GENERATORS))

    def test_unknown_changes_check_everything(self):
        self.assertEqual(set(self.plan([run(99, self.YESTERDAY, "a" * 40)], changes=None).chosen), set(GENERATORS))

    def test_a_night_that_never_started_leaves_its_slice_to_the_next(self):
        plan = self.plan([run(99, TODAY - timedelta(3), "a" * 40)], head="a" * 40)
        self.assertEqual(set(plan.chosen), self.turn(TODAY, self.YESTERDAY, TODAY - timedelta(2)))
        self.assertTrue(plan.repeat)

    def test_a_week_without_a_pass_checks_everything(self):
        self.assertEqual(set(self.plan([run(99, TODAY - timedelta(9), "a" * 40)]).chosen), set(GENERATORS))

    def test_two_runs_on_one_day_still_check_that_days_slice(self):
        self.assertEqual(set(self.plan([run(99, TODAY, "a" * 40)], head="a" * 40).chosen), self.turn(TODAY))

    def test_hand_runs_and_later_runs_are_no_evidence(self):
        runs = [run(99, self.YESTERDAY, "a" * 40, event="workflow_dispatch"), run(100, TODAY, "a" * 40), run(101, TODAY, "a" * 40)]
        self.assertIsNone(self.plan(runs, head="a" * 40).base)

    def test_a_skip_is_reported_with_its_reason_and_the_unchecked_by_name(self):
        plan = self.plan([run(99, self.YESTERDAY, "a" * 40)], head="a" * 40)
        text = nightly.report(plan, nightly.shards(self.root, plan.chosen))
        self.assertIn("Skipped: generated files and held part rebuild. They passed on this same commit", text)
        for d, day in plan.others.items():
            self.assertIn(f"| {d} | {day} |", text)
        self.assertIn("This run says nothing about them", text)

    def test_an_empty_selection_is_reported_as_a_skipped_spec_check(self):
        base = nightly.Night(99, self.YESTERDAY, "a" * 40, True, "success")
        plan = nightly.Plan({}, {GENERATORS[0]: TODAY + timedelta(1)}, base, repeat=True)
        self.assertEqual(nightly.shards(self.root, plan.chosen), [])
        self.assertIn("Skipped: spec check.", nightly.report(plan, []))


class Rotation(unittest.TestCase):
    def test_every_generator_has_exactly_one_turn_in_any_week(self):
        for start in (TODAY, date(2026, 12, 29), date(2028, 2, 26)):      # over a new year and a leap day too
            days = [start + timedelta(n) for n in range(nightly.ROTATION_DAYS)]
            for d in GENERATORS:
                self.assertEqual(sum(nightly.due(d, day) for day in days), 1)

    def test_next_turn_is_after_today_and_due(self):
        for d in GENERATORS:
            turn = nightly.next_turn(d, TODAY)
            self.assertTrue(nightly.due(d, turn))
            self.assertTrue(1 <= (turn - TODAY).days <= nightly.ROTATION_DAYS)


class Changed(Tree):
    def changed(self, *paths, workflow=False):
        return set(nightly.changed_generators(self.root, GENERATORS, list(paths), workflow))

    def test_shared_code_every_spec_check_runs_means_all(self):
        for path in ("tools/check", "runtime/registry.py", "runtime/model.py", "runtime/sc.py", "runtime/__init__.py"):
            with self.subTest(path=path):
                self.assertEqual(self.changed(path), set(GENERATORS))

    def test_shared_code_one_generator_runs_means_that_one(self):
        self.assertEqual(self.changed("runtime/screw.py"), {GENERATORS[3]})

    def test_code_no_spec_check_runs_means_none(self):
        self.assertEqual(self.changed("runtime/lonely.py", "tools/proof", "docs/designs.md", "README.md"), set())

    def test_generated_and_documentation_files_mean_none(self):
        d = GENERATORS[0]
        self.assertEqual(self.changed(*(f"{d}/{f}" for f in ("checks/0.55.0/A.txt", "shots/a.png", "PROVENANCE.md", "review.toml",
                                                          "README.md", "preview.png"))), set())

    def test_every_other_file_of_the_folder_counts(self):
        d = GENERATORS[0]
        for f in ("codes.txt", "generator.toml", "sources.toml", "data/a.csv", "src/check.py", "parametric/a/generator.rhai"):
            with self.subTest(file=f):
                self.assertEqual(self.changed(f"{d}/{f}"), {d})

    def test_a_file_of_the_series_and_a_removed_generator(self):
        self.assertEqual(self.changed("vendors/maker/s0/shared.csv"), {GENERATORS[0]})
        self.assertEqual(self.changed("vendors/maker/gone/part/codes.txt"), set())

    def test_the_spec_check_part_of_the_workflow_means_all(self):
        self.assertEqual(self.changed(workflow=True), set(GENERATORS))
        text = (ROOT / nightly.WORKFLOW).read_text()
        part = nightly.spec_check_part(text)
        self.assertIn("sc_ver: [", part)
        self.assertIn("tools/check $DIRS", part)
        self.assertNotIn("tools/rebuild-check", part)

    def test_the_real_spec_check_uses_the_shared_runtime(self):
        used = nightly.CheckCode(ROOT).of("vendors/misumi/cb/cap-screw")
        self.assertLessEqual({"tools/check", "runtime/check/__init__.py", "runtime/model.py", "runtime/sc.py", "runtime/registry.py",
                              "runtime/minimum.py", "runtime/filecache.py"}, used)
        self.assertNotIn("runtime/table_check.py", used)


class Jobs(unittest.TestCase):
    def test_no_job_is_longer_than_the_limit(self):
        costs = {f"g{n:03}": 60 + 37 * (n % 50) for n in range(300)}
        jobs = nightly.split(costs, 7200)
        self.assertEqual(sorted(d for j in jobs for d in j), sorted(costs))
        self.assertLessEqual(max(sum(costs[d] for d in j) for j in jobs), 7200)

    def test_a_generator_longer_than_the_limit_is_kept_whole(self):
        jobs = nightly.split({"long": 9000, "a": 10, "b": 20}, 7200)
        self.assertEqual(sorted(d for j in jobs for d in j), ["a", "b", "long"])

    def test_no_generators_no_jobs(self):
        self.assertEqual(nightly.split({}), [])

    def test_the_whole_library_stays_well_below_the_job_limit(self):
        dirs = nightly.generator_dirs(ROOT)
        jobs = nightly.shards(ROOT, dirs)
        self.assertEqual(sorted(d for j in jobs for d in j["dirs"].split()), dirs)
        for job in jobs:
            self.assertLessEqual(sum(nightly.seconds(ROOT, d) for d in job["dirs"].split()), 3 * 3600, job["part"])
        self.assertLessEqual(3 * len(jobs), 256)          # GitHub's limit for one matrix

    def test_every_listed_time_names_a_real_folder(self):
        for folder in nightly.SECONDS_PER_CODE:
            self.assertTrue((ROOT / folder).is_dir(), folder)

    def test_a_single_job_keeps_the_plain_names(self):
        job, = nightly.shards(ROOT, ["vendors/misumi/cb/cap-screw"])
        self.assertEqual((job["part"], job["suffix"]), ("", ""))


class Tool(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        copy_tools(self.root, ["nightly-plan", "check"], runtime=True)
        self.dirs = ["vendors/t/a/g", "vendors/t/b/g"]
        for d in self.dirs:
            write(self.root, d + "/generator.toml", '[entry]\nparse = "p:p"\ncheck = "c:c"\n')
            write(self.root, d + "/codes.txt", "A\n")
        write(self.root, nightly.WORKFLOW, "jobs:\n  check:\n  generated-files:\n  rebuild:\n")
        git(self.root, "init", "-b", "main")
        self.first = self.commit()

    def commit(self):
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "x")
        return git(self.root, "rev-parse", "HEAD").stdout.strip()

    def nightly(self, sha, conclusion="success"):
        write(self.root, "runs.json", json.dumps({"workflow_runs": [run(1, "2026-12-22", sha, conclusion)]}))
        return self.outputs("nightly", "--runs", "runs.json", "--run-number", "2", "--date", "2026-12-23T08:46:51Z")

    def outputs(self, *args):
        for name in ("output", "summary"):
            (self.root / name).unlink(missing_ok=True)
        result = run_tool(self.root, "nightly-plan", *args, GITHUB_OUTPUT=str(self.root / "output"),
                          GITHUB_STEP_SUMMARY=str(self.root / "summary"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        out = dict(line.split("=", 1) for line in (self.root / "output").read_text().splitlines())
        self.assertIn("## Spec check plan", (self.root / "summary").read_text())
        return {d for j in json.loads(out["shards"]) for d in j["dirs"].split()}, out["repeat"], result.stdout

    def due(self):
        return {d for d in self.dirs if nightly.due(d, TODAY)}

    def test_changes_since_the_last_pass_come_from_git(self):
        write(self.root, self.dirs[0] + "/codes.txt", "A\nB\n")
        self.commit()
        self.assertEqual(self.nightly(self.first)[:2], (self.due() | {self.dirs[0]}, "false"))

    def test_a_new_rebuild_step_re_checks_nothing_and_a_new_check_step_everything(self):
        write(self.root, nightly.WORKFLOW, "jobs:\n  check:\n  generated-files:\n  rebuild:\n    more\n")
        second = self.commit()
        self.assertEqual(self.nightly(self.first)[0], self.due())
        write(self.root, nightly.WORKFLOW, "jobs:\n  check:\n    more\n  generated-files:\n  rebuild:\n    more\n")
        self.commit()
        self.assertEqual(self.nightly(second)[0], set(self.dirs))

    def test_same_commit_after_a_pass_is_a_visible_skip(self):
        chosen, repeat, text = self.nightly(self.first)
        self.assertEqual((chosen, repeat), (self.due(), "true"))
        self.assertIn("::notice title=Skipped::Skipped: generated files and held part rebuild.", text)

    def test_same_commit_after_a_failure_and_an_unknown_commit_check_everything_here(self):
        self.assertEqual(self.nightly(self.first, "failure")[:2], (set(self.dirs), "false"))
        self.assertEqual(self.nightly("1" * 40)[:2], (set(self.dirs), "false"))

    def test_hand_run(self):
        self.assertEqual(self.outputs("hand")[:2], (set(self.dirs), "false"))
        self.assertEqual(self.outputs("hand", self.dirs[1])[0], {self.dirs[1]})
        for wrong in ("vendors/t/none/g", "../t/a/g", "vendors/t/a"):
            result = run_tool(self.root, "nightly-plan", "hand", wrong)
            self.assertEqual(result.returncode, 1)
            self.assertIn("::error::not a generator folder", result.stdout)


class Workflows(unittest.TestCase):
    def job(self, name):
        text = (ROOT / nightly.WORKFLOW).read_text()
        return re.search(rf"(?ms)^  {name}:\n(.*?)(?=^  [a-z-]+:\n|\Z)", text)[1]

    def test_the_matrix_and_the_skips_follow_the_plan(self):
        check = self.job("check")
        self.assertIn("if: needs.plan.outputs.shards != '[]'", check)
        self.assertIn("shard: ${{ fromJSON(needs.plan.outputs.shards) }}", check)
        self.assertIn("name: spec-checks-sc-${{ matrix.sc_ver }}${{ matrix.shard.suffix }}", check)
        for name in ("generated-files", "rebuild"):
            self.assertIn("    needs: plan\n    if: ${{ !cancelled() && needs.plan.outputs.repeat != 'true' }}", self.job(name))

    def test_only_pull_requests_cancel_an_older_privacy_run(self):
        text = (ROOT / ".github/workflows/privacy.yml").read_text()
        self.assertIn("group: privacy-${{ github.event_name == 'pull_request' && github.ref || github.run_id }}\n  cancel-in-progress: true", text)

    def test_table_check_cancels_the_older_run(self):
        text = (ROOT / ".github/workflows/table-check.yml").read_text()
        self.assertIn("group: table-check-${{ github.ref }}\n  cancel-in-progress: true", text)


if __name__ == "__main__":
    unittest.main()
