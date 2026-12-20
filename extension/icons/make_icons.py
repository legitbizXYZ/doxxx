#!/usr/bin/env python3
"""Regenerate the extension icons (a minimal emerald scan reticle)."""

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1024
HERE = Path(__file__).resolve().parent


def render() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle(
        (24, 24, SIZE - 24, SIZE - 24),
        radius=200,
        fill=(6, 8, 7, 255),
        outline=(32, 40, 37, 255),
        width=10,
    )

    cx = cy = SIZE // 2
    emerald = (16, 185, 129, 255)
    mint = (52, 211, 153, 255)

    # outer reticle ring
    r = 280
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=emerald, width=40)
    # inner faint ring
    r = 160
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(16, 185, 129, 120), width=18)
    # center dot
    r = 66
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mint)

    # crosshair ticks
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        start, end, w = 340, 430, 36
        x1, y1 = cx + dx * start, cy + dy * start
        x2, y2 = cx + dx * end, cy + dy * end
        d.line((x1, y1, x2, y2), fill=mint, width=w)
        for x, y in ((x1, y1), (x2, y2)):
            d.ellipse((x - w // 2, y - w // 2, x + w // 2, y + w // 2), fill=mint)

    return img


def main() -> None:
    master = render()
    for size in (16, 32, 48, 128):
        master.resize((size, size), Image.LANCZOS).save(HERE / f"icon{size}.png")
        print(f"wrote icon{size}.png")


if __name__ == "__main__":
    main()
