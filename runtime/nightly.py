"""Which generators the nightly spec check (`generator.yml`) runs, and how they are split into jobs. `tools/nightly-plan` is its command.

Every night checks
  - the generators that changed since the last nightly that passed, and those whose spec check runs shared code that changed, and
  - the next slice of all the others: each generator has one fixed day out of ROTATION_DAYS, taken from its folder name and the date, so
    nothing is stored, and a new generator never moves another one to a different day.
A night that failed, was canceled or never started leaves its slice to the next one: the slices of every day since the last pass are due.
Without an earlier pass, or when the changes since then cannot be read, every generator is checked.

Each selected set is split into jobs of about JOB_SECONDS, from the number of codes in codes.txt and the measured time per code."""
from __future__ import annotations
import ast, hashlib, re, tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

ROTATION_DAYS = 7
JOB_SECONDS = 2 * 3600          # planned length of one job: a third of the 6-hour limit, so an estimate may be off by a factor of 2 or more
WORKFLOW = ".github/workflows/generator.yml"
SPEC_CHECK = "tools/check"
FOLDER = re.compile(r"vendors/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+")

# Seconds per line of codes.txt on the CI runner, on the slowest SolidCraft release, rounded up (nightly of 2026-12-23). The longest match
# counts: a generator folder, a vendor, or DEFAULT_SECONDS. The log of a spec check job has a time on every line: raise a number here when
# a job takes much longer than JOB_SECONDS.
DEFAULT_SECONDS = 2
SECONDS_PER_CODE = {
    "vendors/hiwin": 8,
    "vendors/hiwin/ag/guideway": 30,
    "vendors/hiwin/eg/guideway": 30,
    "vendors/hiwin/hg/guideway": 24,
    "vendors/hiwin/qe/guideway": 12,
    "vendors/misumi/hfs/extrusion": 4,
}
SETUP_SECONDS = 15              # per generator: building its designs

# Files of a generator folder that the spec check does not read (those that need no version bump: tools/versions).
NOT_CHECKED = ("checks/", "shots/", "PROVENANCE.md", "review.toml", "README.md", "preview.png")


@dataclass
class Night:
    """An earlier nightly run."""
    number: int
    day: date
    sha: str
    passed: bool
    result: str                 # GitHub's conclusion, or its status while the run has none
    url: str = ""


@dataclass
class Plan:
    chosen: dict[str, str]                              # generator folder -> why it is checked
    others: dict[str, date] = field(default_factory=dict)   # generator folder -> the next day it is due
    base: Night | None = None                           # the last nightly that passed
    repeat: bool = False                                # that nightly passed on this very commit, and none has failed since
    notes: list[str] = field(default_factory=list)


def generator_dirs(root: Path) -> list[str]:
    return sorted(p.parent.relative_to(root).as_posix() for p in root.glob("vendors/*/*/*/generator.toml"))


def day_of(stamp: str) -> date:
    """The UTC day of GitHub's `2026-12-23T02:17:00Z`, or of a plain `2026-12-23`."""
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).date()


def earlier_nights(runs: list[dict], number: int) -> list[Night]:
    """The nightlies before run `number`, newest first, from GitHub's list of workflow runs. Only `success` is a pass: a failed, canceled,
    timed-out or unfinished run is not. Hand runs are left out, since they may cover a few generators only."""
    nights = [Night(r["run_number"], day_of(r["created_at"]), r["head_sha"],
                    r.get("status") == "completed" and r.get("conclusion") == "success",
                    r.get("conclusion") or r.get("status") or "unknown", r.get("html_url", ""))
              for r in runs if r.get("event", "schedule") == "schedule" and r["run_number"] < number]
    return sorted(nights, key=lambda n: -n.number)


def last_pass(nights: list[Night]) -> tuple[Night | None, list[Night]]:
    """The newest nightly that passed and the ones after it, which did not."""
    for i, night in enumerate(nights):
        if night.passed:
            return night, nights[:i]
    return None, nights


# ---- the rotation

def slice_of(folder: str) -> int:
    """The generator's fixed place in the rotation, 0 to ROTATION_DAYS - 1."""
    return int.from_bytes(hashlib.sha256(folder.encode()).digest()[:8], "big") % ROTATION_DAYS


def due(folder: str, day: date) -> bool:
    return day.toordinal() % ROTATION_DAYS == slice_of(folder)


def next_turn(folder: str, day: date) -> date:
    """The first day after `day` on which the generator is due."""
    return next(d for d in (day + timedelta(n) for n in range(1, ROTATION_DAYS + 1)) if due(folder, d))


