# 01 Publish the web app on GitHub Pages, each visitor with their own Habits

**Status:** done

Anyone with the link can open and use the app, and nobody can see or change anyone else's **Habits**. The same Python code runs inside each visitor's browser (Pyodide). Each visitor's database lives in that browser's own storage (IndexedDB). There is no server, no login and no shared data, and the PC doesn't need to be on.

## What to build

- `habit_tracker.web.in_browser.handle(app, method, path, body)` turns one request from the page into a WSGI call on the same `make_app`, addressed and same-origin exactly as the page's own requests are. It returns `(status, json_text)`, so the security guard stays on unchanged.
- The page uses relative URLs everywhere, so it works at `/` on the PC and at `/habit-tracker/` on GitHub Pages.
- `core.js` sends API calls through `App.transport` when one is set, and through `fetch` otherwise.
- A site-only script `tools/site/in-browser.js` does the in-browser work:
  - loads Pyodide from the jsDelivr CDN at a pinned version, with the `habit_tracker` package as a zip
  - mounts IDBFS at `/data` and opens `/data/habits.db`
  - sets `App.transport`, and saves to IndexedDB after every change
  - shows a loading note on the first visit
- `tools/build_site.py OUT` builds the site from the package's `static/`. It adds the in-browser script and a CSP `<meta>` that allows the CDN and WebAssembly, and it writes `habit_tracker.zip`.
- A GitHub Actions workflow runs the tests, builds the site on every push to `main`, and deploys it to Pages.
- The README covers the link, how it works, where data is kept, and its limits.

## Acceptance

- [x] Tests: `handle` reads the report, adds a Habit, checks in, and returns 400 with the domain's message for invalid input, all on a temporary database.
- [x] Tests: the built site has `index.html` with the in-browser script before `main.js` and a CSP meta; every file it references exists; the zip holds the package, including `in_browser.py`; and the page uses no root-absolute URLs.
- [x] The local `habit-web` still works (all tests pass).
- [x] The published site works in a browser: add a Habit, check in, reload and still see it. Checked by hand.

## Comments

- Built test-first: `tests/test_web_in_browser.py` (the bridge), `tests/test_site_build.py` (the build) and a relative-URL test in `tests/test_web_server.py`. 420 tests pass.
- Checked by hand on a local build served at `/habit-tracker/`: Python loaded in the browser with no console errors and the right local date. Adding Read (with the live preview), checking it in, reloading (still done), Insights and the detail screen all worked.
- Pyodide is pinned at v314.0.8 (Python 3.14.2), and `sqlite3` is bundled.
- Not covered: data doesn't sync between devices, and clearing the browser's site data deletes it. Both are documented in the README. An export/import feature would be the natural next step.
