"""`tools/build_site.py OUT` builds the published site: the package's static page, plus the
in-browser loader, a Content-Security-Policy that lets it load Python, and the package as a zip."""

import re
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.parse import urljoin

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("site")
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_site.py"), str(out)], check=True)
    return out


def _index(site: Path) -> str:
    return (site / "index.html").read_text(encoding="utf-8")


def test_the_loader_runs_after_core_and_before_the_app_starts(site):
    scripts = re.findall(r'<script src="([^"]+)"', _index(site))

    assert scripts.index("js/core.js") < scripts.index("js/in-browser.js") < scripts.index("js/main.js")
    assert (site / "js" / "in-browser.js").is_file()


def test_a_csp_lets_the_page_load_python_and_nothing_else(site):
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', _index(site)).group(1)

    assert "default-src 'self'" in csp
    assert "https://cdn.jsdelivr.net" in csp
    assert "'wasm-unsafe-eval'" in csp
    assert "'unsafe-inline'" not in csp


def test_every_file_the_page_references_is_in_the_site(site):
    refs = re.findall(r'(?:href|src)="([^"#:]+)', _index(site))

    assert refs
    for ref in refs:
        assert not ref.startswith("/"), ref
        assert (site / urljoin("/", ref).lstrip("/")).is_file(), ref


def test_the_package_ships_as_a_zip_without_the_static_files(site):
    names = zipfile.ZipFile(site / "habit_tracker.zip").namelist()

    assert "habit_tracker/web/in_browser.py" in names
    assert "habit_tracker/domain.py" in names
    assert not [name for name in names if "/static/" in name or "__pycache__" in name]


def test_github_pages_serves_it_as_is(site):
    assert (site / ".nojekyll").is_file()
