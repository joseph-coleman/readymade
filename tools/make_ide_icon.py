"""Draw readymade's icons. The IDE's: readymade/ide/icons/readymade-{size}.png, readymade.ico
(Windows' taskbar) and readymade-mac.png (the Dock). And the plain one of programs that
haven't one of their own, in readymade/icons: program-{size}.png, .ico, .icns and -mac.png.

It's drawn on a 32 x 32 grid, at each size by itself: many times too big, then shrunk (for
smooth edges). The small ones have less in them, so they stay clear at 16 pixels; the big
ones are for high-DPI screens and a Mac's Dock. Run it after changing the drawing (it needs
Pillow; the IDE doesn't):

    python tools/make_ide_icon.py              the icons, into those folders
    python tools/make_ide_icon.py --sheet x.png    all the designs at every size, to compare
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

PACKAGE = Path(__file__).resolve().parent.parent / "readymade"
OUT = PACKAGE / "ide" / "icons"
PROGRAM_OUT = PACKAGE / "icons"
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)  # (20, 24, 40, 48, 64: Windows at 125% to 200%)
GRID = 32
BLUE, DEEP, PALE, WHITE = "#2f6fd0", "#1c4a96", "#dce8fa", "#ffffff"
AMBER, DOTS, INK = "#f5a623", "#9db4d6", "#22344f"
SLATE, DARK_SLATE, LINES = "#64748b", "#475569", "#cbd5e1"  # (the plain one's)


class Pen:
    """Drawing in grid units, on a picture size pixels wide when it's done."""

    def __init__(self, size):
        self.size = size
        self.scale = max(2048 // size, 4) * size / GRID  # drawing pixels per grid unit
        side = round(GRID * self.scale)
        self.image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)
        self.small, self.large = size <= 24, size >= 64

    def snap(self, value):
        """A grid place on a whole pixel of the finished picture, so small ones have crisp edges."""
        pixel = self.size / GRID
        return round(value * pixel) / pixel if self.size <= 48 else value

    def box(self, x0, y0, x1, y1, fill, radius=0.0, corners=None, snap=True):
        xy = [(self.snap(v) if snap else v) * self.scale for v in (x0, y0, x1, y1)]
        self.draw.rounded_rectangle((xy[0], xy[1], xy[2] - 1, xy[3] - 1), radius * self.scale, fill=fill, corners=corners)

    def dot(self, x, y, r, fill):
        s = self.scale
        self.draw.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=fill)

    def shape(self, points, fill):
        self.draw.polygon([(x * self.scale, y * self.scale) for x, y in points], fill=fill)

    def outline(self, points, width, fill):
        """A line around a shape, width wide outside it."""
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            s = self.scale
            self.draw.line((x0 * s, y0 * s, x1 * s, y1 * s), fill=fill, width=round(2 * width * s))
            self.dot(x0, y0, width, fill)

    def handles(self, x0, y0, x1, y1, size, fill, edge=None):
        """A selected control's sizing handles, at its corners (and its sides', if there's room)."""
        middle = (x0 + x1) / 2
        places = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)] + ([(middle, y0), (middle, y1)] if self.large else [])
        for x, y in places:
            if edge and self.large:
                self.box(x - size / 2 - 0.35, y - size / 2 - 0.35, x + size / 2 + 0.35, y + size / 2 + 0.35, edge)
            self.box(x - size / 2, y - size / 2, x + size / 2, y + size / 2, fill)

    def done(self):
        return self.image.resize((self.size, self.size), Image.LANCZOS)


def _window(p, bottom=30, edges=DEEP, bar=BLUE, dots=True):
    """A form: its outline, title bar and body, with the designer's grid of dots."""
    p.box(0 if p.small else 1, 2, 32 if p.small else 31, bottom, edges, 3.2)
    edge = 2 if p.small else 1.1
    left, right = (0 if p.small else 1) + edge, (32 if p.small else 31) - edge
    p.box(left, 2 + edge, right, 9, bar, 2.2, (True, True, False, False))
    p.box(left, 10 if p.small else 9, right, bottom - edge, WHITE, 2.2, (False, False, True, True))
    if not p.small:
        for x, color in ((25.4, PALE), (28, AMBER)) if p.size < 64 else ((22.6, PALE), (25.3, PALE), (28, AMBER)):
            p.dot(x, 5.8, 0.95, color)
        if p.large and dots:
            for x in range(5, 29, 3):
                for y in range(12, 29, 3):
                    p.dot(x, y, 0.28, DOTS)


def form(p):
    """A: a form in the designer, with a button selected on it."""
    _window(p)
    if p.small:
        p.box(8, 16, 24, 24, AMBER)
        p.handles(7, 15, 25, 25, 4 if p.size > 16 else 2, INK)
        return
    p.box(8, 15, 24, 24, AMBER, 1.2)
    if p.large:
        p.box(11.5, 18.7, 20.5, 20.3, WHITE, 0.8)
    p.handles(8, 15, 24, 24, 2.6 if p.size < 64 else 1.9, INK, WHITE)


