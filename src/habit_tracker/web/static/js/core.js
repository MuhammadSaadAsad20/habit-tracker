// core: the App namespace, the JSON API client and the tabs.
//
// Each tab's script registers itself:
//
//   App.registerTab("habits", {
//     load(panel, options) { ... },  // draw the tab into its <section>; called on every show
//   });
//
// App.show("habits", {add: true}) switches tab (options are passed to load).
// App.reload() reloads the current tab; it happens when the page becomes visible again.
// App.api.get/post/patch/delete(path, body) resolve to the JSON reply, or reject
// with an Error whose message is the server's {"error": ...} text; `archivedHabit` is set when
// a record was refused because that Habit is Archived (App.ui.error then offers Restore).

(function () {
  "use strict";

  const tabs = {};

  const App = {
    current: null,

    registerTab(name, tab) {
      tabs[name] = tab;
    },

    show(name, options = {}) {
      const tab = tabs[name];
      if (!tab) return;
      App.current = name;
      document.querySelectorAll(".tab-panel").forEach((panel) => {
        panel.hidden = panel.dataset.tab !== name;
      });
      document.querySelectorAll(".tab-button").forEach((button) => {
        if (button.dataset.tab === name) button.setAttribute("aria-current", "page");
        else button.removeAttribute("aria-current");
      });
      window.scrollTo(0, 0);
      return tab.load(App.panel(name), options);
    },

    reload() {
      const tab = tabs[App.current];
      if (tab) return tab.load(App.panel(App.current), {reload: true});
    },

    panel(name) {
      return document.getElementById(`tab-${name}`);
    },

    api: {
      get: (path) => request("GET", path),
      post: (path, body) => request("POST", path, body),
      patch: (path, body) => request("PATCH", path, body),
      delete: (path, body) => request("DELETE", path, body),
    },
  };

  async function request(method, path, body) {
    const options = {method, headers: {Accept: "application/json"}};
    if (method !== "GET") {
      // The server takes changes only as JSON, even body-less ones such as a delete.
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body === undefined ? {} : body);
    }
    let response;
    try {
      response = await fetch(path, options);
    } catch (error) {
      throw new Error("Can't reach the habit server. Is it still running on your PC?");
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(data.error || `Something went wrong (${response.status}).`);
      error.archivedHabit = data.archived_habit || null;
      throw error;
    }
    return data;
  }

  window.App = App;
})();
