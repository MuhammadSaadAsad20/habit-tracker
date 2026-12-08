"""The bridge the published site uses: the page's JavaScript calls `handle` inside the browser (Pyodide).

On GitHub Pages there is no server. Each visitor's browser runs this package, with its own
database, and every API call goes through `handle` into the same WSGI app `habit-web` serves. The
request is addressed as the page's own same-origin JSON requests are, so the app's guards
(host, JSON-only, same-origin and the body cap) stay exactly as they are.
"""

import io
from urllib.parse import unquote, urlsplit

HOST = "localhost"
PORT = "80"


def handle(app, method: str, path: str, body: str | None) -> tuple[int, str]:
    """Run one API request through the WSGI `app` and answer `(status, reply text)`."""
    url = urlsplit(path)
    data = (body or "").encode("utf-8")
    environ = {
        "REQUEST_METHOD": method.upper(),
        "PATH_INFO": unquote(url.path),
        "QUERY_STRING": url.query,
        "SERVER_NAME": HOST,
        "SERVER_PORT": PORT,
        "HTTP_HOST": HOST,
        "HTTP_ACCEPT": "application/json",
        "HTTP_SEC_FETCH_SITE": "same-origin",
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(data),
    }
    if method.upper() != "GET":
        environ["CONTENT_TYPE"] = "application/json"
        environ["CONTENT_LENGTH"] = str(len(data))
    answer = {}

    def start_response(status, headers, exc_info=None):
        answer["status"] = int(status.split()[0])

    text = b"".join(app(environ, start_response)).decode("utf-8")
    return answer["status"], text
