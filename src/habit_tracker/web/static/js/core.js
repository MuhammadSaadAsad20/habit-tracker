// core: the App namespace and the JSON API client. Screens and the router live in js/router.js.
//
// App.api.get/post/patch/delete(path, body) resolve to the JSON reply, or reject
// with an Error whose message is the server's {"error": ...} text; `archivedHabitId` is set when
// a record was refused because that Habit is Archived (App.ui.error then offers Restore), and
// `field` names the Add / Edit form field a refusal is about ("name", "weekdays", ...), when it is one.
// App.api.busy() is true while any request is in flight (the router never reloads then).
// App.transport(method, path, bodyText), when set (only by the published site's js/in-browser.js),
// answers in place of fetch with a Response.

(function () {
  "use strict";

  let inFlight = 0;
  const tracked = (promise) => {
    inFlight += 1;
    return promise.finally(() => { inFlight -= 1; });
  };

  const App = {
    api: {
      get: (path) => tracked(request("GET", path)),
      post: (path, body) => tracked(request("POST", path, body)),
      patch: (path, body) => tracked(request("PATCH", path, body)),
      delete: (path, body) => tracked(request("DELETE", path, body)),
      busy: () => inFlight > 0,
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
    if (App.transport) {
      // The published site: the app runs inside this browser, so there's no server to reach.
      response = await App.transport(method, path, options.body);
    } else {
      try {
        response = await fetch(path, options);
      } catch (error) {
        throw new Error("Can't reach the habit server. Is it still running on your PC?");
      }
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(data.error || `Something went wrong (${response.status}).`);
      error.archivedHabitId = data.archived_habit_id || null;
      error.field = data.field || null;  // the Add / Edit form field a refusal is about
      throw error;
    }
    return data;
  }

  window.App = App;
})();
