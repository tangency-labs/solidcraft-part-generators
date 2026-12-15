"""Detect repeated test cases without erasing meaningful template separators."""
from __future__ import annotations

import re

from runtime import fieldtemplate


def duplicates(generator):
    """Return diagnostics for later duplicate or contradictory codes.txt lines.

    Options are part of a test case. Template results distinguish separators that
    change acceptance or parsed fields (including required separators and signs).
    Unrecognized negative cases still use the separator-free spelling.
    """
    try:
        templates = [
            fieldtemplate.load(path.parent)
            for path in sorted((generator.dir / "parametric").glob("*/generator.toml"))
        ]
    except KeyError as error:
        if error.args != ("template",): raise
        return ["codes.txt: cannot compare codes: a design has no [[template]] entry"]
    except (ValueError, TypeError) as error:
        return [f"codes.txt: cannot compare template meanings: {error}"]
    seen = {}
    messages = []
    entries = iter(generator.codes())
    for number, raw in enumerate((generator.dir / "codes.txt").read_text().splitlines(), 1):
        comment = re.search(r"(?:^|\s)#", raw)
        if not (raw[:comment.start()] if comment else raw).strip():
            continue
        entry = next(entries)
        code = entry.code.upper()
        meanings = []
        for template in templates:
            try:
                meanings.append(template.match(code))
            except fieldtemplate.Refusal:
                meanings.append(None)
        # repr retains typed field values and template indices; sorted options
        # make flag order irrelevant without changing option names.
        key = (re.sub(r"[-_ /.]", "", code), tuple(sorted(entry.opts.items())),
               repr(meanings))
        if key in seen:
            first_number, first = seen[key]
            kind = "duplicate ordering code" if first.valid == entry.valid else "ordering code listed as both valid and ! invalid"
            messages.append(
                f"codes.txt:{number}: {kind} {entry.code!r} "
                f"(first listed on line {first_number})"
            )
        else:
            seen[key] = (number, entry)
    return messages
