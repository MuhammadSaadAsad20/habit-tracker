// The Habits tab: the list of Habits and the add sheet (ticket 04), editing (ticket 05).
// load(panel, {add: true}) should open the add sheet straight away (Today's empty state asks for it).

(function () {
  "use strict";

  const {el} = App.ui;

  function load(panel) {
    panel.replaceChildren(
      el("h1", {class: "page-title"}, "Habits"),
      el("div", {class: "coming-soon"},
        App.ui.emptyState({
          art: "🌈",
          title: "Coming soon",
          text: "Adding and editing Habits here is on its way. For now, add them with the habit command on your PC.",
        })));
  }

  App.registerTab("habits", {load});
})();
