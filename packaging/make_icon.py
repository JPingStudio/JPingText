"""Build the app icon files from the drawings in packaging/icon.

    uv run --no-project --with pillow python packaging/make_icon.py

Writes src/text_tools.ico, src/text_tools.png and packaging/text_tools.icns. Run it on
a Mac with Inkscape, after editing a drawing; building the app itself needs neither.

icon-N.svg is drawn for exactly N x N pixels, with its edges on whole pixels, so that it
stays sharp. icon.svg is used for every size without a drawing of its own.
"""
import io
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DRAWINGS = ROOT / "packaging" / "icon"
INKSCAPE = os.environ.get("INKSCAPE", "/Applications/Inkscape.app/Contents/MacOS/inkscape")

# The sizes Windows asks for at 100% to 400% display scaling.
WINDOWS_SIZES = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256]
MAC_SIZES = [16, 32, 128, 256, 512]
# Mac icons leave a wider margin: a tile of 824 in 1024. In icon.svg it is 240 in 256.
MAC_SCALE = (824 / 1024) / (240 / 256)


def render(size: int) -> Image.Image:
    drawing = DRAWINGS / f"icon-{size}.svg"
    if not drawing.exists():
        drawing = DRAWINGS / "icon.svg"
    png = subprocess.run(
        [INKSCAPE, str(drawing), "--export-type=png", "--export-filename=-",
         f"--export-width={size}", f"--export-height={size}"],
        check=True, capture_output=True,
    ).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def render_mac(size: int) -> Image.Image:
    if (DRAWINGS / f"icon-{size}.svg").exists():
        return render(size)  # too small to give up pixels for a margin
    inner = round(size * MAC_SCALE / 2) * 2  # even, so that it sits in the middle
    image = Image.new("RGBA", (size, size))
    image.paste(render(inner), ((size - inner) // 2,) * 2)
    return image


def main() -> None:
    images = [render(size) for size in WINDOWS_SIZES]
    ico = ROOT / "src" / "text_tools.ico"
    images[-1].save(ico, sizes=[image.size for image in images], append_images=images[:-1])
    images[-1].save(ROOT / "src" / "text_tools.png", optimize=True)

    with tempfile.TemporaryDirectory() as folder:
        iconset = Path(folder) / "text_tools.iconset"
        iconset.mkdir()
        for size in MAC_SIZES:
            render_mac(size).save(iconset / f"icon_{size}x{size}.png")
            render_mac(size * 2).save(iconset / f"icon_{size}x{size}@2x.png")
        icns = ROOT / "packaging" / "text_tools.icns"
        subprocess.run(["iconutil", "-c", "icns", "-o", str(icns), str(iconset)], check=True)


if __name__ == "__main__":
    main()
