"""Store the preview picture inside a packed .sc design with 256 colors.

SolidCraft saves a 512 x 384 picture of the model in every design (cache/thumbnail.png, its docs/design-container.md). In full color it was
about 40 % of the library zip of release 0.5.9; with a palette it takes about an eighth of that and looks the same. Only the picture and the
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


def with_palette(png: bytes) -> bytes:
    """The picture with at most 256 colors (transparency included) and with its shadow chunk where SolidCraft writes it, last but one."""
    from PIL import Image
    picture = Image.open(io.BytesIO(png)).convert("RGBA").quantize(256, method=Image.Quantize.FASTOCTREE)
    out = io.BytesIO()
    picture.save(out, "PNG", optimize=True)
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
