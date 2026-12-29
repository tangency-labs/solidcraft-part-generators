"""The library's listing in the SolidCraft parts index (tangency-labs/solidcraft-parts), for tools/release.

check(): is the index's listed release the newest published one, or does the open listing pull request list it?
open_pr(): move the listing's `release` block to a just-published manifest. There is at most ONE open listing pull
request: when one is open (whatever its branch is called), its branch gets a new commit and the pull request keeps its
number, so the maintainer's review carries over; only when none is open is a new one opened, on branch <library>-listing.
A listing that tracks the latest release ("release": {"track": "latest"}) needs no pull request: the index's Resolve
workflow pins each new release within the hour (releases.json on the index's `resolved` branch). Then check() looks at
that pin, and open_pr() does nothing.
Public files are read over HTTPS without a token; gh and git are used only to find releases and open the pull request.
The pure helpers below carry the logic the tests cover."""
from __future__ import annotations
import datetime, json, os, re, subprocess, tempfile, urllib.error, urllib.request
from pathlib import Path

INDEX = "tangency-labs/solidcraft-parts"
# How long the index's hourly resolver may take to pin a new release before the check calls the index behind.
RESOLVE_GRACE_HOURS = 3


def vtuple(tag: str) -> tuple:
    """v0.4.3 -> (0, 4, 3); anything that is not v<digits>.<digits>... sorts first."""
    m = re.fullmatch(r"v?(\d+(?:\.\d+)*)", tag.strip())
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def newest(tags) -> str | None:
    tags = [t for t in tags if vtuple(t)]
    return max(tags, key=vtuple) if tags else None


def with_release(text: str, release: dict) -> str:
    """The listing file with only its `release` block replaced, every other key and the key order kept."""
    doc = json.loads(text)
    doc["release"] = release
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def accepted(release: dict, schema: str | None) -> dict:
    """The `release` block without the optional keys the index's own schema (its text) does not know: its pinned form allows no
    other key, so a card picture (`artwork`) sent before the index has that field makes the whole listing invalid."""
    if not schema:
        return release
    rel = json.loads(schema).get("properties", {}).get("release", {})
    forms = [f["properties"] for f in rel.get("oneOf", [rel]) if "tag" in f.get("required", []) and f.get("properties")]
    return {k: v for k, v in release.items() if any(k in f for f in forms)} if forms else release


def branch(lib: dict) -> str:
    """The branch a NEW listing pull request is opened on. An open one is updated in place, whatever its branch."""
    return f"{lib['library']}-listing"


def listing_path(lib: dict) -> str:
    return f"libraries/{lib['publisher']}/{lib['library']}.json"


def verdict(listed: str | None, released: str | None, pr_url: str | None) -> tuple[bool, str]:
    """(ok, message) for the index check."""
    if released is None:
        return True, "index: no published release yet"
    if listed and vtuple(listed) >= vtuple(released):
        return True, f"index: lists {listed}, the newest release"
    if pr_url:
        return True, f"index: lists {listed or 'nothing'}; {released} is in {pr_url}"
    return False, (f"index BEHIND: the parts index lists {listed or 'nothing'} but {released} is released and no pull request "
                   f"lists it. Run: tools/release --open-index-pr <the release's manifest .json>")


def tracks(listing: dict | None) -> bool:
    return bool(listing) and isinstance(listing.get("release"), dict) and listing["release"].get("track") == "latest"


def tracking_verdict(pinned: str | None, released: str | None, age_hours: float | None) -> tuple[bool, str]:
    """(ok, message) for a listing that tracks the latest release: the resolver's pin, against the newest release."""
    if released is None:
        return True, "index: tracks the latest release; nothing is released yet"
    if pinned and vtuple(pinned) >= vtuple(released):
        return True, f"index: tracks the latest release; pinned at {pinned}, the newest release"
    if age_hours is not None and age_hours < RESOLVE_GRACE_HOURS:
        return True, (f"index: tracks the latest release; {released} is {age_hours:.1f} h old and the hourly resolver has "
                      f"not pinned it yet (pinned: {pinned or 'nothing'})")
    return False, (f"index BEHIND: the index tracks the latest release but still pins {pinned or 'nothing'}, and {released} "
                   f"has been out for {age_hours if age_hours is None else round(age_hours, 1)} h: its resolver refused it. "
                   f"See the open issues in {INDEX}.")


def _raw(index: str, ref: str, path: str) -> str | None:
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{index}/{ref}/{path}", timeout=60) as r:
            return r.read().decode("utf-8")
    except (urllib.error.URLError, OSError):
        return None


def listing(lib: dict, index: str = INDEX) -> dict | None:
    text = _raw(index, "main", listing_path(lib))
    return json.loads(text) if text else None


def resolved_pin(lib: dict, index: str = INDEX) -> str | None:
    text = _raw(index, "resolved", "releases.json")
    pins = json.loads(text).get("libraries", {}) if text and text.strip() else {}
    return (pins.get(f"{lib['publisher']}.{lib['library']}") or {}).get("tag")


def _gh(*args, check=True) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check).stdout


def pinned_tag(text: str | None) -> str | None:
    """The pinned release tag of a listing file's text, or None (no file, or a listing that tracks the latest release)."""
    if not text:
        return None
    rel = json.loads(text).get("release")
    return rel.get("tag") if isinstance(rel, dict) and "tag" in rel else None


