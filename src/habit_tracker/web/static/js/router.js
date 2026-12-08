// router: the hash routes, the screens, the tab bar, the floating + and when to reload.
//
// Routes (the address bar and the back button follow them):
//   #/today          screen "today"      #/habit/<id>   screen "habit"   (params.id)
//   #/habits         screen "habits"     #/insights     screen "insights"
//   #/day/<date>     screen "insights"   (params.date, YYYY-MM-DD: the Day view inside Insights)
// Anything else goes to #/today.
//
// One module per screen registers itself:
//
//   App.registerScreen("habits", {
//     tab: "habits",            // which tab is lit (null for none)
//     fab: true,                // show the floating + (Add habit)
//     skeleton: "list",         // App.ui.skeleton kind shown on its first load
//     title: "Habits",          // the document title
//     load(panel, {params, reload}) { ... },  // draw into its <section>; reload is true for a refresh
//   });
//
//   App.go("#/habit/3")     navigate (pushes history, so Back returns)
//   App.back("#/habits")    go back if there is history, else to the fallback
//   App.reload()            redraw the current screen in place (after a change); returns a promise
//   App.current             the current screen's name;  App.params its params
//   App.panel(name)         a screen's <section>
//   App.onFab(fn)           what the floating + does (habits.js sets "open Add habit")
//
// Reload policy: the screen redraws by itself only when the Day changes (checked every 30s) or the
// tab becomes visible again, and never while a request is in flight, focus is in a text field or a
// dialog is open (it waits and tries again).

(function () {
  "use strict";

  const {el} = App.ui;
  const screens = {};
  const ROUTES = [
    [/^#\/today$/, "today", []],
    [/^#\/habits$/, "habits", []],
    [/^#\/habit\/(\d+)$/, "habit", ["id"]],
    [/^#\/insights$/, "insights", []],
    [/^#\/day\/(\d{4}-\d{2}-\d{2})$/, "insights", ["date"]],
  ];
  let fabAction = null;
  let loadedOn = null;
  let pending = false;
  let navigated = false;

  App.current = null;
  App.params = {};

  App.registerScreen = (name, screen) => {
    const panel = el("section", {class: "screen", id: `screen-${name}`, "aria-label": screen.title || name,
      tabindex: "-1", hidden: true});
    document.querySelector(".app").append(panel);
    screens[name] = {...screen, panel};
  };

  App.panel = (name) => screens[name] && screens[name].panel;
  App.go = (hash) => {
    if (location.hash === hash) render();
    else location.hash = hash;
  };
  App.back = (fallback = "#/today") => {
    if (navigated && history.length > 1) history.back();
    else App.go(fallback);
  };
  App.onFab = (fn) => { fabAction = fn; };

  App.reload = () => {
    const screen = screens[App.current];
    if (!screen) return Promise.resolve();
    loadedOn = today();
    return Promise.resolve(screen.load(screen.panel, {params: App.params, reload: true}));
  };

  function match(hash) {
    for (const [pattern, name, keys] of ROUTES) {
      const found = pattern.exec(hash);
      if (found) return {name, params: Object.fromEntries(keys.map((key, i) => [key, found[i + 1]]))};
    }
    return null;
  }

  function render() {
    const route = match(location.hash);
    if (!route || !screens[route.name]) {
      history.replaceState(null, "", "#/today");
      render();
      return;
    }
    const screen = screens[route.name];
    const switching = App.current !== route.name || JSON.stringify(App.params) !== JSON.stringify(route.params);
    App.current = route.name;
    App.params = route.params;
    for (const [name, other] of Object.entries(screens)) other.panel.hidden = name !== route.name;
    document.querySelectorAll(".tab").forEach((tab) => {
      if (tab.dataset.tab === screen.tab) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    });
    document.querySelector(".fab").hidden = !screen.fab;
    document.body.classList.toggle("has-fab", Boolean(screen.fab));
    document.title = !screen.title || screen.title === "Habits" ? "Habits" : `${screen.title} · Habits`;
    if (switching) window.scrollTo(0, 0);
    if (!screen.panel.childElementCount) screen.panel.replaceChildren(App.ui.skeleton(screen.skeleton));
    loadedOn = today();
    const loading = Promise.resolve(screen.load(screen.panel, {params: route.params, reload: false}));
    // After a navigation, put screen readers at the top of the new screen.
    if (navigated && switching) loading.then(() => {
      if (!screen.panel.contains(document.activeElement)) screen.panel.focus({preventScroll: true});
    });
  }

  function today() {
    const now = new Date();
    return `${now.getFullYear()}-${now.getMonth() + 1}-${now.getDate()}`;
  }

  function quiet() {
    const active = document.activeElement;
    const typing = active && active.matches && active.matches("input, textarea, select, [contenteditable]");
    return !App.api.busy() && !typing && !App.ui.dialogOpen();
  }

  function reloadWhenQuiet() {
    pending = true;
    if (!quiet()) return;  // the timer below tries again
    pending = false;
    App.reload();
  }

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") reloadWhenQuiet();
  });
  setInterval(() => {
    if (document.visibilityState !== "visible") return;
    if (pending || loadedOn !== today()) reloadWhenQuiet();
  }, 30 * 1000);
  setInterval(() => { if (pending) reloadWhenQuiet(); }, 2000);

  window.addEventListener("hashchange", () => { navigated = true; render(); });
  document.querySelector(".fab").addEventListener("click", () => { if (fabAction) fabAction(); });

  App.start = render;
})();
