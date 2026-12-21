"""Pictures for the proof page: the vendor page rendered with its lettering (pypdfium2), every panel turned
into a PNG, the page printed to PDF and to one full-page PNG (a headless Chromium). The page then holds only inline PNGs and opens
the same in any browser or PDF viewer.

Needs, beside Python: `pip install -r requirements-proof.txt` (pypdf, pypdfium2, pillow) (BSD / Apache-2.0 / HPND licenses) and a Chromium or Chrome (CHROME=<path>,
else chromium / google-chrome on PATH, else Playwright's cached browser in ~/.cache/ms-playwright)."""
from __future__ import annotations
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

def chrome() -> str | None:
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        if shutil.which(name):
            return shutil.which(name)
    cached = sorted(list(Path.home().glob(".cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux*/chrome-headless-shell"))
                    or list(Path.home().glob(".cache/ms-playwright/chromium-*/chrome-linux*/chrome")),
                    key=lambda p: int(p.parts[-3].split("-")[-1]) if p.parts[-3].split("-")[-1].isdigit() else 0)
    return str(cached[-1]) if cached else None

def _chrome(args: list[str]) -> None:
    exe = chrome()
    if not exe:
        raise RuntimeError("no Chromium or Chrome found: set CHROME=<path> (the proof page's pictures, PDF and PNG need one)")
    with tempfile.TemporaryDirectory() as prof:
        log = Path(prof) / "chrome.log"
        # output to a file, not a pipe: Chromium's helper processes keep inherited pipes open and a pipe read would never end
        with open(log, "w") as lf:
            r = subprocess.run([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}/u",
                                "--no-first-run", "--disable-extensions", *args], stdout=lf, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, timeout=180)
        if r.returncode:
            raise RuntimeError("chromium failed: " + log.read_text()[-800:])

def svg_png(svg: str, out_png: Path, width: int, height: int, scale: int = 2) -> Path:
    """One SVG panel (width x height CSS pixels) -> PNG at `scale` x the size."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "panel.html"
        f.write_text(f'<!doctype html><html><body style="margin:0;background:#fff">{svg}</body></html>')
        _chrome([f"--window-size={width},{height}", f"--force-device-scale-factor={scale}", f"--screenshot={out_png}", f.as_uri()])
    return out_png

def page_pdf(html_file: Path, out_pdf: Path) -> Path:
    _chrome(["--no-pdf-header-footer", f"--print-to-pdf={out_pdf}", Path(html_file).resolve().as_uri()])
    return out_pdf

NEEDS_PDFIUM = "needs pypdfium2 (Apache-2.0): pip install -r requirements-proof.txt"

def _pdfium():
    try:
        import pypdfium2
    except ImportError:
        return None
    return pypdfium2

def pdf_png(pdf: Path, out_png: Path, scale: float = 1.5) -> Path:
    """Every page of a PDF stacked into one tall PNG (the full page at a glance)."""
    pdfium = _pdfium()
    if pdfium is None:
        raise SystemExit(f"proof.png {NEEDS_PDFIUM}")
    from PIL import Image
    doc = pdfium.PdfDocument(str(pdf))
    imgs = [doc[i].render(scale=scale).to_pil().convert("RGB") for i in range(len(doc))]
    w = max(i.width for i in imgs); h = sum(i.height for i in imgs)
    sheet = Image.new("RGB", (w, h), "white"); y = 0
    for i in imgs:
        sheet.paste(i, (0, y)); y += i.height
    sheet.save(out_png)
    return out_png

def clip_png(pdf: Path, page: int, clip, out_png: Path, dpi: int = 864) -> bool:
    """The clip (page points, top-left origin) of a PDF page rendered as it prints, lettering included. pypdfium2 (Apache-2.0/BSD); False without it."""
    pdfium = _pdfium()
    if pdfium is not None:
        pg = pdfium.PdfDocument(str(pdf))[page]
        # The clip is in the unrotated page frame, as pdfvec reads the vector paths: render a stored /Rotate page unrotated.
        pg.set_rotation(0)
        w, h = pg.get_size()
        x0, y0, x1, y1 = clip
        img = pg.render(scale=dpi / 72, crop=(x0, h - y1, w - x1, y0)).to_pil()
        img.save(out_png)
        return out_png.exists()
    print(f"catalog clip without lettering: {NEEDS_PDFIUM}", file=sys.stderr)
    return False
