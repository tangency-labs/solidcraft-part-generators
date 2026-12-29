"""Build and check the parts of a release (tools/release), several at a time.

Each part is built in a folder of its own: the measuring step writes files with fixed names, and two parts must never share them.
The generator's models are built once, before the workers start, so that no two workers write the same model file."""
from __future__ import annotations
import contextlib, io, multiprocessing, shutil, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from . import design_picture, model, sc

_g = None            # the generator the workers build, set before they are forked
_codes: list = []


def part_name(c) -> str:
    """The file name of a code in the release, without its ending: the code, then the options it was ordered with."""
    return sc.slug(c.code) + "".join(f" ({o})" for o in sorted(k for k, v in c.opts.items() if v is True))


def _pack(i: int, gdir: str, work: str) -> tuple[bool, str, str | None]:
    """Build, check and copy code number i. -> (True, its PACK line, the design that made it) or (False, why it is refused, None)."""
    g, c = _g, _codes[i]
    opts = sorted(k for k, v in c.opts.items() if v is True)
    fname = part_name(c)
    with tempfile.TemporaryDirectory(dir=work) as d:
        own = Path(d)
        try:
            part = g.parse(c.code, **c.opts)
            step = own / (c.name + ".step")
            path, rep = g.insert(c.code, own, c.name, step)
            Path(path).write_bytes(design_picture.compact(Path(path).read_bytes()))     # before the check: it reads the file that ships
            body = model.first_body(path, own)
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                ok = model.spec_check(g, part, path, own, body, c.code).print()
        except (ValueError, SystemExit, model.ModelError) as ex:
            return False, f"{g.id} {c.code}: {ex}", None
        last = buf.getvalue().strip().splitlines()[-1] if buf.getvalue().strip() else ""
        if not ok:
            return False, f"{g.id} {c.code}: spec check fails on the built design ({last})", None
        shutil.copyfile(path, Path(gdir) / (fname + ".sc"))
        shutil.copyfile(step, Path(gdir) / (fname + ".step"))
    return True, f"PACK  {c.code} {' '.join(opts)}  {last}", (rep or {}).get("design")


def pack(g, gdir: Path, work: Path, jobs: int, one: bool = False):
    """Yield (ok, line, design) for every valid code of the generator, in the order of codes.txt; with `one` only for its middle code."""
    global _g, _codes
    _g, _codes = g, [c for c in g.codes() if c.valid]
    if not _codes:
        return
    names: dict[str, str] = {}
    for c in _codes:
        other = names.setdefault(part_name(c), c.code)
        if other != c.code:
            yield False, f"{g.id} {c.code}: same file name as {other}, one of the two parts would be lost", None
            return
    if one:
        _codes = sample(_codes, 1)
    work.mkdir(parents=True, exist_ok=True)
    try:
        for manifest in sorted(g.dir.glob("parametric/*/generator.toml")):
            model.build_design(manifest.parent)
    except (ValueError, OSError, model.ModelError) as ex:
        yield from ((False, f"{g.id} {c.code}: {ex}", None) for c in _codes)
        return
    n = len(_codes)
    # A worker that dies raises BrokenProcessPool here: the release stops instead of leaving a part out.
    with ProcessPoolExecutor(min(jobs, n), mp_context=multiprocessing.get_context("fork")) as pool:
        yield from pool.map(_pack, range(n), [str(gdir)] * n, [str(work)] * n)


def sample(codes: list, count: int) -> list:
    """`count` codes of one generator spread over its list, the middle one when it is a single code; the same ones every time."""
    if count >= len(codes):
        return list(codes)
    return [codes[(2 * k + 1) * len(codes) // (2 * count)] for k in range(count)]


def step_data(text: str) -> str:
    """A STEP file without its header, which holds the time and the file name."""
    return text[text.index("DATA;"):] if "DATA;" in text else text


def compare(g, c, packed_sc: bytes, packed_step: bytes, work: Path) -> list[str]:
    """Build one code again, alone, and name what differs from the packed files: the spec check's full text (dimensions and
    hole count), the measured body (volume, box, faces) and the STEP geometry. Empty when all are the same."""
    from .check import run_measure
    seen = []
    with tempfile.TemporaryDirectory(dir=work) as d:
        for label in ("packed", "alone"):
            own = Path(d) / label
            own.mkdir()
            step = own / (c.name + ".step")
            if label == "packed":
                path = own / (c.name + ".sc")
                path.write_bytes(packed_sc)
                step.write_bytes(packed_step)
            else:
                path, _ = g.insert(c.code, own, c.name, step)
            body = model.first_body(path, own)
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                ok = model.spec_check(g, g.parse(c.code, **c.opts), path, own, body, c.code).print()
            if not ok:
                return [f"spec check fails ({label})"]
            measured = run_measure(str(path), [{"command": "inspect.measure", "params": {"summary": True}}], str(own), "compare")
            seen.append({"spec check": buf.getvalue(), "measured body": measured,
                         "STEP geometry": step_data(step.read_text(errors="replace"))})
    return [k for k in seen[0] if seen[0][k] != seen[1][k]]
