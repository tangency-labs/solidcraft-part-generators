"""Render the README generator table from the published catalog."""
import html
from urllib.parse import quote

START = "<!-- generators:start -->"
END = "<!-- generators:end -->"


def cell(value):
    """Keep catalog text inside a single Markdown table cell."""
    return html.escape(str(value), quote=False).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def update(readme, catalog):
    """Replace only the marked table; reject missing, repeated or reversed markers."""
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("expected exactly one generators:start and generators:end marker")
    start = readme.index(START) + len(START)
    end = readme.index(END)
    if start > end:
        raise ValueError("generators:start must precede generators:end")
    rows = ["| Name | ID | Version | Level | Valid codes | Ordering-code prefixes |",
            "|------|----|---------|-------|-------------|------------------------|"]
    for entry in catalog["generators"]:
        prefixes = ", ".join(cell(p) for p in entry["prefixes"][:5])
        if len(entry["prefixes"]) > 5:
            prefixes += ", …"
        name = cell(entry["name"]).replace("[", "&#91;").replace("]", "&#93;")
        link = quote(entry["path"].rstrip("/") + "/", safe="/")
        values = [f"[{name}]({link})", cell(entry["id"]), cell(entry["version"]),
                  cell(entry["level"]), str(entry["valid_codes"]), prefixes]
        rows.append("| " + " | ".join(values) + " |")
    return readme[:start] + "\n\n" + "\n".join(rows) + "\n\n" + readme[end:]