def days_due(today: date, base: Night, missed: list[Night]) -> list[date]:
    """Today, every day since the last pass, and the days of the nights that did not pass. ROTATION_DAYS of them cover everything."""
    days = {today} | {n.day for n in missed}
    days |= {today - timedelta(n) for n in range(min(max((today - base.day).days, 0), ROTATION_DAYS))}
    return sorted(days, reverse=True)


# ---- what changed

def _imports(source: str, package: list[str]):
    """The dotted names a Python file imports anywhere in it, as lists of parts; `from a import b` gives a and a.b."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")
        elif isinstance(node, ast.ImportFrom):
            base = package[:len(package) - node.level + 1] if node.level else []
            base = base + (node.module.split(".") if node.module else [])
            yield base
            for alias in node.names:
                yield base + [alias.name]


class CheckCode:
    """The repository files whose code runs when tools/check checks a generator: tools/check, the modules named in the generator's [entry],
    and everything they import. Read from the import statements, so a change to a proof page or to the release tool re-checks nothing."""

    def __init__(self, root: Path):
        self.root = root
        self._direct: dict[str, set[str]] = {}

    def _files(self, parts: list[str]):
        for n in range(1, len(parts) + 1):
            path = "/".join(parts[:n])
            for rel in (path + ".py", path + "/__init__.py"):
                if (self.root / rel).is_file():
                    yield rel

    def direct(self, rel: str) -> set[str]:
        if rel not in self._direct:
            try:
                names = list(_imports((self.root / rel).read_text(), rel.split("/")[:-1]))
            except SyntaxError:             # the "Python compiles" step reports it
                names = []
            self._direct[rel] = {f for parts in names for f in self._files(parts)}
        return self._direct[rel]

    def of(self, folder: str) -> set[str]:
        entry = tomllib.loads((self.root / folder / "generator.toml").read_text()).get("entry", {})
        modules = [str(entry[key]).split(":")[0] for key in ("parse", "check") if key in entry]
        todo = [SPEC_CHECK] + [f for m in modules for f in self._files([*folder.split("/"), "src", *m.split(".")])]
        seen: set[str] = set()
        while todo:
            rel = todo.pop()
            if rel not in seen and (self.root / rel).is_file():
                seen.add(rel)
                todo.extend(self.direct(rel))
        return seen


def spec_check_part(workflow: str) -> str:
    """The workflow up to the jobs that do not run the spec check: its versions, runner and steps. A new held-part rebuild step further
    down changes no spec check."""
    return workflow.split("\n  generated-files:\n", 1)[0]


def changed_generators(root: Path, dirs: list[str], paths: list[str], workflow_changed: bool) -> dict[str, str]:
    """Generator folder -> reason, for every generator whose spec check can come out differently after a change to `paths`.
    `workflow_changed`: the spec-check part of generator.yml differs."""
    if workflow_changed:
        return {d: f"the spec check in {WORKFLOW} changed" for d in dirs}
    out: dict[str, str] = {}
    code = CheckCode(root)
    shared = {p for p in paths if not p.startswith("vendors/")}
    for d in dirs:
        own = [p for p in paths if p.startswith(d + "/") and not p[len(d) + 1:].startswith(NOT_CHECKED)]
        # a file shared by a series (vendors/<vendor>/<series>/<file>) re-checks every generator of that series
        series = [p for p in paths if p.rsplit("/", 1)[0] == d.rsplit("/", 1)[0]]
        if own:
            out[d] = "changed"
        elif series:
            out[d] = f"{series[0]} changed"
        elif used := sorted(shared & code.of(d)):
            out[d] = f"{used[0]} changed, which its spec check runs"
    return out


# ---- the plan

def plan_night(root: Path, runs: list[dict], number: int, today: date, head: str, diff) -> Plan:
    """The plan of nightly run `number` on commit `head`. `diff(sha)` gives (changed paths, spec-check part of the workflow changed) between
    `sha` and `head`, or None when `sha` cannot be compared."""
    dirs = generator_dirs(root)
    base, missed = last_pass(earlier_nights(runs, number))
    if base is None:
        return Plan({d: "no earlier nightly has passed" for d in dirs}, notes=["No earlier nightly has passed, so every generator is checked."])
    if head == base.sha:
        changes = ([], False)
    else:
        changes = diff(base.sha)
    if changes is None:
        return Plan({d: "the changes since the last pass are unknown" for d in dirs}, base=base,
                    notes=[f"Commit {base.sha[:9]} of the last passing nightly cannot be compared with this one, so every generator is checked."])
    chosen = changed_generators(root, dirs, *changes)
    for day in days_due(today, base, missed):
        for d in dirs:
            if d not in chosen and due(d, day):
                chosen[d] = "its turn in the rotation" if day == today else f"its turn on {day}, when no nightly passed"
    plan = Plan(chosen, {d: next_turn(d, today) for d in dirs if d not in chosen}, base, repeat=head == base.sha and not missed)
    if missed:
        plan.notes.append(f"{len(missed)} nightly run(s) since the last pass did not pass (latest: {missed[0].result}), so what they were to "
                          "check is checked now and no job is skipped.")
    return plan


def plan_hand(root: Path, wanted: list[str]) -> Plan:
    """A hand run: the named generator folders, or every one. Raises ValueError for anything that is not a generator folder."""
    dirs = generator_dirs(root)
    if not wanted:
        return Plan({d: "hand run of every generator" for d in dirs})
    for d in wanted:
        if not FOLDER.fullmatch(d) or d not in dirs:
            raise ValueError(f"not a generator folder: {d}")
    return Plan({d: "named in a hand run" for d in sorted(set(wanted))}, notes=["Hand run: only the named generators are checked."])


# ---- the jobs

def seconds(root: Path, folder: str) -> float:
    """The estimated time of the generator's spec check on one SolidCraft release."""
    codes = root / folder / "codes.txt"
    lines = codes.read_text().splitlines() if codes.is_file() else []
    count = sum(1 for line in lines if line.strip() and not line.lstrip().startswith("#"))
    known = [k for k in SECONDS_PER_CODE if (folder + "/").startswith(k + "/")]
    return SETUP_SECONDS + count * (SECONDS_PER_CODE[max(known, key=len)] if known else DEFAULT_SECONDS)


