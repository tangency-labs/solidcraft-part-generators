"""Helpers for the tool tests: a temporary repository holding copies of the tools under test, so that a tool's ROOT (the parent of
tools/) is the temporary folder. No SolidCraft needed."""
import os, shutil, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@users.noreply.github.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@users.noreply.github.com",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def env(**extra):
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update(GIT_ENV)
    e["SC_PARTS_PRIVATE_WORDS"] = os.devnull       # never read a maintainer's own words
    e.update(extra)
    return e


def git(root, *args, check=True, **extra):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=check, env=env(**extra))


def copy_tools(root, tools=(), runtime=False, schema=False):
    root = Path(root)
    (root / "tools").mkdir(parents=True, exist_ok=True)
    for t in tools:
        shutil.copy2(REPO / "tools" / t, root / "tools" / t)
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    if runtime:
        shutil.copytree(REPO / "runtime", root / "runtime", ignore=ign, dirs_exist_ok=True)
    if schema:
        shutil.copytree(REPO / "schema", root / "schema", dirs_exist_ok=True)


def run_tool(root, name, *args, **extra):
    return subprocess.run([sys.executable, str(Path(root) / "tools" / name), *args], capture_output=True, text=True,
                          cwd=str(root), env=env(**extra))


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p
