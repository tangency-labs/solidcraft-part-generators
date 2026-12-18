"""Unresolved merge conflict markers: the lines git writes into a file it could not merge."""
import re

# Built from parts so that this file does not match itself.
_MARKER = re.compile(rb"^(?:" + b"|".join(re.escape(c * 7) + tail for c, tail in
                                         ((b"<", rb"(?: |$)"), (b"=", rb"$"), (b">", rb"(?: |$)"), (b"|", rb"(?: |$)"))) + rb")")


def scan(data):
    """Line numbers (1-based) of conflict marker lines in text data; nothing for binary data."""
    if b"\0" in data[:8192]:
        return []
    return [i for i, line in enumerate(data.splitlines(), 1) if _MARKER.match(line.rstrip(b"\r"))]
