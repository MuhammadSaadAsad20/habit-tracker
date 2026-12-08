// The Habit detail screen (#/habit/<id>): a pushed screen with a back arrow. This is the shell
// ticket 05 fills in (stats, heatmap, Entries); for now it shows the Habit's header and its Manage
// actions, found by `id` in GET /api/habits (ticket 02 adds the ids).
//
//   App.go(`#/habit/${habit.id}`)  opens it from anywhere

(function () {
  "use strict";

  const {el, glyph, iconButton, menuButton, button} = App.ui;

  async function load(panel, {params}) {
    let habits;
    try {
      habits = await App.api.get("/api/habits");
    } catch (err) {
      App.ui.error(err);
      return;
    }
    const archived = habits.archived.some((habit) => String(habit.id) === params.id);
    const habit = [...habits.active, ...habits.archived].find((one) => String(one.id) === params.id);
    panel.replaceChildren(...(habit ? draw(habit, archived) : missing()));
  }

  function backBar(title, extra = null) {
    return el("div", {class: "back-bar"},
      iconButton({icon: "chevron-left", label: "Back", onclick: () => App.back("#/habits")}),
      el("span", {class: "back-bar-title"}, title),
      extra);
  }

  function manageItems(habit, archived) {
    return [
      {label: "Edit", icon: "pencil", run: () => App.habits.edit(habit, {archived})},
      archived
        ? {label: "Restore", icon: "archive-arrow-up", run: () => App.habits.restore(habit.name)}
        : {label: "Archive", icon: "archive", run: () => App.habits.archive(habit)},
      "divider",
      {label: "Delete…", icon: "trash", danger: true, run: () => App.habits.confirmDelete(habit)},
    ];
  }

  function draw(habit, archived) {
    return [
      backBar("", menuButton({label: `More for ${habit.name}`, items: () => manageItems(habit, archived)})),
      el("header", {class: "detail-head", style: App.ui.gemStyle(habit.colour)},
        glyph(habit, {size: 64}),
        el("h1", {class: "detail-name title"}, habit.name),
        el("p", {class: "muted"}, habit.description),
        archived ? el("p", {class: "habit-badge"}, "Archived") : null),
      el("h2", {class: "section-title"}, "Manage"),
      el("div", {class: "detail-manage glass-card"},
        manageItems(habit, archived).filter((item) => item !== "divider").map((item) =>
          button({label: item.label, icon: item.icon, variant: item.danger ? "danger-quiet" : "quiet",
            className: "detail-manage-item", onclick: item.run}))),
    ];
  }

  function missing() {
    return [
      backBar(""),
      App.ui.emptyState({icon: "search", title: "This Habit isn't here", text: "It may have been deleted.",
        button: {label: "Go to Habits", run: () => App.go("#/habits")}}),
    ];
  }

  App.registerScreen("habit", {tab: "habits", fab: false, skeleton: "detail", title: "Habit", load});
})();
