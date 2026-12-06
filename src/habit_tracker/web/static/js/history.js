// The History tab: past Days' Daily Reports and backfilling (ticket 06).
// Reuse App.today.cards(rows) to draw a Day's cards.

(function () {
  "use strict";

  const {el} = App.ui;

  function load(panel) {
    panel.replaceChildren(
      el("h1", {class: "page-title"}, "History"),
      App.ui.emptyState({
        art: "📅",
        title: "Coming soon",
        text: "Looking back over past days, and filling in ones you missed, is on its way.",
      }));
  }

  App.registerTab("history", {load});
})();