def split(costs: dict[str, float], limit: float = JOB_SECONDS) -> list[list[str]]:
    """The generators in as few evenly filled jobs as keep every job within `limit`; one that is longer by itself gets its own job."""
    if not costs:
        return []
    order = sorted(costs, key=lambda d: (-costs[d], d))
    limit = max(limit, costs[order[0]])
    count = max(1, int(-(-sum(costs.values()) // limit)))
    while True:
        jobs: list[list[str]] = [[] for _ in range(count)]
        load = [0.0] * count
        for d in order:             # the longest first, each into the emptiest job
            n = load.index(min(load))
            jobs[n].append(d)
            load[n] += costs[d]
        if max(load) <= limit:
            return [sorted(j) for j in jobs]
        count += 1


def shards(root: Path, folders) -> list[dict[str, str]]:
    """The matrix entries of generator.yml. A single job has no part number, so a hand run of one family keeps the plain artifact name."""
    jobs = split({d: seconds(root, d) for d in folders})
    if len(jobs) == 1:
        return [{"part": "", "suffix": "", "dirs": " ".join(jobs[0])}]
    return [{"part": f", part {n} of {len(jobs)}", "suffix": f"-part{n}", "dirs": " ".join(j)} for n, j in enumerate(jobs, 1)]


# ---- the report

def skipped_jobs(plan: Plan) -> list[str]:
    """One line for each job that does not run, with its reason."""
    out = []
    if not plan.chosen:
        out.append("Skipped: spec check. No generator changed since the last nightly that passed, and none is due in the rotation today.")
    if plan.repeat:
        out.append(f"Skipped: generated files and held part rebuild. They passed on this same commit ({plan.base.sha[:9]}) in the nightly of "
                   f"{plan.base.day} (run {plan.base.number}), and `main` has not moved since.")
    return out


def report(plan: Plan, jobs: list[dict[str, str]]) -> str:
    """The job summary: what runs and why, and by name what does not."""
    total = len(plan.chosen) + len(plan.others)
    lines = ["## Spec check plan", "", f"{len(plan.chosen)} of {total} generators are checked in this run, in {len(jobs)} job(s) for each "
             "SolidCraft release."]
    if plan.base:
        where = f"[run {plan.base.number}]({plan.base.url})" if plan.base.url else f"run {plan.base.number}"
        lines.append(f"Last nightly that passed: {plan.base.day}, {where}, commit {plan.base.sha[:9]}.")
    lines += plan.notes
    for line in skipped_jobs(plan):
        lines += ["", f"**{line}**"]
    if plan.chosen:
        lines += ["", "### Checked", "", "| Generator | Why |", "| --- | --- |"]
        lines += [f"| {d} | {why} |" for d, why in sorted(plan.chosen.items())]
    if plan.others:
        lines += ["", "### Not checked in this run", "",
                  "No change since the last nightly that passed. This run says nothing about them; each one is checked again on the day shown.", "",
                  "| Generator | Next check |", "| --- | --- |"]
        lines += [f"| {d} | {day} |" for d, day in sorted(plan.others.items())]
    return "\n".join(lines) + "\n"
