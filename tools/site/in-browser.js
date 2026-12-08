// in-browser: the published site's only extra script (tools/build_site.py adds it before js/main.js).
//
// There is no server on GitHub Pages. This script loads Python (Pyodide) and this app's own
// `habit_tracker` package into the browser, keeps the visitor's database in this browser's
// IndexedDB, and sets App.transport so every App.api call runs through the same WSGI app
// `habit-web` serves (habit_tracker.web.in_browser.handle). Each visitor has their own Habits,
// and nothing leaves their device.

(function () {
  "use strict";

  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
  const DATA = "/data";

  const note = document.createElement("div");
  note.className = "boot-note";
  note.setAttribute("role", "status");
  note.textContent = "Getting your habits ready…";

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error(`Couldn't load ${src}`));
      document.head.append(script);
    });
  }

  function sync(pyodide, fromStorage) {
    return new Promise((resolve, reject) => {
      pyodide.FS.syncfs(fromStorage, (error) => (error ? reject(error) : resolve()));
    });
  }

  async function boot() {
    document.body.append(note);
    if (navigator.storage && navigator.storage.persist) {
      navigator.storage.persist().catch(() => {});  // Ask the browser not to clear the Habits.
    }
    await loadScript(`${PYODIDE}pyodide.js`);
    const pyodide = await window.loadPyodide({indexURL: PYODIDE});
    const archive = await fetch("habit_tracker.zip", {cache: "no-cache"});
    if (!archive.ok) throw new Error("Couldn't load the app's code.");
    pyodide.unpackArchive(await archive.arrayBuffer(), "zip", {extractDir: "/home/pyodide/lib"});
    pyodide.FS.mkdirTree(DATA);
    pyodide.FS.mount(pyodide.FS.filesystems.IDBFS, {}, DATA);
    await sync(pyodide, true);
    await pyodide.loadPackage("sqlite3").catch(() => {});  // Bundled with Python in newer Pyodide.
    pyodide.runPython(`
import json, sys
sys.path.insert(0, "/home/pyodide/lib")
from habit_tracker.web.api import make_app
from habit_tracker.web.in_browser import handle

_app = make_app("${DATA}/habits.db")

def answer(method, path, body):
    return json.dumps(handle(_app, method, path, body))
`);
    return {pyodide, answer: pyodide.globals.get("answer")};
  }

  const ready = boot().then(
    (python) => { note.remove(); return python; },
    (error) => {
      note.textContent = "Couldn't start the app. Check your connection, then reload.";
      note.classList.add("boot-note--error");
      throw error;
    },
  );

  // Saves run one after another, so a slow save never overwrites a newer one.
  let saving = Promise.resolve();

  window.App.transport = async function (method, path, body) {
    let python;
    try {
      python = await ready;
    } catch (error) {
      throw new Error("Couldn't start the app. Check your connection, then reload.");
    }
    const [status, text] = JSON.parse(python.answer(method, path, body === undefined ? null : body));
    if (method !== "GET" && status < 400) {
      saving = saving.then(() => sync(python.pyodide, false)).catch(() => {});
      await saving;
    }
    return new Response(text, {status, headers: {"Content-Type": "application/json"}});
  };
})();