def pointer(p):
    """B: a form with a button on it, and the mouse pointer about to click it."""
    _window(p)
    p.box(6, 14, 22, 22, AMBER, 0 if p.small else 1.2)
    if p.large:
        p.box(9.5, 17.2, 18.5, 18.8, WHITE, 0.8)
    grow = 1.2 if p.small else 1.0
    arrow = [(0, 0), (0, 13.2), (3.1, 10.4), (5.2, 15), (7.6, 13.9), (5.5, 9.4), (9.6, 9.1)]
    x0, y0 = (17, 13.5) if p.small else (18.5, 14)
    points = [(x0 + x * grow * 0.95, y0 + y * grow * 0.95) for x, y in arrow]
    p.outline(points, 1.7 if p.small else 1.5, WHITE)
    p.shape(points, INK)


def letter(p):
    """C: an R, selected as a control is, on a blue tile."""
    p.box(0 if p.small else 1, 0 if p.small else 1, 32 if p.small else 31, 32 if p.small else 31, BLUE, 6)
    if p.large:
        for x in range(5, 29, 3):
            for y in range(5, 29, 3):
                p.dot(x, y, 0.25, "#6f9de0")
    w = 4.4
    x0, y0, y1 = 10, 7, 25
    p.box(x0, y0, x0 + w, y1, WHITE, snap=False)
    p.box(x0, y0, 22.6, 18.4, WHITE, 5.5, (False, True, True, False), snap=False)
    p.box(x0 + w, y0 + 3.7, 18.6, 14.7, BLUE, 1.8, (False, True, True, False), snap=False)
    p.shape([(14.6, 17.6), (19.6, 17.0), (24, y1), (18.8, y1)], WHITE)
    if p.small:
        p.handles(5, 5, 27, 27, 4, AMBER)
    else:
        p.handles(5.5, 4.8, 26.5, 27.2, 2.8 if p.size < 64 else 2.2, AMBER)


def program(p):
    """A program's own window: some text, and a button."""
    _window(p, edges=DARK_SLATE, bar=SLATE, dots=False)
    if p.small:
        p.box(6, 14, 26, 16, LINES)
        p.box(12, 20, 26, 25, BLUE)
        return
    p.box(5.5, 12.4, 26.5, 14.2, LINES, 0.8)
    p.box(5.5, 16.2, 20, 18, LINES, 0.8)
    p.box(15.5, 20.8, 26.5, 25.8, BLUE, 1.1)


DESIGNS = {"A": form, "B": pointer, "C": letter}
CHOSEN = "A"


def picture(design, size):
    pen = Pen(size)
    (DESIGNS[design] if isinstance(design, str) else design)(pen)
    return pen.done()


def write(design, folder, name):
    """A design at every size, for Windows, and for a Mac (with room around it, as its icons have)."""
    folder.mkdir(exist_ok=True)
    pictures = {size: picture(design, size) for size in SIZES}
    for size, image in pictures.items():
        image.save(folder / f"{name}-{size}.png", optimize=True)
    pictures[256].save(folder / f"{name}.ico", sizes=[(size, size) for size in SIZES],
                       append_images=[pictures[size] for size in SIZES if size != 256])
    mac = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    mac.alpha_composite(picture(design, 424), (44, 44))
    mac.save(folder / f"{name}-mac.png", optimize=True)
    return mac


def sheet(path):
    """The designs at every size, on a light and a dark background."""
    sizes = SIZES
    width, row = sum(sizes) + 14 * (len(sizes) + 1) + 40, 276
    out = Image.new("RGB", (width, row * len(DESIGNS) * 2), "#f3f3f3")
    draw = ImageDraw.Draw(out)
    for i, design in enumerate(DESIGNS):
        for dark in (0, 1):
            top = (2 * i + dark) * row
            draw.rectangle((0, top, width, top + row), fill="#202020" if dark else "#f3f3f3")
            draw.text((14, top + 10), design, fill="#ffffff" if dark else "#000000", font_size=26)
            x = 54
            for size in sizes:
                icon = picture(design, size)
                out.paste(icon, (x, top + (row - size) // 2), icon)
                x += size + 14
    out.save(path)


def main():
    if sys.argv[1:2] == ["--sheet"]:
        sheet(sys.argv[2])
        return
    write(CHOSEN, OUT, "readymade")
    write(program, PROGRAM_OUT, "program").save(PROGRAM_OUT / "program.icns", format="ICNS")
    print(f"Wrote design {CHOSEN} in {OUT}, and the programs' in {PROGRAM_OUT}")


if __name__ == "__main__":
    main()
