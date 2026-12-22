"""The answer to an ordering code whose only fault is one missing hyphen: `HNTT66: did you mean HNTT6-6?`

Used by the checkers' code readings. `read` is the generator's own reading of a code, so a suggestion is always a code the generator makes.
"""
import re

LEADING_ZERO = re.compile(r"-0[0-9]")


def suggestions(code: str, read) -> list:
    """Every code that `read` accepts after one hyphen is added to `code`; a number with a leading zero is never suggested."""
    out = []
    for i in range(1, len(code)):
        candidate = code[:i] + "-" + code[i:]
        if "-" in (code[i - 1], code[i]) or LEADING_ZERO.search(candidate):
            continue
        try:
            read(candidate)
        except ValueError:
            continue
        out.append(candidate)
    return out


def message(code: str, codes: list) -> str:
    return f"{code}: did you mean {' or '.join(filter(None, [', '.join(codes[:-1]), codes[-1]]))}?"


def parse(code: str, read, loose=ValueError):
    """`read(code)`. When it raises `loose` (the code is not written as the catalog prints it) and one more hyphen makes a real code, the
    refusal names that code, or each of them; any other refusal stays as it is."""
    try:
        return read(code)
    except loose as error:
        shown = code.strip().upper()
        codes = suggestions(shown, read)
        if not codes:
            raise
        raise type(error)(message(shown, codes)) from None
