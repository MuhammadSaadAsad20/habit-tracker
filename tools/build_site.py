"""Build the published site (GitHub Pages): the web app running in each visitor's own browser.

    python tools/build_site.py OUT

writes into the folder OUT:
- the package's `static/` page, unchanged except `index.html`, which gains the loader
  (`js/in-browser.js`, after `js/core.js` and before `js/main.js`), its stylesheet and a
  Content-Security-Policy that also allows Pyodide from jsDelivr and WebAssembly;
- `habit_tracker.zip`: the Python package (no static files) that the loader runs with Pyodide;
- `.nojekyll`, so GitHub Pages serves every file as it is.

Standard library only.
"""

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "habit_tracker"
STATIC = PACKAGE / "web" / "static"
LOADER = ROOT / "tools" / "site"

CDN = "https://cdn.jsdelivr.net"
CSP = ("default-src 'self'; "
       f"script-src 'self' {CDN} 'wasm-unsafe-eval'; "
       f"connect-src 'self' {CDN}; "
       "img-src 'self' data:; style-src 'self'; font-src 'self'; "
       "worker-src 'self' blob:; base-uri 'self'; form-action 'none'")


def _insert(html: str, before: str, text: str) -> str:
    if before not in html:
        raise SystemExit(f"index.html has no {before!r} to put {text!r} before")
    return html.replace(before, text + before, 1)


def _page(html: str) -> str:
    html = _insert(html, '  <meta name="viewport"',
                   f'  <meta http-equiv="Content-Security-Policy" content="{CSP}">\n')
    html = _insert(html, "</head>", '  <link rel="stylesheet" href="css/in-browser.css">\n')
    return _insert(html, '<script src="js/main.js">', '<script src="js/in-browser.js"></script>\n  ')


def _zip_package(target: Path) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(PACKAGE.rglob("*.py")):
            relative = path.relative_to(PACKAGE.parent)
            if "__pycache__" in relative.parts or "static" in relative.parts:
                continue
            archive.write(path, relative.as_posix())


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out)
    shutil.copy(LOADER / "in-browser.js", out / "js" / "in-browser.js")
    shutil.copy(LOADER / "in-browser.css", out / "css" / "in-browser.css")
    index = out / "index.html"
    index.write_text(_page(index.read_text(encoding="utf-8")), encoding="utf-8")
    _zip_package(out / "habit_tracker.zip")
    (out / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python tools/build_site.py OUT")
    build(Path(sys.argv[1]))
