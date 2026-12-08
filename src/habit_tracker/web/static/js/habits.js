// The Habits screen (#/habits): every Habit from GET /api/habits, Active then Archived, to manage.
//
// Each row shows its icon, name and Schedule (worded as `habit list` words it), a chevron and a ⋯
// menu (Edit, Archive or Restore, Delete…); long-press opens the same menu. Tapping a row opens its
// Habit detail (#/habit/<id>). Archived rows also have an inline Restore pill.
//
//   App.habits.add()      open the Add dialog (js/habit-form.js); the floating + and empty states call it
//   App.habits.menuItems(habit, archived)   the ⋯ menu's items for a GET /api/habits row
//
// Archive, Restore and the Delete confirmation are js/habit-edit.js's (App.habits.archive, restore,
// confirmDelete). Redraws keep focus on the same control of the same Habit.

(function () {
  "use strict";

  const {el, icon, glyph, menuButton} = App.ui;

  async function load(panel) {
    let habits;
    try {
      habits = await App.api.get("/api/habits");
    } catch (err) {
      App.ui.error(err);
      if (panel.querySelector(".skeleton")) panel.replaceChildren(...failed());
      return;
    }
    const focused = focusKey(panel);
    panel.replaceChildren(...draw(habits));
    if (focused) refocus(panel, focused);
  }

  function draw(habits) {
    const {active, archived} = habits;
    const total = active.length + archived.length;
    const counts = [`${active.length} active`, archived.length ? `${archived.length} archived` : null].filter(Boolean).join(" · ");
    const header = el("div", {class: "screen-head habits-head"},
      el("div", {class: "habits-head-text"},
        el("h1", {class: "title"}, "Habits"),
        total ? el("p", {class: "habits-count"}, counts) : null));
    if (!total) {
      return [header, App.ui.emptyState({
        icon: "list-checks",
        title: "No Habits yet",
        text: "Give one a name and a Schedule, and it shows up on Today.",
        button: {label: "Add your first habit", icon: "plus", run: add},
      })];
    }
    const parts = [header];
    if (active.length) {
      parts.push(el("h2", {class: "section-title"}, "Active"), list(active, false));
    } else {
      parts.push(el("div", {class: "habits-all-archived glass-card"},
        el("p", {}, "Every Habit is Archived, so Today is empty."),
        App.ui.button({label: "Add a habit", icon: "plus", variant: "secondary", onclick: add})));
    }
    if (archived.length) {
      parts.push(
        el("h2", {class: "section-title"}, "Archived"),
        el("p", {class: "habits-note"}, "Off Today, history kept. Restore one to pick its Streak up again."),
        list(archived, true));
    }
    return parts;
  }

  function list(habits, archived) {
    return el("ul", {class: `habit-list glass-card${archived ? " is-archived" : ""}`},
      habits.map((habit) => item(habit, archived)));
  }

  function item(habit, archived) {
    const items = () => menuItems(habit, archived);
    const link = el("a", {class: "habit-row-link", href: `#/habit/${habit.id}`, dataset: {focusKey: `open:${habit.id}`},
      style: App.ui.gemStyle(habit.colour)},
    glyph(habit, {size: 44}),
    el("span", {class: "habit-row-link-body"},
      el("span", {class: "habit-row-link-name"}, habit.name),
      el("span", {class: "habit-row-link-schedule"}, habit.description),
      archived ? el("span", {class: "visually-hidden"}, ", Archived") : null),
    icon("chevron-right", {className: "habit-row-link-chevron"}));
    App.ui.longPress(link, (point) => App.ui.menu(point, items()));

    const more = menuButton({label: `More for ${habit.name}`, items});
    more.dataset.focusKey = `more:${habit.id}`;
    const restore = archived
      ? el("button", {type: "button", class: "restore-pill", "aria-label": `Restore ${habit.name}`,
        dataset: {focusKey: `restore:${habit.id}`}, onclick: (event) => {
          const pill = event.currentTarget;
          pill.disabled = true;
          Promise.resolve(App.habits.restore(habit)).finally(() => { pill.disabled = false; });
        }}, icon("archive-arrow-up", {size: "sm"}), el("span", {}, "Restore"))
      : null;
    return el("li", {class: "habit-item", dataset: {habitId: String(habit.id)}}, link, more, restore);
  }

  function menuItems(habit, archived) {
    return [
      {label: "Edit", icon: "pencil", run: () => App.habitForm.open({habit})},
      archived
        ? {label: "Restore", icon: "archive-arrow-up", run: () => App.habits.restore(habit)}
        : {label: "Archive", icon: "archive", run: () => App.habits.archive(habit).catch(App.ui.error)},
      "divider",
      {label: "Delete…", icon: "trash", danger: true, run: () => (App.habits.confirmDelete
        ? App.habits.confirmDelete(habit, () => {}, {archived}) : App.go(`#/habit/${habit.id}`))},
    ];
  }

  function failed() {
    return [
      el("div", {class: "screen-head"}, el("h1", {class: "title"}, "Habits")),
      App.ui.emptyState({icon: "triangle-exclamation-point", title: "Couldn't load your Habits",
        text: "Check the habit server is still running on your PC.",
        button: {label: "Try again", icon: "rotate-ccw-clock", run: () => App.reload()}}),
    ];
  }

  // Keep focus across a redraw: on the same control of the same Habit, else on that Habit's row.
  function focusKey(panel) {
    const active = document.activeElement;
    return active && panel.contains(active) && active.dataset ? active.dataset.focusKey || null : null;
  }

  function refocus(panel, key) {
    const id = key.split(":")[1];
    const target = panel.querySelector(`[data-focus-key="${CSS.escape(key)}"]`)
      || panel.querySelector(`[data-focus-key="open:${CSS.escape(id)}"]`);
    if (target) target.focus({preventScroll: true});
  }

  function add() {
    return App.habitForm.open();
  }

  App.habits = Object.assign(App.habits || {}, {add, menuItems});
  App.onFab(add);
  App.registerScreen("habits", {tab: "habits", fab: true, skeleton: "list", title: "Habits", load});
})();
