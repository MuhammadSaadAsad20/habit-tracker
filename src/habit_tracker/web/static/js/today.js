// The Today screen (#/today): today's Daily Report from GET /api/report as a hero with a multi-ring
// and one glass card per Habit. The API words everything (progress, streak, counter); this file only
// draws it. Ticket 04 redesigns this screen; the pieces it shares:
//
//   App.today.card(row)      one Habit card (also used by Insights' Day view); a row with `day` acts on that Day
//   App.today.cards(rows)    a list of cards
//   App.today.actions(row)   the ⋯ menu items for a card (Log entry, View entries, Edit, Archive, Delete)
//
// Redraws after a change patch the panel without replaying any entrance and keep the hero ring sweeping.

(function () {
  "use strict";

  const {el, icon, glyph, card: glassCard, multiRing, ring, menuButton, longPress} = App.ui;
  let entered = false;  // the cards rise in once per visit, never on refreshes

  async function load(panel) {
    let report;
    try {
      report = await App.api.get("/api/report");
    } catch (err) {
      App.ui.error(err);
      return;
    }
    const before = ringFractions(panel);
    panel.classList.toggle("is-entering", !entered);
    entered = true;
    keepFocus(panel, () => panel.replaceChildren(...draw(report)));
    sweep(panel, before);
  }

  function draw(report) {
    if (report.empty) {
      return [
        hero(report),
        App.ui.emptyState({
          icon: "sparkles",
          title: report.empty_message,
          text: "Add your first habit and it appears here, ready to check off.",
          button: {label: "Add a habit", icon: "plus", run: () => App.habits.add()},
        }),
      ];
    }
    const parts = [hero(report)];
    if (report.due.length) parts.push(cards(report.due));
    else parts.push(el("p", {class: "all-not-due muted"}, "Nothing is due today."));
    if (report.not_due.length) {
      parts.push(el("h2", {class: "section-title"}, "Not due today"));
      parts.push(cards(report.not_due, true));
    }
    return parts;
  }

  function hero(report) {
    const rings = report.due.slice(0, 6).map((row) => ({fraction: fractionOf(row), gem: row.colour}));
    const centre = report.due_count
      ? el("div", {class: "hero-count"},
        el("span", {class: "hero-count-number num"}, String(report.done_count)),
        el("span", {class: "hero-count-of"}, `of ${report.due_count}`))
      : null;
    return el("header", {class: "hero"},
      el("div", {class: "hero-text"},
        el("p", {class: "eyebrow"}, "Today"),
        el("h1", {class: "hero-date display"}, report.heading),
        el("p", {class: "hero-cheer muted"}, cheer(report))),
      report.due_count
        ? multiRing({rings: rings.length ? rings : [{fraction: 0}], size: 136, label: report.counter, centre})
        : null);
  }

  function fractionOf(row) {
    if (row.done) return 1;
    return row.goal_fraction === null || row.goal_fraction === undefined ? 0 : row.goal_fraction;
  }

  function cheer(report) {
    if (report.empty) return "A clean slate.";
    if (!report.due_count) return "A free day.";
    const left = report.due_count - report.done_count;
    if (!left) return "Everything done. Well kept.";
    if (!report.done_count) return `${left} to go today.`;
    return `${left} to go. Keep going.`;
  }

  function cards(rows, notDue = false) {
    return el("ul", {class: `card-list${notDue ? " is-not-due" : ""}`}, rows.map((row) => el("li", {}, card(row, {notDue}))));
  }

  function card(row, {notDue = false} = {}) {
    const node = glassCard({interactive: false, glowing: row.done, gem: row.colour,
      className: `habit-card${row.done ? " is-done" : ""}`, attrs: {dataset: {habit: row.name}}},
    glyph(row),
    el("div", {class: "habit-body"},
      el("h3", {class: "habit-name"}, row.name),
      el("div", {class: "habit-meta"},
        row.progress ? progressPart(row) : null,
        row.streak_count ? el("span", {class: "streak", title: row.streak}, icon("flame", {size: "sm"}),
          el("span", {class: "num"}, String(row.streak_count)), el("span", {class: "visually-hidden"}, row.streak)) : null,
        notDue ? el("span", {class: "habit-badge"}, "Not due") : null)),
    el("div", {class: "habit-actions"},
      menuButton({label: `More for ${row.name}`, items: () => actions(row)}),
      row.measured ? App.entries.button(row) : checkButton(row)));
    longPress(node, (point) => App.ui.menu(point, actions(row)));
    return node;
  }

  // The ⋯ menu (and long-press) for a card.
  function actions(row) {
    const items = [];
    if (row.measured) {
      items.push({label: "Log entry", icon: "plus", run: () => App.entries.record(row)});
      items.push({label: "View entries", icon: "list-checks", run: () => App.entries.list(row, row.day)});
    }
    items.push({label: "Edit", icon: "pencil", run: () => App.habits.editNamed(row.name)});
    items.push({label: "Archive", icon: "archive", run: () => App.habits.archiveNamed(row.name)});
    items.push("divider");
    items.push({label: "Delete…", icon: "trash", danger: true, run: () => App.habits.deleteNamed(row.name)});
    return items;
  }

  // Tap to check in, tap again to uncheck.
  function checkButton(row) {
    return el("button", {
      type: "button",
      class: "check-button",
      "aria-pressed": row.done ? "true" : "false",
      "aria-label": row.done ? `${row.name} is done. Tap to undo.` : `Check in ${row.name}`,
      onclick: (event) => toggle(row, event.currentTarget),
    }, icon("check", {size: "lg"}));
  }

  async function toggle(row, button) {
    if (button.disabled) return;
    const panel = button.closest(".screen");
    const cardNode = button.closest(".habit-card");
    const checking = !row.done;
    button.disabled = true;
    App.ui.buzz();
    cardNode.classList.toggle("is-done", checking);  // look done at once; the reply confirms it
    let reply;
    try {
      reply = await App.api.post(checking ? "/api/checkin" : "/api/uncheck", {habit: row.name, day: row.day});
    } catch (err) {
      cardNode.classList.toggle("is-done", !checking);
      button.disabled = false;
      App.ui.error(err);
      return;
    }
    if (App.current === "today") settle(panel, reply.report, row.name);
    else await App.history.settle(row.name);  // Insights redraws its Day
    App.ui.toast(reply.message);
    if (checking) allDone(reply.report);
  }

  // Redraw after a tap without replaying the entrance; sweep the ring and keep focus on the same control.
  function settle(panel, report, name) {
    const before = ringFractions(panel);
    panel.classList.remove("is-entering");
    keepFocus(panel, () => panel.replaceChildren(...draw(report)));
    const changed = [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habit === name);
    if (changed) changed.classList.add("just-changed");
    sweep(panel, before);
  }

  function allDone(report) {
    if (report && report.all_done) App.ui.celebrate(report.is_today ? "Everything done today" : "Everything done that Day");
  }

  // Restore focus to the same control of the same card after the panel is redrawn.
  function keepFocus(panel, redraw) {
    const active = document.activeElement;
    const cardNode = active && panel.contains(active) ? active.closest(".habit-card") : null;
    const key = cardNode ? cardNode.dataset.habit : null;
    const role = active && active.classList ? [...active.classList].find((c) => /button|plus/.test(c)) : null;
    redraw();
    if (!key) return;
    const again = [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habit === key);
    const target = again && (role ? again.querySelector(`.${role}`) : null);
    if (target) target.focus({preventScroll: true});
  }

  function ringFractions(panel) {
    const fills = panel.querySelectorAll(".hero .ring-fill");
    return fills.length ? [...fills].map((fill) => 1 - Number(fill.getAttribute("stroke-dashoffset")) / Number(fill.dataset.length)) : null;
  }

  // Start the new hero ring where the old one was, then let it sweep to where it is now.
  function sweep(panel, before) {
    const ringNode = panel.querySelector(".hero .ring");
    if (!ringNode) return;
    const target = [...ringNode.querySelectorAll(".ring-fill")].map((fill) =>
      1 - Number(fill.getAttribute("stroke-dashoffset")) / Number(fill.dataset.length));
    App.ui.setRing(ringNode, before || target.map(() => 0));
    ringNode.getBoundingClientRect();
    requestAnimationFrame(() => requestAnimationFrame(() => App.ui.setRing(ringNode, target)));
  }

  // A measured card's progress opens that Day's Entries; it is a real button for keyboards.
  function progressPart(row) {
    if (!row.measured) return el("span", {class: "habit-progress"}, row.progress);
    return el("button", {type: "button", class: "habit-progress is-tappable",
      "aria-label": `${row.progress}: show ${row.day ? "that Day's" : "today's"} Entries`,
      onclick: (event) => { event.stopPropagation(); App.entries.list(row, row.day); }},
    row.goal_fraction === null || row.goal_fraction === undefined ? null
      : ring({fraction: row.done ? 1 : row.goal_fraction, size: 18, stroke: 2.5, gem: row.colour}),
    el("span", {}, row.progress));
  }

  App.today = {card, cards, actions, allDone};
  App.registerScreen("today", {tab: "today", fab: true, skeleton: "today", title: "Today", load});
})();
