"""The web app's static files ship with the package: pyproject.toml builds with setuptools and
its package-data globs cover every file the page loads. Checked without building anything."""

import json
import re
import tomllib
from fnmatch import fnmatchcase
from html.parser import HTMLParser
from importlib import resources
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


class _References(HTMLParser):
    """The local files a page points at (href and src)."""

    def __init__(self):
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value and not re.match(r"[a-z]+:|#", value):
                self.found.append(value)


def _pyproject() -> dict:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def _page_files() -> list[str]:
    """Every static file the page needs, as paths under the package: its own references and the manifest's icons."""
    static = resources.files("habit_tracker.web") / "static"
    page = _References()
    page.feed(static.joinpath("index.html").read_text(encoding="utf-8"))
    manifest = json.loads(static.joinpath("manifest.webmanifest").read_text(encoding="utf-8"))
    paths = ["/index.html", *page.found, *(icon["src"] for icon in manifest["icons"])]
    return [f"static{path}" for path in paths]


def _globbed(path: str, glob: str) -> bool:
    """Whether a package-data glob takes the path, matching one path segment per glob segment as setuptools does."""
    parts, patterns = path.split("/"), glob.split("/")
    return len(parts) == len(patterns) and all(map(fnmatchcase, parts, patterns))


def test_the_project_builds_with_setuptools():
    build = _pyproject()["build-system"]

    assert build["build-backend"] == "setuptools.build_meta"
    assert any(requirement.startswith("setuptools") for requirement in build["requires"])


def test_every_file_the_page_loads_is_package_data_and_found_in_the_package():
    globs = _pyproject()["tool"]["setuptools"]["package-data"]["habit_tracker.web"]
    package = resources.files("habit_tracker.web")

    for path in _page_files():
        assert any(_globbed(path, glob) for glob in globs), f"{path} isn't covered by the package-data globs"
        assert package.joinpath(*path.split("/")).is_file(), f"{path} isn't in the package"