def pick_listing_pr(prs: list[dict], path: str, pinned_at) -> dict | None:
    """The open listing pull request: among open pull requests that change `path` and nothing else, the oldest whose branch
    pins a release (pinned_at(head branch) -> tag or None). A pull request that also changes the index itself (its schema,
    checks or workflows) needs a decision of its own, so a version is never pushed onto it."""
    for pr in sorted(prs, key=lambda p: p["number"]):
        if {f["path"] for f in pr.get("files", [])} == {path} and pinned_at(pr["headRefName"]):
            return pr
    return None


def _listing_pr(lib: dict, index: str) -> tuple[dict | None, str | None]:
    """(pull request, the tag its branch pins) for the open listing pull request, or (None, None)."""
    prs = json.loads(_gh("pr", "list", "-R", index, "--state", "open", "--limit", "100",
                         "--json", "number,url,headRefName,files") or "[]")
    path = listing_path(lib)
    pins = {}
    def pinned_at(ref):
        if ref not in pins:
            pins[ref] = pinned_tag(_raw(index, ref, path))
        return pins[ref]
    pr = pick_listing_pr(prs, path, pinned_at)
    return (pr, pins[pr["headRefName"]]) if pr else (None, None)


def check(lib: dict, index: str = INDEX) -> int:
    doc = listing(lib, index)
    rows = json.loads(_gh("release", "list", "-R", lib["repo"], "--limit", "100", "--exclude-drafts", "--exclude-pre-releases",
                          "--json", "tagName,publishedAt") or "[]")
    released = newest([r["tagName"] for r in rows])
    if tracks(doc):
        when = next((r["publishedAt"] for r in rows if r["tagName"] == released), None)
        age = None
        if when:
            t = datetime.datetime.fromisoformat(when.replace("Z", "+00:00"))
            age = (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 3600
        ok, msg = tracking_verdict(resolved_pin(lib, index), released, age)
        print(msg)
        return 0 if ok else 1
    listed = doc["release"]["tag"] if doc else None
    pr_url = None
    if released and not (listed and vtuple(listed) >= vtuple(released)):
        pr, pr_tag = _listing_pr(lib, index)
        pr_url = pr["url"] if pr and vtuple(pr_tag) >= vtuple(released) else None
    ok, msg = verdict(listed, released, pr_url)
    print(msg)
    return 0 if ok else 1


def open_pr(lib: dict, manifest: Path, index: str = INDEX) -> int:
    m = json.loads(manifest.read_text())
    tag = m["release"]["tag"]
    if tracks(listing(lib, index)):
        print(f"index: tracks the latest release, so no pull request is needed; its resolver pins {tag} within the hour")
        return 0
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if os.environ.get("GITHUB_ACTIONS") and not token:
        print(f"index PR NOT opened: no token that can push to {index} (repository secret PARTS_INDEX_TOKEN is empty). "
              f"Run locally: tools/release --open-index-pr <the release's {manifest.name}>")
        return 1
    pr, pr_tag = _listing_pr(lib, index)
    if pr and vtuple(pr_tag) >= vtuple(tag):
        print(f"index PR already lists {pr_tag}: {pr['url']}")
        return 0
    head = pr["headRefName"] if pr else branch(lib)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "index"
        _gh("repo", "clone", index, str(repo), "--", "--depth", "1", "-q", *(["--branch", head] if pr else []))
        git = ["git", "-C", str(repo)]
        if token and os.environ.get("GITHUB_ACTIONS"):
            subprocess.run([*git, "remote", "set-url", "origin", f"https://x-access-token:{token}@github.com/{index}.git"], check=True)
        p = repo / listing_path(lib)
        old = json.loads(p.read_text())["release"]["tag"] if p.exists() else None
        schema = repo / "schema" / "library.schema.json"
        m["release"] = accepted(m["release"], schema.read_text() if schema.is_file() else None)
        text = with_release(p.read_text(), m["release"]) if p.exists() else json.dumps(m, indent=2, ensure_ascii=False) + "\n"
        if p.exists() and text == p.read_text():
            print(f"index: already lists {tag}")
            return 0
        p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        main_tag = (listing(lib, index) or {}).get("release", {}).get("tag")
        title = f"{lib['library']}: list release {tag}"
        body = (f"The manifest is the one release {tag} publishes ({manifest.name}): tag, asset, sha256, size and commit move from "
                f"{main_tag or 'nothing'} to {tag}. This is the library's one listing pull request: tools/release --open-index-pr "
                f"updates it in place for each release; the index's own CI checks the asset.\n")
        who = ["-c", f"user.name={os.environ.get('INDEX_GIT_NAME', 'github-actions[bot]')}",
               "-c", f"user.email={os.environ.get('INDEX_GIT_EMAIL', '41898282+github-actions[bot]@users.noreply.github.com')}"]
        if not pr:
            subprocess.run([*git, "checkout", "-q", "-b", head], check=True)
        subprocess.run([*git, "add", listing_path(lib)], check=True)
        msg = f"{lib['library']}: pin {tag}\n\nThe manifest release {tag} publishes ({manifest.name}); was {old or 'nothing'}.\n"
        subprocess.run([*git, *who, "commit", "-q", "-F", "-"], input=msg, text=True, check=True)
        subprocess.run([*git, "push", "-q", "origin", f"HEAD:{head}"], check=True)
        if pr:
            _gh("pr", "edit", str(pr["number"]), "-R", index, "--title", title, "--body", body)
            url = pr["url"]
        else:
            url = _gh("pr", "create", "-R", index, "--base", "main", "--head", head, "--title", title, "--body", body).strip()
    print(f"index PR: {url}")
    return 0
