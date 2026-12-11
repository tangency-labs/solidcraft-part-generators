"""The library's listing in the SolidCraft parts index (tangency-labs/solidcraft-parts), for tools/release.

check(): is the index's listed release the newest published one, or is a pull request open that lists it?
open_pr(): open the pull request that moves the listing's `release` block to a just-published manifest.
Both talk to GitHub only through the gh and git commands; the pure helpers below carry the logic the tests cover."""
from __future__ import annotations
import json, os, re, subprocess, tempfile
from pathlib import Path

INDEX = "tangency-labs/solidcraft-parts"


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


def branch(lib: dict, tag: str) -> str:
    return f"{lib['library']}-{tag.lstrip('v')}"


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


def _gh(*args, check=True) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check).stdout


def _open_pr(index: str, head: str) -> str | None:
    out = _gh("pr", "list", "-R", index, "--state", "open", "--head", head, "--json", "url", "--jq", ".[0].url // empty")
    return out.strip() or None


def check(lib: dict, index: str = INDEX) -> int:
    raw = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github.raw", f"repos/{index}/contents/{listing_path(lib)}"],
                         capture_output=True, text=True)
    listed = json.loads(raw.stdout)["release"]["tag"] if raw.returncode == 0 else None
    tags = _gh("release", "list", "-R", lib["repo"], "--limit", "100", "--exclude-drafts", "--json", "tagName",
               "--jq", ".[].tagName").split()
    released = newest(tags)
    pr = _open_pr(index, branch(lib, released)) if released and not (listed and vtuple(listed) >= vtuple(released)) else None
    ok, msg = verdict(listed, released, pr)
    print(msg)
    return 0 if ok else 1


def open_pr(lib: dict, manifest: Path, index: str = INDEX) -> int:
    m = json.loads(manifest.read_text())
    tag = m["release"]["tag"]
    head = branch(lib, tag)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if os.environ.get("GITHUB_ACTIONS") and not token:
        print(f"index PR NOT opened: no token that can push to {index} (repository secret PARTS_INDEX_TOKEN is empty). "
              f"Run locally: tools/release --open-index-pr <the release's {manifest.name}>")
        return 1
    if (url := _open_pr(index, head)):
        print(f"index PR already open: {url}")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "index"
        _gh("repo", "clone", index, str(repo), "--", "--depth", "1", "-q")
        git = ["git", "-C", str(repo)]
        if token and os.environ.get("GITHUB_ACTIONS"):
            subprocess.run([*git, "remote", "set-url", "origin", f"https://x-access-token:{token}@github.com/{index}.git"], check=True)
        p = repo / listing_path(lib)
        old = json.loads(p.read_text())["release"]["tag"] if p.exists() else None
        text = with_release(p.read_text(), m["release"]) if p.exists() else json.dumps(m, indent=2, ensure_ascii=False) + "\n"
        if p.exists() and text == p.read_text():
            print(f"index: already lists {tag}")
            return 0
        p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        title = f"{lib['library']}: list release {tag}"
        body = (f"The manifest is the one release {tag} publishes ({manifest.name}): tag, asset, sha256, size and commit move from "
                f"{old or 'nothing'} to {tag}. Opened by tools/release --open-index-pr; the index's own CI checks the asset.\n")
        who = ["-c", f"user.name={os.environ.get('INDEX_GIT_NAME', 'github-actions[bot]')}",
               "-c", f"user.email={os.environ.get('INDEX_GIT_EMAIL', '41898282+github-actions[bot]@users.noreply.github.com')}"]
        subprocess.run([*git, "checkout", "-q", "-b", head], check=True)
        subprocess.run([*git, "add", listing_path(lib)], check=True)
        subprocess.run([*git, *who, "commit", "-q", "-F", "-"], input=f"{title}\n\n{body}", text=True, check=True)
        subprocess.run([*git, "push", "-q", "origin", f"HEAD:{head}"], check=True)
        url = _gh("pr", "create", "-R", index, "--base", "main", "--head", head, "--title", title, "--body", body).strip()
    print(f"index PR: {url}")
    return 0
