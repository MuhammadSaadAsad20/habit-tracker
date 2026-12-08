"""Build the web app's home-screen icon: a faceted amethyst gem inside a gem-gradient progress ring,
on the app's near-black background.

    python tools/build_app_icons.py

writes into `src/habit_tracker/web/static/icons/`:
- `icon.svg`: the favicon and the manifest's scalable icon (rounded corners);
- `icon-180.png` (apple-touch-icon), `icon-192.png` and `icon-512.png` (manifest, maskable):
  full-bleed squares, since iOS and Android cut their own shape. Everything that matters sits
  inside the maskable safe circle (40% of the size from the centre).

One drawing, described once below in a 512-unit square, feeds both outputs. The PNGs are drawn
here pixel by pixel with supersampling and written with zlib and struct: standard library only.
"""

import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "src" / "habit_tracker" / "web" / "static" / "icons"

BG = "#0B0B10"
GLOW = "#A78BFA"            # Amethyst, softly behind the gem
TRACK = (255, 255, 255, 0.07)
RING = ["#A78BFA", "#60A5FA", "#2DD4BF"]   # Amethyst to Sapphire to Aquamarine, along the sweep
CENTRE, RING_RADIUS, RING_WIDTH = 256, 168, 22
SWEEP_DEGREES = 290          # A ring nearly closed: a day nearly done.

# The gem's facets, (points, colour), light from the top left.
FACETS = [
    ([(190, 200), (230, 244), (146, 244)], "#C4B5FD"),                 # crown, left
    ([(190, 200), (322, 200), (282, 244), (230, 244)], "#EDE9FE"),     # table
    ([(322, 200), (366, 244), (282, 244)], "#A78BFA"),                 # crown, right
    ([(146, 244), (230, 244), (256, 362)], "#8B5CF6"),                 # pavilion, left
    ([(230, 244), (282, 244), (256, 362)], "#A78BFA"),                 # pavilion, middle
    ([(282, 244), (366, 244), (256, 362)], "#6D28D9"),                 # pavilion, right
]


def _rgb(hex_colour: str) -> tuple[int, int, int]:
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


# SVG -------------------------------------------------------------------------------------------------

def svg() -> str:
    start = math.radians(-90)
    end = math.radians(-90 + SWEEP_DEGREES)
    x0, y0 = CENTRE + RING_RADIUS * math.cos(start), CENTRE + RING_RADIUS * math.sin(start)
    x1, y1 = CENTRE + RING_RADIUS * math.cos(end), CENTRE + RING_RADIUS * math.sin(end)
    large = 1 if SWEEP_DEGREES > 180 else 0
    facets = "\n".join(
        f'  <polygon points="{" ".join(f"{x},{y}" for x, y in points)}" fill="{colour}"/>'
        for points, colour in FACETS)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{GLOW}" stop-opacity="0.28"/>
      <stop offset="1" stop-color="{GLOW}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{RING[0]}"/>
      <stop offset="0.5" stop-color="{RING[1]}"/>
      <stop offset="1" stop-color="{RING[2]}"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="112" fill="{BG}"/>
  <circle cx="{CENTRE}" cy="{CENTRE}" r="200" fill="url(#glow)"/>
  <circle cx="{CENTRE}" cy="{CENTRE}" r="{RING_RADIUS}" fill="none" stroke="#FFFFFF" stroke-opacity="{TRACK[3]}" stroke-width="{RING_WIDTH}"/>
  <path d="M{x0:.1f} {y0:.1f} A{RING_RADIUS} {RING_RADIUS} 0 {large} 1 {x1:.1f} {y1:.1f}" fill="none" stroke="url(#ring)" stroke-width="{RING_WIDTH}" stroke-linecap="round"/>
{facets}
</svg>
"""


# PNG -------------------------------------------------------------------------------------------------

def _inside(points, x, y) -> bool:
    inside = False
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return inside


def _blend(under, over, alpha):
    return tuple(u + (o - u) * alpha for u, o in zip(under, over))


def _ring_colour(fraction: float):
    stops = [_rgb(c) for c in RING]
    scaled = fraction * (len(stops) - 1)
    i = min(int(scaled), len(stops) - 2)
    return _blend(stops[i], stops[i + 1], scaled - i)


def _sample(x: float, y: float):
    """The colour at a point of the 512-unit drawing."""
    colour = _rgb(BG)
    dx, dy = x - CENTRE, y - CENTRE
    distance = math.hypot(dx, dy)
    if distance < 200:
        colour = _blend(colour, _rgb(GLOW), 0.28 * (1 - distance / 200))
    if abs(distance - RING_RADIUS) <= RING_WIDTH / 2:
        colour = _blend(colour, TRACK[:3], TRACK[3])
    # The ring's arc, clockwise from the top, with round caps.
    angle = (math.degrees(math.atan2(dy, dx)) + 90) % 360
    on_arc = abs(distance - RING_RADIUS) <= RING_WIDTH / 2 and angle <= SWEEP_DEGREES
    for cap in (0, SWEEP_DEGREES):
        cx = CENTRE + RING_RADIUS * math.cos(math.radians(cap - 90))
        cy = CENTRE + RING_RADIUS * math.sin(math.radians(cap - 90))
        if math.hypot(x - cx, y - cy) <= RING_WIDTH / 2:
            on_arc, angle = True, cap
    if on_arc:
        colour = _ring_colour(angle / SWEEP_DEGREES)
    for points, facet in FACETS:
        if _inside(points, x, y):
            colour = _rgb(facet)
            break
    return colour


def png(size: int, samples: int = 3) -> bytes:
    scale = 512 / size
    rows = []
    for py in range(size):
        row = bytearray([0])  # Filter type: none.
        for px in range(size):
            total = [0.0, 0.0, 0.0]
            for sy in range(samples):
                for sx in range(samples):
                    r, g, b = _sample((px + (sx + 0.5) / samples) * scale, (py + (sy + 0.5) / samples) * scale)
                    total[0] += r
                    total[1] += g
                    total[2] += b
            row += bytes(round(channel / samples ** 2) for channel in total)
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def main() -> int:
    (ICONS / "icon.svg").write_text(svg(), encoding="utf-8")
    for size in (180, 192, 512):
        (ICONS / f"icon-{size}.png").write_bytes(png(size))
        print(f"wrote icon-{size}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
