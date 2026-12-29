"""Release summaries from committed catalog files, without builds or author metadata."""
import re
import shlex
import subprocess
import tomllib

from . import release_packs


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout


def valid_codes(text):
    """Count distinct code and option combinations using codes.txt comment rules."""
    codes = set()
    for raw in text.splitlines():
        comment = re.search(r"(?:^|\s)#", raw)
        body = (raw[:comment.start()] if comment else raw).strip()
        if body and not body.startswith("!"):
            code, *options = shlex.split(body)
            codes.add((code, tuple(sorted(set(options)))))
    return codes


def snapshot(root, ref):
    paths = git(root, "ls-tree", "-r", "--name-only", ref).splitlines()
    generators = {}
    for path in paths:
        if not re.fullmatch(r"vendors/[^/]+/[^/]+/[^/]+/generator.toml", path):
            continue
        folder = path.rsplit("/", 1)[0]
        manifest = tomllib.loads(git(root, "show", f"{ref}:{path}"))
        packages, minimum = set(), set()
        for package in paths:
            if re.fullmatch(re.escape(folder) + r"/parametric/[^/]+/generator.toml", package):
                design = tomllib.loads(git(root, "show", f"{ref}:{package}"))
                packages.add(design["id"])
                minimum.add(design.get("min_solidcraft"))
        generators[manifest["id"]] = (manifest["version"],
            valid_codes(git(root, "show", f"{ref}:{folder}/codes.txt")), packages,
            max((v for v in minimum if v), key=lambda v: tuple(map(int, v.split("."))), default=None))
    return generators


def render(root, target):
    # Resolve first so a missing target cannot be mistaken for a first release.
    commit = git(root, "rev-parse", "--verify", f"{target}^{{commit}}").strip()
    tags = git(root, "tag", "--list").splitlines()
    tags = [t for t in tags if re.fullmatch(r"v\d+\.\d+\.\d+", t) and t != target]
    previous = None
    if tags:
        args = [arg for tag in tags for arg in ("--match", tag)]
        result = subprocess.run(["git", "-C", str(root), "describe", "--tags", "--abbrev=0",
                                 *args, commit], capture_output=True, text=True)
        if result.returncode == 0:
            previous = result.stdout.strip()
        elif result.returncode != 128:
            result.check_returncode()
    old = snapshot(root, previous) if previous else {}
    new = snapshot(root, commit)
    lines = [f"# Release {target}", ""]
    # What changed for users, written by hand and reviewed in the release pull request; read from the
    # tagged commit, never the working tree.
    summary = subprocess.run(["git", "-C", str(root), "show", f"{commit}:release-notes/{target}.md"],
                             capture_output=True, text=True)
    if summary.returncode == 0 and summary.stdout.strip():
        lines += ["## What changed", "", summary.stdout.strip(), ""]
    # The files, from the tagged commit too.
    shown = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{release_packs.FILE}"], capture_output=True, text=True)
    if shown.returncode == 0:
        lines += ["## Ready-made parts", "", "One .sc and one STEP file per tested code, in the same release:", ""]
        lines += [f"- `{release_packs.asset(p, target.removeprefix('v'))}`: {p['name']}" for p in release_packs.parse(shown.stdout)]
        lines += [""]
    if len(lines) > 2:
        lines += ["## Generators", ""]
    lines += [f"Compared with {previous}." if previous else "First release; all generators are listed.", ""]
    unchanged = 0
    empty = ("none", set(), set(), None)
    for gid in sorted(old.keys() | new.keys()):
        before, after = old.get(gid, empty), new.get(gid, empty)
        if before == after:
            unchanged += 1
            continue
        status = " (new generator)" if gid not in old else " (removed generator)" if gid not in new else ""
        lines.append(f"- {gid}{status}: version {before[0]} to {after[0]}; "
                     f"valid codes added: {len(after[1] - before[1])}; removed: {len(before[1] - after[1])}.")
        if gid in new and after[3] != before[3]:
            lines.append(f"  Needs SolidCraft {after[3]} or newer." if after[3]
                         else "  No longer needs a minimum SolidCraft release.")
        for label, packages in (("New packages", after[2] - before[2]),
                                ("Removed packages", before[2] - after[2])):
            if packages:
                lines.append(f"  {label}: {', '.join(sorted(packages))}.")
    lines += ["", f"Unchanged generators: {unchanged}."]
    return "\n".join(lines) + "\n"
