"""Fit rendered PNG previews within the package tests' byte limit."""
from io import BytesIO
from pathlib import Path

# Package tests require files to be strictly smaller than this boundary.
PREVIEW_BYTE_LIMIT = 200 * 1024


def fit(path: Path, *, check: bool = False) -> tuple[int, int]:
    """Return before/after bytes; check mode never decodes or writes the image."""
    original = path.read_bytes()
    before = len(original)
    if before < PREVIEW_BYTE_LIMIT or check:
        return before, before

    from PIL import Image

    def encode(image):
        stream = BytesIO()
        image.save(stream, format='PNG', optimize=True)
        return stream.getvalue()

    with Image.open(BytesIO(original)) as image:
        image.load()
        candidate = encode(image)
        if len(candidate) >= PREVIEW_BYTE_LIMIT:
            # Quantize the original each time, avoiding cumulative color loss.
            source = image.convert('RGBA' if 'transparency' in image.info or 'A' in image.getbands() else 'RGB')
            for colors in (256, 128, 64, 32, 16, 8, 4, 2):
                candidate = encode(source.quantize(colors=colors))
                if len(candidate) < PREVIEW_BYTE_LIMIT:
                    break
        if len(candidate) >= PREVIEW_BYTE_LIMIT:
            raise ValueError(f'{path}: cannot fit below {PREVIEW_BYTE_LIMIT} bytes without resizing')
    path.write_bytes(candidate)
    return before, len(candidate)
