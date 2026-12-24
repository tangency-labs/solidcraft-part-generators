"""Build and check the parts of a release (tools/release), several at a time.

Each part is built in a folder of its own: the measuring step writes files with fixed names, and two parts must never share them.
The generator's models are built once, before the workers start, so that no two workers write the same model file."""
from __future__ import annotations
import contextlib, io, multiprocessing, shutil, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from . import model, sc

_g = None            # the generator the workers build, set before they are forked
_codes: list = []


def _pack(i: int, gdir: str, work: str) -> tuple[bool, str]:
    """Build, check and copy code number i. -> (True, its PACK line) or (False, why it is refused)."""
    g, c = _g, _codes[i]
    opts = sorted(k for k, v in c.opts.items() if v is True)
    fname = sc.slug(c.code) + "".join(f" ({o})" for o in opts)
    with tempfile.TemporaryDirectory(dir=work) as d:
        own = Path(d)
        try:
            part = g.parse(c.code, **c.opts)
            step = own / (c.name + ".step")
            path, _ = g.insert(c.code, own, c.name, step)
            body = model.first_body(path, own)
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                ok = model.spec_check(g, part, path, own, body, c.code).print()
        except (ValueError, SystemExit, model.ModelError) as ex:
            return False, f"{g.id} {c.code}: {ex}"
        last = buf.getvalue().strip().splitlines()[-1] if buf.getvalue().strip() else ""
        if not ok:
            return False, f"{g.id} {c.code}: spec check fails on the built design ({last})"
        shutil.copyfile(path, Path(gdir) / (fname + ".sc"))
        shutil.copyfile(step, Path(gdir) / (fname + ".step"))
    return True, f"PACK  {c.code} {' '.join(opts)}  {last}"


def pack(g, gdir: Path, work: Path, jobs: int):
    """Yield (ok, line) for every valid code of the generator, in the order of codes.txt."""
    global _g, _codes
    _g, _codes = g, [c for c in g.codes() if c.valid]
    if not _codes:
        return
    work.mkdir(parents=True, exist_ok=True)
    try:
        for manifest in sorted(g.dir.glob("parametric/*/generator.toml")):
            model.build_design(manifest.parent)
    except (ValueError, OSError, model.ModelError) as ex:
        yield from ((False, f"{g.id} {c.code}: {ex}") for c in _codes)
        return
    n = len(_codes)
    # A worker that dies raises BrokenProcessPool here: the release stops instead of leaving a part out.
    with ProcessPoolExecutor(min(jobs, n), mp_context=multiprocessing.get_context("fork")) as pool:
        yield from pool.map(_pack, range(n), [str(gdir)] * n, [str(work)] * n)
