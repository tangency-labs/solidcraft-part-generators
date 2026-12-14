"""Proof of one part against its source: the tools behind `tools/proof` and skills/prove-a-part.

build.py    builds the code in SolidCraft through the generator's own package (generator.insert), runs the generator's spec check
            on the inserted part, reads the exact edges of a section face, takes screenshots
section.py  exact section properties (area, centroid, second moments, section moduli) of a planar face from its edges
drawing.py  the source drawing: fetches the vendor PDF into the local proof folder, reads one drawing's vector paths, scales them
compare.py  outline distance between the drawing and the built section
page.py     the proof page (one HTML file, local only: it shows the vendor's drawing)

Everything is written to the proof folder (default .proof/<code>/, see folder()), which git ignores: vendor pages and images never enter the
repository or a pull request. Generators add their family's checks in src/proof.py (see skills/prove-a-part/SKILL.md).
"""


def folder(code: str) -> str:
    """The file-name form of a code: its proof folder .proof/<folder>/ and PROOF-<folder>.md. A code may hold "/" (two-rail
    sets such as AG20H2R1000/R1000Z0PII), which would otherwise open a subfolder; it becomes "_"."""
    return code.replace("/", "_")
