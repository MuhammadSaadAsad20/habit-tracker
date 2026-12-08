"""Build the web app's icon sprite from the Lucide line icons in `tools/lucide/`.

    python tools/build_sprite.py

writes `src/habit_tracker/web/static/icons/sprite.svg`: one `<symbol id="<file name>">` per
Lucide SVG, keeping only the drawing elements and their geometry. Stroke, fill and width come
from the page's CSS (`.icon` in css/components.css), so every icon draws at the same weight.
The page uses an icon as `<svg class="icon"><use href="/icons/sprite.svg#flame"></use></svg>`,
or `App.ui.icon("flame")` in JavaScript.

To add an icon: copy its SVG from Lucide (ISC licence, `tools/lucide/LICENSE`) into
`tools/lucide/`, run this script and commit both. Standard library only.
"""

import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "tools" / "lucide"
SPRITE = ROOT / "src" / "habit_tracker" / "web" / "static" / "icons" / "sprite.svg"

SVG = "{http://www.w3.org/2000/svg}"
# The drawing elements Lucide uses and the geometry each may keep; anything else is dropped.
GEOMETRY = {
    "path": ("d",),
    "circle": ("cx", "cy", "r"),
    "ellipse": ("cx", "cy", "rx", "ry"),
    "line": ("x1", "y1", "x2", "y2"),
    "rect": ("x", "y", "width", "height", "rx", "ry"),
    "polyline": ("points",),
    "polygon": ("points",),
}


def _escape(value: str) -> str:
    return value.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def symbol(name: str, source: str) -> str:
    """One `<symbol>` for the Lucide SVG text `source`, named `name`."""
    root = ElementTree.fromstring(source)
    if root.tag != f"{SVG}svg":
        raise ValueError(f"{name}: not an SVG")
    view_box = root.get("viewBox", "0 0 24 24")
    shapes = []
    for element in root.iter():
        tag = element.tag.removeprefix(SVG)
        if element is root:
            continue
        if tag not in GEOMETRY:
            raise ValueError(f"{name}: unexpected <{tag}>")
        attributes = "".join(f' {key}="{_escape(element.get(key))}"' for key in GEOMETRY[tag] if element.get(key) is not None)
        shapes.append(f"<{tag}{attributes}/>")
    return f'<symbol id="{name}" viewBox="{_escape(view_box)}">{"".join(shapes)}</symbol>'


def build_sprite(sources: Path) -> str:
    """The sprite's text for every `*.svg` in `sources`, sorted by name."""
    symbols = [symbol(file.stem, file.read_text(encoding="utf-8")) for file in sorted(sources.glob("*.svg"))]
    return ('<svg xmlns="http://www.w3.org/2000/svg">\n'
            "<!-- Lucide icons (ISC licence, see LICENSE beside this file). Built by tools/build_sprite.py. -->\n"
            + "\n".join(symbols) + "\n</svg>\n")


def main() -> int:
    SPRITE.write_text(build_sprite(SOURCES), encoding="utf-8", newline="\n")
    print(f"Wrote {SPRITE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
