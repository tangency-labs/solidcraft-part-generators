"""Find generators (vendors/<vendor>/<series>/<generator>/generator.toml), match ordering codes against their [declares], and
call their entry points. The folder path is the id: vendors/hiwin/mg/rail-set is hiwin.mg.rail-set."""
from __future__ import annotations
import importlib, re, sys, shlex
from dataclasses import dataclass, field
from pathlib import Path

from runtime.filecache import read_toml, signature
from functools import lru_cache
from copy import deepcopy

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

@dataclass
class CodeLine:
    code: str
    valid: bool
    opts: dict = field(default_factory=dict)
    note: str = ""

    @property
    def name(self) -> str:       # file name of its check result
        from runtime.sc import slug
        return slug(self.code) + "".join(f"-{k}" for k, v in sorted(self.opts.items()) if v is True)

class Generator:
    def __init__(self, path: Path):
        self.dir = Path(path)
        self.manifest = read_toml(self.dir / "generator.toml")
        self.id = self.manifest["id"]
        self.pkg = ".".join(self.dir.relative_to(ROOT).parts) + ".src"

    def __repr__(self):
        return f"Generator({self.id})"

    def module(self, name: str):
        return importlib.import_module(f"{self.pkg}.{name}")

    def entry(self, key: str):
        mod, fn = self.manifest["entry"][key].split(":")
        return getattr(self.module(mod), fn)

    def parse(self, code: str, **opts):
        """The checker's own reading of `code` (entry `parse`): the part the spec check expects. Nothing is built. Raises
        ValueError for a code the generator does not model."""
        return self.entry("parse")(code, **opts)

    def insert(self, code: str, out_dir, name=None, step=None):
        """Build `code` the way a user gets it: SolidCraft's generator.insert of the package (runtime/model.py)."""
        from runtime import model
        return model.insert(self, code, out_dir, name, step)

    def check(self, part, sc_path, out_dir):
        return self.entry("check")(part, sc_path, out_dir)

    def matches(self, code: str) -> list[dict]:
        out = []
        for m in self.manifest.get("declares", {}).get("matches", []):
            flags = re.I if "i" in m.get("flags", "") else 0
            if re.search(m["pattern"], code.strip(), flags):
                out.append(m)
        return out

    def codes(self) -> list[CodeLine]:
        """codes.txt: `CODE [option ...]  # note` is a valid code to build and check; `!CODE  # why` must be rejected."""
        return deepcopy(_codes(signature(self.dir / "codes.txt")))


@lru_cache(maxsize=256)
def _codes(key):
    lines = []
    for raw in key[0].read_text().splitlines():
        # A hash inside a code is a numbered screw size (S2024 p.10).
        # Comments start at the beginning of a line or after whitespace.
        comment = re.search(r"(?:^|\s)#", raw)
        body = raw[:comment.start()] if comment else raw
        note = raw[comment.end():] if comment else ""
        body = body.strip()
        if not body:
            continue
        valid = not body.startswith("!")
        parts = shlex.split(body.lstrip("!"))
        lines.append(CodeLine(parts[0], valid, {o: True for o in parts[1:]}, note.strip()))
    return lines

def generators() -> list[Generator]:
    return [Generator(p.parent) for p in sorted(ROOT.glob("vendors/*/*/*/generator.toml"))]

def find(code: str) -> Generator:
    hits = [g for g in generators() if g.matches(code)]
    if not hits:
        raise ValueError(f"no generator declares a pattern that matches {code!r}")
    if len(hits) > 1:
        raise ValueError(f"{code!r} is claimed by several generators: {', '.join(g.id for g in hits)}")
    return hits[0]
