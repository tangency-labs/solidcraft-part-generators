"""min_solidcraft: the oldest SolidCraft release a generator's designs run on. SolidCraft itself refuses a package that needs a
newer release and names the version (docs/formats/generator.md there); tools/check skips such releases, tools/lint keeps the
declaration consistent, and the generator page states it."""
import re, tomllib


class MinimumError(ValueError):
    pass


def version_key(v: str) -> tuple:
    """0.57.0 -> (0, 57, 0); raises MinimumError for anything that is not three dot-separated numbers."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(v)):
        raise MinimumError(f"not a SolidCraft version like 0.57.0: {v!r}")
    return tuple(int(x) for x in v.split("."))


def min_solidcraft(gen):
    """The designs' shared min_solidcraft, or None. Every design (parametric/*/generator.toml with a `format` line) of a
    generator declares the same one."""
    found = set()
    for m in sorted((gen.dir / "parametric").glob("*/generator.toml")):
        design = tomllib.loads(m.read_text())
        if "format" in design:
            found.add(design.get("min_solidcraft"))
    if len(found) > 1:
        raise MinimumError(f"{gen.id}: its designs declare different min_solidcraft values: "
                           + ", ".join(sorted(str(v) for v in found)))
    need = found.pop() if found else None
    if need is not None:
        try:
            version_key(need)
        except MinimumError as ex:
            raise MinimumError(f"{gen.id}: min_solidcraft: {ex}") from None
    return need


def needs_newer(gen, ver: str):
    """The required release when SolidCraft `ver` is older than the generator's min_solidcraft, else None."""
    need = min_solidcraft(gen)
    return need if need is not None and version_key(ver) < version_key(need) else None
