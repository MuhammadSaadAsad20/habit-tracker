// The Today screen (#/today): today's Daily Report from GET /api/report as a hero with a multi-ring
// and one glass card per Habit. The API words everything (progress, streak, counter); this file only
// draws it. The pieces it shares:
//
//   App.today.card(row)      one Habit card (also used by Insights' Day view); a row with `day` acts on that Day
//   App.today.cards(rows)    a list of cards
//   App.today.actions(row)   the ⋯ menu items for a card (Log entry, View entries, Edit, Archive, Delete)
//   App.today.allDone(report)  the bloom, when the server's report says every due Habit is Done
//   App.today.draw(report)   the hero and cards for a report (Insights' Day view draws a past Day with it)
//   App.today.patch(from, to), App.today.keepFocus(panel, redraw)   the keyed in-place redraw
//
// A card is keyed by its Habit's id (data-key) and carries its report row as `node.row`; every
// handler reads the row from its card at the time of the tap, so a redraw can patch cards in place.
// Redraws after a change patch the panel (keyed, attribute by attribute): focus stays where it was,
// nothing replays its entrance, and the hero's rings sweep from where they were to where they are.

(function () {
  "use strict";

  const {el, icon, glyph, card: glassCard, multiRing, ring, menuButton, longPress} = App.ui;
  const HINT_KEY = "habits.today-hint-seen";
  const MAX_RINGS = 8;
  let entered = false;  // the cards rise in once per visit, never on refreshes

  async function load(panel) {
    let report;
    try {
      report = await App.api.get("/api/report");
    } catch (err) {
      App.ui.error(err);
      return;
    }
    show(panel, report);
  }

  // The first draw replaces the skeleton (and rises in); every later one patches in place.
  function show(panel, report) {
    const root = panel.querySelector(":scope > .today");
    const next = el("div", {class: "today"}, draw(report));
    if (!root) {
      panel.classList.toggle("is-entering", !entered);
      entered = true;
      panel.replaceChildren(next);
      sweep(panel, null);
      return;
    }
    panel.classList.remove("is-entering");
    keepFocus(panel, () => patch(root, next));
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
    const past = report.is_today === false;  // Insights' Day view draws a past Day with these cards
    if (report.due.length) {
      if (!past) parts.push(hint());
      parts.push(cards(report.due));
    } else {
      parts.push(el("p", {class: "all-not-due muted", "data-key": "free"},
        past ? "Nothing was due that Day." : "Nothing is due today. Enjoy the free day."));
    }
    if (report.not_due.length) {
      parts.push(el("h2", {class: "section-title", "data-key": "not-due-title"}, past ? "Not due that Day" : "Not due today"));
      parts.push(cards(report.not_due, true));
    }
    return parts;
  }

  // Hero ---------------------------------------------------------------------------------------------

  function hero(report) {
    const rings = report.due.slice(0, MAX_RINGS).map((row) => ({fraction: fractionOf(row), gem: row.colour}));
    const centre = report.due_count
      ? el("div", {class: "hero-count"},
        el("span", {class: "hero-count-number num"}, String(report.done_count)),
        el("span", {class: "hero-count-of"}, `of ${report.due_count}`))
      : null;
    return el("header", {class: `hero${report.all_done ? " is-complete" : ""}`, "data-key": "hero"},
      el("div", {class: "hero-text"},
        el("p", {class: "eyebrow"}, report.is_today === false ? "Looking back" : "Today"),
        el("h1", {class: "hero-date display"}, report.heading),
        el("p", {class: "hero-cheer"}, cheer(report))),
      report.due_count
        ? el("div", {class: "hero-ring", "data-key": `rings-${rings.length}`},
          multiRing({rings, size: 148, label: `${report.done_count} of ${report.due_count} done`, centre,
            // Many Habits: thinner rings, so the count in the middle keeps its room.
            ...(rings.length > 4 ? {stroke: 4, gap: 2.5} : {})}))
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
    if (report.is_today === false) return left ? `${left} not done. Tap to fill in what you missed.` : "Everything done that Day.";
    if (!left) return "Everything done. Well kept.";
    if (!report.done_count) return `${left} to go today.`;
    return `${left} to go. Keep going.`;
  }

  // The one-time hint, until it is closed or the first check-in or Entry lands.
  function hint() {
    if (hintSeen()) return null;
    return el("p", {class: "today-hint", "data-key": "hint"},
      icon("sparkles", {size: "sm"}),
      el("span", {class: "today-hint-text"}, "Tap ○ to complete · ⋯ for more"),
      el("button", {type: "button", class: "today-hint-close", "aria-label": "Got it, hide this tip",
        onclick: (event) => { const node = event.currentTarget.closest(".today-hint"); seeHint(); node.remove(); }},
      icon("x", {size: "sm"})));
  }

  function hintSeen() {
    try { return localStorage.getItem(HINT_KEY) === "1"; } catch (err) { return false; }
  }

  function seeHint() {
    try { localStorage.setItem(HINT_KEY, "1"); } catch (err) { /* private mode: it shows again next time */ }
  }

  // Cards ------------------------------------------------------------------------------------------

  function cards(rows, notDue = false) {
    return el("ul", {class: `card-list${notDue ? " is-not-due" : ""}`, "data-key": notDue ? "not-due" : "due"},
      rows.map((row) => el("li", {"data-key": keyOf(row)}, card(row, {notDue}))));
  }

  function keyOf(row) {
    return row.id === undefined || row.id === null ? `name:${row.name}` : `id:${row.id}`;
  }

  // The card's row as it is now (a patch updates node.row; handlers never keep an old one).
  function rowOf(node) {
    const cardNode = node.closest(".habit-card");
    return cardNode && cardNode.row;
  }

  function card(row, {notDue = false} = {}) {
    const href = row.id === undefined || row.id === null ? null : `#/habit/${row.id}`;
    const more = menuButton({label: `More for ${row.name}`, items: () => actions(rowOf(more) || row)});
    const node = glassCard({interactive: Boolean(href), glowing: false, gem: row.colour,
      className: `habit-card${row.done ? " is-done" : ""}${notDue ? " is-not-due" : ""}`,
      attrs: {dataset: {habit: row.name, key: keyOf(row)}}},
    glyph(row),
    el("div", {class: "habit-body"},
      el("h3", {class: "habit-name"},
        href ? el("a", {class: "habit-link", href, "aria-label": `${row.name}: details`}, row.name) : row.name),
      el("div", {class: "habit-meta"},
        row.progress ? progressPart(row) : null,
        row.streak_count ? el("span", {class: "streak", title: row.streak}, icon("flame", {size: "sm"}),
          el("span", {class: "num"}, String(row.streak_count)), el("span", {class: "visually-hidden"}, row.streak)) : null,
        notDue ? el("span", {class: "habit-badge"}, "Not due") : null)),
    el("div", {class: "habit-actions"},
      more,
      row.measured ? App.entries.button(row) : checkButton(row)));
    node.row = row;
    longPress(node, (point) => App.ui.menu(point, actions(node.row)));
    return node;
  }

  // The ⋯ menu (and long-press) for a card.
  function actions(row) {
    const items = [];
    if (row.measured) {
      items.push({label: "Log entry", icon: "plus", run: () => App.entries.record(row)});
      items.push({label: "View entries", icon: "list-checks", run: () => App.entries.list(row, row.day)});
    }
    items.push({label: "Edit", icon: "pencil", run: () => App.habits.editNamed(row)});
    items.push({label: "Archive", icon: "archive", run: () => App.habits.archiveNamed(row)});
    items.push("divider");
    items.push({label: "Delete…", icon: "trash", danger: true, run: () => App.habits.deleteNamed(row)});
    return items;
  }

  // Tap to check in, tap again to uncheck.
  function checkButton(row) {
    return el("button", {
      type: "button",
      class: "check-button",
      "aria-pressed": row.done ? "true" : "false",
      "aria-label": row.done ? `${row.name} is done. Tap to undo.` : `Check in ${row.name}`,
      onclick: (event) => toggle(rowOf(event.currentTarget) || row, event.currentTarget),
    }, icon("check", {size: "lg"}));
  }

  async function toggle(row, button) {
    // Busy, not disabled: disabling the focused button would drop focus to the page.
    if (button.getAttribute("aria-busy") === "true") return;
    const panel = button.closest(".screen");
    const cardNode = button.closest(".habit-card");
    const checking = !row.done;
    button.setAttribute("aria-busy", "true");
    App.ui.buzz();
    cardNode.classList.toggle("is-done", checking);  // look done at once; the reply confirms it
    let reply;
    try {
      reply = await App.api.post(checking ? "/api/checkin" : "/api/uncheck", {habit: row.name, day: row.day});
    } catch (err) {
      cardNode.classList.toggle("is-done", !checking);
      button.removeAttribute("aria-busy");
      App.ui.error(err);
      return;
    }
    button.removeAttribute("aria-busy");
    if (checking) seeHint();
    if (App.current === "today") settle(panel, reply.report, row);
    else await App.history.settle(row.name);  // Insights redraws its Day
    App.ui.toast(reply.message, {action: {label: "Undo", run: () => undoToggle(row, checking)}});
    if (checking) allDone(reply.report);
  }

  // The toast's Undo: the opposite tap, on the same Day.
  async function undoToggle(row, checked) {
    try {
      const reply = await App.api.post(checked ? "/api/uncheck" : "/api/checkin", {habit: row.name, day: row.day});
      if (App.current === "today") settle(App.panel("today"), reply.report, row);
      else await App.history.settle(row.name);
      App.ui.toast(reply.message);
    } catch (err) {
      App.ui.error(err);
    }
  }

  // Patch after a tap and pop the changed card's control.
  function settle(panel, report, row) {
    if (!panel) return;
    show(panel, report);
    const changed = panel.querySelector(`.habit-card[data-key="${CSS.escape(keyOf(row))}"]`);
    if (changed) pop(changed);
  }

  function pop(cardNode) {
    cardNode.classList.remove("just-changed");
    void cardNode.offsetWidth;  // restart the pop
    cardNode.classList.add("just-changed");
  }

  function allDone(report) {
    if (report && report.all_done) App.ui.celebrate(report.is_today ? "Everything done today" : "Everything done that Day");
  }

  // Keyed patching -------------------------------------------------------------------------------

  // Make `from` look like `to`, keeping every node that matches (same tag, same data-key), so focus,
  // listeners and running transitions survive. Properties named in CARRIED (the card's row) follow.
  const CARRIED = ["row"];

  function patch(from, to) {
    if (from.nodeType !== to.nodeType || from.nodeName !== to.nodeName || keyAttr(from) !== keyAttr(to)) {
      from.replaceWith(to);
      return to;
    }
    if (from.nodeType === Node.TEXT_NODE) {
      if (from.data !== to.data) from.data = to.data;
      return from;
    }
    if (from.nodeType !== Node.ELEMENT_NODE) return from;
    for (const attr of [...from.attributes]) if (!to.hasAttribute(attr.name)) from.removeAttribute(attr.name);
    for (const attr of [...to.attributes]) if (from.getAttribute(attr.name) !== attr.value) from.setAttribute(attr.name, attr.value);
    if (from instanceof HTMLButtonElement && from.disabled !== to.disabled) from.disabled = to.disabled;
    for (const name of CARRIED) if (name in to) from[name] = to[name];
    patchChildren(from, to);
    return from;
  }

  function keyAttr(node) {
    return node.nodeType === Node.ELEMENT_NODE ? node.getAttribute("data-key") : null;
  }

  function patchChildren(from, to) {
    const keyed = new Map();
    const loose = [];
    for (const child of from.childNodes) {
      const key = keyAttr(child);
      if (key) keyed.set(key, child);
      else loose.push(child);
    }
    const kept = [...to.childNodes].map((wanted) => {
      const key = keyAttr(wanted);
      let old = key ? keyed.get(key) : null;
      if (key) keyed.delete(key);
      else {
        const at = loose.findIndex((node) => node.nodeName === wanted.nodeName);
        old = at >= 0 ? loose.splice(at, 1)[0] : null;
      }
      return old ? patch(old, wanted) : wanted;
    });
    [...keyed.values(), ...loose].forEach((node) => node.remove());
    // Put the kept nodes in order, moving only those out of place (a move would drop focus).
    kept.forEach((node, index) => {
      if (from.childNodes[index] !== node) from.insertBefore(node, from.childNodes[index] || null);
    });
  }

  // If a patch had to replace the focused control, put focus on its twin in the same card.
  function keepFocus(panel, redraw) {
    const active = document.activeElement;
    const cardNode = active && panel.contains(active) ? active.closest(".habit-card") : null;
    const key = cardNode ? cardNode.dataset.key : null;
    const role = active && active.classList ? [...active.classList].find((c) => /button|plus|link/.test(c)) : null;
    redraw();
    if (!key || (active.isConnected && panel.contains(active))) return;
    const again = panel.querySelector(`.habit-card[data-key="${CSS.escape(key)}"]`);
    const target = again && (role ? again.querySelector(`.${role}`) : null);
    if (target) target.focus({preventScroll: true});
  }

  // On the first draw, start the hero's rings at zero and let them sweep to where they are.
  function sweep(panel) {
    const ringNode = panel.querySelector(".hero .ring");
    if (!ringNode) return;
    const target = [...ringNode.querySelectorAll(".ring-fill")].map((fill) =>
      1 - Number(fill.getAttribute("stroke-dashoffset")) / Number(fill.dataset.length));
    App.ui.setRing(ringNode, target.map(() => 0));
    ringNode.getBoundingClientRect();
    requestAnimationFrame(() => requestAnimationFrame(() => App.ui.setRing(ringNode, target)));
  }

  // A measured card's progress opens that Day's Entries; it is a real button for keyboards.
  function progressPart(row) {
    if (!row.measured) return el("span", {class: "habit-progress"}, row.progress);
    return el("button", {type: "button", class: "habit-progress is-tappable",
      "aria-label": `${row.progress}: show ${row.day ? "that Day's" : "today's"} Entries`,
      onclick: (event) => {
        event.stopPropagation();
        const now = rowOf(event.currentTarget) || row;
        App.entries.list(now, now.day);
      }},
    row.goal_fraction === null || row.goal_fraction === undefined ? null
      : ring({fraction: row.done ? 1 : row.goal_fraction, size: 18, stroke: 2.5, gem: row.colour}),
    el("span", {}, row.progress));
  }

  // Insights' Day view draws a past Day's report with draw() and patches it in place with patch().
  App.today = {card, cards, actions, allDone, seeHint, draw, patch, keepFocus};
  App.registerScreen("today", {tab: "today", fab: true, skeleton: "today", title: "Today", load});
})();
