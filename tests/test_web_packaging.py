"""The web app's static files ship with the package: pyproject.toml builds with setuptools and
its package-data globs cover every file under `static/`, including the font, the icon sprite and
their licences. Checked without building anything."""

import json
import re
import tomllib
from fnmatch import fnmatchcase
from html.parser import HTMLParser
from importlib import resources
from pathlib import Path
from urllib.parse import urljoin

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"
STATIC = Path(__file__).resolve().parents[1] / "src" / "habit_tracker" / "web" / "static"


class _References(HTMLParser):
    """The local files a page points at (href and src), without any #fragment."""

    def __init__(self):
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value and not re.match(r"[a-z]+:|#", value):
                self.found.append(value.split("#")[0])


def _pyproject() -> dict:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def _globs() -> list[str]:
    return _pyproject()["tool"]["setuptools"]["package-data"]["habit_tracker.web"]


def _page_files() -> list[str]:
    """Every static file the page needs, as paths under the package: its own references, the
    files its stylesheets point at (the font) and the manifest's icons."""
    static = resources.files("habit_tracker.web") / "static"
    page = _References()
    page.feed(static.joinpath("index.html").read_text(encoding="utf-8"))
    manifest = json.loads(static.joinpath("manifest.webmanifest").read_text(encoding="utf-8"))
    refs = [urljoin("/", ref) for ref in page.found]
    styles = [ref for ref in refs if ref.endswith(".css")]
    from_css = [urljoin(css, url) for css in styles
                for url in re.findall(r"url\(\s*[\"']?([^\"')#]+)", static.joinpath(css.lstrip("/")).read_text(encoding="utf-8"))]
    icons = [urljoin("/manifest.webmanifest", icon["src"]) for icon in manifest["icons"]]
    paths = ["/index.html", *refs, *from_css, *icons]
    return sorted({f"static{path}" for path in paths})


def _globbed(path: str, glob: str) -> bool:
    """Whether a package-data glob takes the path as setuptools does: one path segment per glob
    segment, except `**`, which takes any number of segments."""
    def match(parts, patterns):
        if not patterns:
            return not parts
        if patterns[0] == "**":
            return any(match(parts[skip:], patterns[1:]) for skip in range(len(parts) + 1))
        return bool(parts) and fnmatchcase(parts[0], patterns[0]) and match(parts[1:], patterns[1:])
    return match(path.split("/"), glob.split("/"))


def test_the_project_builds_with_setuptools():
    build = _pyproject()["build-system"]

    assert build["build-backend"] == "setuptools.build_meta"
    assert any(requirement.startswith("setuptools>=") for requirement in build["requires"])


def test_the_glob_matcher_reads_double_stars_as_any_depth():
    assert _globbed("static/fonts/x.woff2", "static/**/*")
    assert _globbed("static/index.html", "static/**/*")
    assert not _globbed("static/fonts/x.woff2", "static/*")


def test_every_file_the_page_loads_is_package_data_and_found_in_the_package():
    package = resources.files("habit_tracker.web")

    for path in _page_files():
        assert any(_globbed(path, glob) for glob in _globs()), f"{path} isn't covered by the package-data globs"
        assert package.joinpath(*path.split("/")).is_file(), f"{path} isn't in the package"


def test_every_file_under_static_is_package_data():
    files = [file.relative_to(STATIC.parent).as_posix() for file in STATIC.rglob("*") if file.is_file()]

    assert files
    for path in files:
        assert any(_globbed(path, glob) for glob in _globs()), f"{path} isn't covered by the package-data globs"


def test_the_page_loads_the_self_hosted_font_and_the_icon_sprite():
    files = _page_files()

    assert any(path.startswith("static/fonts/") and path.endswith(".woff2") for path in files)
    assert "static/icons/sprite.svg" in files


def test_the_font_and_icon_licences_ship_beside_them():
    package = resources.files("habit_tracker.web")

    for path in ("static/fonts/OFL.txt", "static/icons/LICENSE"):
        assert package.joinpath(*path.split("/")).is_file(), path
        assert any(_globbed(path, glob) for glob in _globs()), path
