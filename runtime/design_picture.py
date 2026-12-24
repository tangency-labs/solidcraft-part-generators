"""Store the preview picture inside a packed .sc design with 256 colors.

SolidCraft saves a 512 x 384 picture of the model in every design (cache/thumbnail.png, its docs/design-container.md). In full color it was
about 40 % of the library zip of release 0.5.9; with a palette it takes about a fifth of that and looks the same. Only the picture and the
SHA-256 of it in cache/thumbnail.json change: the design document, its history, the solids and the display meshes are copied byte for byte.

Needs Pillow (requirements-proof.txt). Without it a design is packed as SolidCraft saved it, only larger; the release installs it."""
from __future__ import annotations
import hashlib, io, json, struct, zipfile, zlib

PICTURE, KEY = "cache/thumbnail.png", "cache/thumbnail.json"
SHADOW = b"scSh"        # SolidCraft's own chunk: the footprint its parts browser blurs into a shadow


def available() -> bool:
    try:
        import PIL.Image  # noqa: F401
    except ImportError:
        return False
    return True


def chunks(png: bytes):
    """(name, data) of every chunk of a PNG file."""
    at = 8
    while at + 12 <= len(png):
        length = struct.unpack(">I", png[at:at + 4])[0]
        yield png[at + 4:at + 8], png[at + 8:at + 8 + length]
        at += 12 + length


def palette_picture(picture):
    """An RGBA picture as one with a palette. The shaded faces get their own colors, chosen from the shades that occur, each counted once: a
    palette shared with the half transparent outline, or one weighted by area, shows bands on round faces. 40 colors are kept for the
    outline and one for the backdrop."""
    from PIL import Image
    pixels = list(picture.getdata())

    def reduced(values, mode, most, method):
        """({value: index}, [color of each index])"""
        if not values:
            return {}, []
        strip = Image.new(mode, (len(values), 1))
        strip.putdata(values)
        strip = strip.quantize(min(most, len(values)), method=method)
        index, step = list(strip.getdata()), len(mode)
        colors = strip.getpalette(mode)
        return dict(zip(values, index)), [tuple(colors[k * step:(k + 1) * step]) for k in range(max(index) + 1)]

    edge, edge_colors = reduced(sorted({p for p in pixels if 0 < p[3] < 255}), "RGBA", 40, Image.Quantize.FASTOCTREE)
    shades = sorted({p[:3] for p in pixels if p[3] == 255})     # 600 to 1,200 in the designs of 0.5.9; the closest method is slow for far more
    method = Image.Quantize.MAXCOVERAGE if len(shades) <= 4000 else Image.Quantize.MEDIANCUT
    solid, solid_colors = reduced(shades, "RGB", 255 - len(edge_colors), method)
    place = {p: 0 if p[3] == 0 else 1 + solid[p[:3]] if p[3] == 255 else 1 + len(solid_colors) + edge[p] for p in set(pixels)}
    out = Image.new("P", picture.size)
    out.putdata([place[p] for p in pixels])
    out.putpalette([v for c in [(0, 0, 0)] + solid_colors + edge_colors for v in c[:3]], "RGB")
    out.info["transparency"] = bytes([0] + [255] * len(solid_colors) + [c[3] for c in edge_colors])
    return out


def with_palette(png: bytes) -> bytes:
    """The picture with a palette and with its shadow chunk where SolidCraft writes it, last but one."""
    from PIL import Image
    picture = palette_picture(Image.open(io.BytesIO(png)).convert("RGBA"))
    out = io.BytesIO()
    picture.save(out, "PNG", optimize=True, transparency=picture.info["transparency"])
    small, end = out.getvalue()[:-12], out.getvalue()[-12:]
    for name, data in chunks(png):
        if name == SHADOW:
            small += struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    return small + end


def compact(design: bytes) -> bytes:
    """A .sc design with the small picture; the same bytes when it has no picture, its key does not fit, or nothing is gained."""
    if not available() or not zipfile.is_zipfile(io.BytesIO(design)):
        return design
    with zipfile.ZipFile(io.BytesIO(design)) as source:
        names = source.namelist()
        if PICTURE not in names or KEY not in names:
            return design
        png, key = source.read(PICTURE), json.loads(source.read(KEY))
        if key.get("payload") != hashlib.sha256(png).hexdigest() or png[25:26] == b"\x03":     # 3: it has a palette already
            return design
        small = with_palette(png)
        if len(small) >= len(png):
            return design
        key["payload"] = hashlib.sha256(small).hexdigest()
        new = {PICTURE: small, KEY: json.dumps(key, separators=(",", ":"), sort_keys=True).encode()}
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as target:
            for entry in source.infolist():
                info = zipfile.ZipInfo(entry.filename, entry.date_time)
                info.compress_type, info.external_attr, info.create_system = entry.compress_type, entry.external_attr, entry.create_system
                target.writestr(info, new.get(entry.filename) or source.read(entry), compresslevel=9)
    return out.getvalue()
