"""The web app's page, its files, unknown paths and how the server starts."""

import json
import re
from urllib.parse import urljoin
from html.parser import HTMLParser

from web_helpers import clock, db_path, web  # noqa: F401  (pytest fixtures)

EXPECTED_TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
    ".woff2": "font/woff2",
}


class References(HTMLParser):
    """Collects the local files a page points at (href and src), without any #fragment."""

    def __init__(self):
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value and not re.match(r"[a-z]+:|#", value):
                self.found.append(value.split("#")[0])


def _references(html: str, base: str = "/") -> list[str]:
    """The page's references, resolved against `base` as a browser does (the page uses relative URLs)."""
    parser = References()
    parser.feed(html)
    return [urljoin(base, ref) for ref in parser.found]


def test_the_root_serves_the_page(web):
    response = web.get("/")

    assert response.status == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<title>Habits</title>" in response.text


def _stylesheet_references(web, references: list[str]) -> list[str]:
    """The files the page's stylesheets point at with url(...), such as the font."""
    found = []
    for ref in references:
        if ref.endswith(".css"):
            found += [urljoin(ref, url) for url in re.findall(r"url\(\s*[\"']?([^\"')#]+)", web.get(ref).text)]
    return found


def test_every_file_the_page_references_is_served_with_the_right_type(web):
    references = _references(web.get("/").text)
    references = sorted(set(references + _stylesheet_references(web, references)))
    suffixes = {re.search(r"\.\w+$", ref).group() for ref in references}
    assert {".css", ".js", ".webmanifest", ".svg", ".woff2"} <= suffixes
    assert "/icons/sprite.svg" in references

    for ref in references:
        response = web.get("/" + ref.lstrip("/"))
        assert response.status == 200, ref
        suffix = re.search(r"\.\w+$", ref).group()
        assert response.headers["content-type"].startswith(EXPECTED_TYPES[suffix]), ref
        assert response.body, ref


def test_the_manifest_lets_a_phone_add_the_app_to_its_home_screen(web):
    manifest_ref = next(ref for ref in _references(web.get("/").text) if ref.endswith(".webmanifest"))
    manifest = json.loads(web.get("/" + manifest_ref.lstrip("/")).body)

    assert manifest["display"] == "standalone"
    assert urljoin(manifest_ref, manifest["start_url"]) == "/"
    for icon in manifest["icons"]:
        response = web.get(urljoin(manifest_ref, icon["src"]))
        assert response.status == 200, icon["src"]
        assert response.headers["content-type"] == icon["type"]


DARK = "#0B0B10"


def _png_size(body: bytes) -> tuple[int, int]:
    assert body[:8] == b"\x89PNG\r\n\x1a\n"
    return int.from_bytes(body[16:20], "big"), int.from_bytes(body[20:24], "big")


def test_a_home_screen_install_is_dark_from_launch(web):
    html = web.get("/").text
    manifest = json.loads(web.get("/manifest.webmanifest").body)

    assert (manifest["background_color"], manifest["theme_color"]) == (DARK, DARK)
    assert f'<meta name="theme-color" content="{DARK}">' in html
    assert '<meta name="color-scheme" content="dark">' in html
    assert '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">' in html
    assert f"--bg: {DARK};" in web.get("/css/tokens.css").text  # The page and the launch screen match.


def test_each_png_icon_is_the_size_it_claims(web):
    manifest = json.loads(web.get("/manifest.webmanifest").body)
    claimed = {urljoin("/manifest.webmanifest", icon["src"]): icon["sizes"] for icon in manifest["icons"] if icon["type"] == "image/png"}
    claimed["/icons/icon-180.png"] = "180x180"  # The apple-touch-icon.

    for src, sizes in claimed.items():
        width, height = _png_size(web.get(src).body)
        assert f"{width}x{height}" == sizes, src


def test_the_page_has_the_phone_meta_tags(web):
    html = web.get("/").text

    assert 'name="viewport"' in html
    assert 'name="apple-mobile-web-app-capable"' in html
    assert 'rel="apple-touch-icon"' in html


def test_unknown_paths_give_404(web):
    assert web.get("/nope.html").status == 404
    assert web.get("/../pyproject.toml").status == 404
    response = web.get("/api/nope")
    assert response.status == 404
    assert "error" in response.json


def test_a_known_api_path_with_the_wrong_method_is_refused(web):
    response = web.delete("/api/report")

    assert response.status == 405
    assert "error" in response.json


def test_the_page_uses_only_relative_urls_so_it_works_under_any_path(web):
    """GitHub Pages serves the site at /habit-tracker/, not at /."""
    html = web.get("/").text
    raw = re.findall(r'(?:href|src)="([^"]*)"', html)
    styles = "".join(web.get(ref).text for ref in _references(html) if ref.endswith(".css"))
    manifest = json.loads(web.get("/manifest.webmanifest").body)

    assert not [ref for ref in raw if ref.startswith("/")]
    assert not re.findall(r"url\(\s*[\"']?/", styles)
    assert not [url for url in [manifest["start_url"], manifest["scope"], *(i["src"] for i in manifest["icons"])]
                if url.startswith("/")]
    assert '"/icons/' not in web.get("/js/ui.js").text
