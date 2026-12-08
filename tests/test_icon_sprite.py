"""The icon sprite the page uses is the one `tools/build_sprite.py` builds from the committed
Lucide sources, and every icon the front end asks for is in it."""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src" / "habit_tracker" / "web" / "static"


def _builder():
    spec = importlib.util.spec_from_file_location("build_sprite", ROOT / "tools" / "build_sprite.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _symbols(sprite: str) -> set[str]:
    return set(re.findall(r'<symbol id="([a-z0-9-]+)"', sprite))


def test_the_committed_sprite_is_what_the_script_builds_from_the_lucide_sources():
    builder = _builder()

    assert (STATIC / "icons" / "sprite.svg").read_text(encoding="utf-8") == builder.build_sprite(builder.SOURCES)


def test_the_sprite_has_one_symbol_per_lucide_source_named_after_its_file():
    builder = _builder()
    sources = {file.stem for file in builder.SOURCES.glob("*.svg")}

    assert sources
    assert _symbols(builder.build_sprite(builder.SOURCES)) == sources


def test_the_sprite_keeps_only_drawing_elements():
    sprite = (STATIC / "icons" / "sprite.svg").read_text(encoding="utf-8")

    elements = set(re.findall(r"<([a-z]+)", sprite))
    assert elements <= {"svg", "symbol", "path", "circle", "line", "rect", "polyline", "polygon", "ellipse"}
    assert not re.search(r"\son[a-z]+=", sprite) and "href" not in sprite and "url(" not in sprite


def test_every_icon_the_front_end_names_is_in_the_sprite():
    symbols = _symbols((STATIC / "icons" / "sprite.svg").read_text(encoding="utf-8"))
    named = set()
    for file in [*STATIC.glob("js/*.js"), STATIC / "index.html"]:
        text = file.read_text(encoding="utf-8")
        named |= set(re.findall(r"""icon\(\s*["']([a-z0-9-]+)["']""", text))
        named |= set(re.findall(r"""icon:\s*["']([a-z0-9-]+)["']""", text))
        named |= set(re.findall(r"sprite\.svg#([a-z0-9-]+)", text))

    assert named, "expected the front end to use the sprite"
    assert named <= symbols, f"not in the sprite: {sorted(named - symbols)}"


def test_every_icon_a_habit_can_have_is_in_the_sprite():
    from habit_tracker.web.looks import FALLBACK_ICONS, HABIT_ICONS

    symbols = _symbols((STATIC / "icons" / "sprite.svg").read_text(encoding="utf-8"))
    icons = {name for name, _, _ in HABIT_ICONS} | set(FALLBACK_ICONS)

    assert icons <= symbols, f"not in the sprite: {sorted(icons - symbols)}"
