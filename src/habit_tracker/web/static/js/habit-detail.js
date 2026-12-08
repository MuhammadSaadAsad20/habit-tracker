// The Habit detail screen (#/habit/<id>): a pushed screen with a back arrow.
//
//   header      the Habit's icon in its gem, its name, its Schedule line, a ⋯ menu (Edit, Archive/Restore, Delete)
//   stats       GET /api/habits/<id>/stats: a completion ring (last 30 due Days), current and best Streak
//   heatmap     12 Weeks of Days; status shows by shape as well as colour; tap (or arrow keys) to pick a Day
//   Day panel   the picked Day (today at first) from GET /api/report?day=: progress, Check in / Log,
//               and for a measured Habit its Entries with remove buttons and Undo
//   Manage      Edit, Archive or Restore, and a red Delete (the typed-name confirmation, "Archive instead" first)
//
//   App.go(`#/habit/${habit.id}`)  opens it from anywhere
//
// The API words and judges everything (statuses, labels, progress); this file only draws it.

(function () {
  "use strict";

  const {el, icon, glyph, iconButton, menuButton, button, ring, card} = App.ui;
  const picked = {};  // habit id -> the picked Day (ISO); forgotten on a fresh visit

  async function load(panel, {params, reload}) {
    const id = params.id;
    if (!reload) delete picked[id];
    const [habits, stats] = await Promise.allSettled([
      App.api.get("/api/habits"),
      App.api.get(`/api/habits/${id}/stats`),
    ]);
    if (habits.status === "rejected") return App.ui.error(habits.reason);
    const list = habits.value;
    const habit = [...list.active, ...list.archived].find((one) => String(one.id) === id);
    if (!habit) return panel.replaceChildren(...missing());
    if (stats.status === "rejected") return App.ui.error(stats.reason);
    const archived = list.archived.some((one) => one.id === habit.id);
    const view = {panel, habit, archived, stats: stats.value};
    const day = pickable(view, picked[id]) ? picked[id] : view.stats.heatmap.today;
    view.day = day;
    const daySection = await dayPanel(view);
    keepFocus(panel, () => panel.replaceChildren(...draw(view, daySection)));
  }

  // Header and frame ---------------------------------------------------------------------------------

  function backBar(extra = null) {
    return el("div", {class: "back-bar"},
      iconButton({icon: "chevron-left", label: "Back", onclick: () => App.back("#/habits"), attrs: {dataset: {key: "back"}}}),
      el("span", {class: "back-bar-title"}),
      extra);
  }

  function manageItems(view) {
    const {habit, archived} = view;
    return [
      {label: "Edit", icon: "pencil", run: () => App.habits.edit(habit, {archived})},
      archived
        ? {label: "Restore", icon: "archive-arrow-up", run: () => App.habits.restore(habit)}
        : {label: "Archive", icon: "archive", run: () => archive(habit)},
      "divider",
      {label: "Delete…", icon: "trash", danger: true, run: () => confirmDelete(view)},
    ];
  }

  async function archive(habit) {
    try {
      await App.habits.archive(habit);
    } catch (err) {
      App.ui.error(err);
    }
  }

  // The typed-name confirmation; once deleted, Habits takes this screen's place in history.
  function confirmDelete(view) {
    App.habits.confirmDelete(view.habit, () => {}, {
      archived: view.archived,
      onDeleted: () => location.replace("#/habits"),
    });
  }

  function draw(view, daySection) {
    const {habit, archived} = view;
    return [
      backBar(menuButton({label: `More for ${habit.name}`, items: () => manageItems(view), className: "detail-more"})),
      el("header", {class: "detail-head", style: App.ui.gemStyle(habit.colour)},
        glyph(habit, {size: 72}),
        el("h1", {class: "detail-name title"}, habit.name),
        el("p", {class: "detail-schedule"}, icon("repeat", {size: "sm"}), el("span", {}, habit.description)),
        archived ? el("p", {class: "detail-badge"}, icon("archive", {size: "sm"}), "Archived") : null),
      statsCard(view),
      heatmapCard(view),
      daySection,
      el("h2", {class: "section-title"}, "Manage"),
      el("div", {class: "detail-manage glass-card"},
        manageItems(view).filter((item) => item !== "divider").map((item, index) =>
          el("button", {type: "button", class: `detail-manage-item${item.danger ? " is-danger" : ""}`,
            dataset: {key: `manage-${index}`}, onclick: item.run},
          el("span", {class: "detail-manage-icon", "aria-hidden": "true"}, icon(item.icon)),
          el("span", {class: "detail-manage-label"}, item.label.replace("…", "")),
          icon("chevron-right", {size: "sm", className: "detail-manage-chevron"})))),
    ];
  }

  function missing() {
    return [
      backBar(),
      App.ui.emptyState({icon: "search", title: "This Habit isn't here", text: "It may have been deleted.",
        button: {label: "Go to Habits", run: () => App.go("#/habits")}}),
    ];
  }

  // Stats --------------------------------------------------------------------------------------------

  function statsCard({habit, stats}) {
    const {streak, completion} = stats;
    const unit = streak.in_weeks ? "week" : "day";
    const plural = (n) => `${unit}${n === 1 ? "" : "s"}`;
    const percent = completion.rate === null ? null : Math.round(completion.rate * 100);
    // A Weekly target is rated by Weeks that met it; rating its Days would read low by design.
    const span = completion.in_weeks ? "week" : "day";
    const spans = (n) => `${span}${n === 1 ? "" : "s"}`;
    const rateText = !completion.due
      ? (completion.in_weeks ? "No finished weeks yet" : "No due days yet")
      : completion.in_weeks
        ? `Target met in ${completion.done} of the last ${completion.due} ${spans(completion.due)}`
        : `Done on ${completion.done} of the last ${completion.due} due ${spans(completion.due)}`;
    const shortText = completion.in_weeks
      ? `Target met ${completion.done} of ${completion.due} ${spans(completion.due)}`
      : `${completion.done} of ${completion.due} due days`;
    return card({className: "detail-stats", gem: habit.colour},
      el("div", {class: "detail-rate"},
        ring({fraction: completion.rate || 0, size: 96, stroke: 8, gem: habit.colour, label: rateText,
          centre: el("span", {class: "detail-rate-number num"}, percent === null ? "–" : String(percent),
            percent === null ? null : el("small", {}, "%"))}),
        el("p", {class: "detail-rate-text"}, completion.due ? shortText : rateText)),
      el("dl", {class: "detail-streaks"},
        streakStat("flame", "Current streak", streak.current, plural(streak.current), "is-current"),
        streakStat("trophy", "Best streak", streak.best, plural(streak.best), "is-best")));
  }

  function streakStat(iconName, title, count, unitText, className) {
    return el("div", {class: `detail-streak ${className}`},
      el("dt", {class: "detail-streak-title"}, icon(iconName, {size: "sm"}), title),
      el("dd", {class: "detail-streak-value"},
        el("span", {class: "num"}, String(count)), el("span", {class: "detail-streak-unit"}, unitText)));
  }

  // Heatmap ------------------------------------------------------------------------------------------

  const LEGEND = [["done", "Done"], ["partial", "Partly"], ["missed", "Missed"], ["not_due", "Not due"], ["archived", "Archived"]];

  function pickable(view, day) {
    const found = day && view.stats.heatmap.days.find((one) => one.day === day);
    return Boolean(found) && found.status !== "future" && found.status !== "before";
  }

  function heatmapCard(view) {
    const {days, today} = view.stats.heatmap;
    const cells = days.map((one) => {
      const usable = one.status !== "future" && one.status !== "before";
      const selected = one.day === view.day;
      return el("button", {
        type: "button",
        class: `heat-cell is-${one.status.replace("_", "-")}${one.day === today ? " is-today" : ""}`,
        "aria-label": one.day === today ? `Today, ${one.label}` : one.label,
        "aria-pressed": usable ? String(selected) : null,
        "aria-disabled": usable ? null : "true",
        tabindex: selected ? "0" : "-1",
        dataset: {day: one.day, key: selected ? "heat" : null},
        onclick: () => { if (usable) pick(view, one.day); },
      }, el("span", {class: "heat-mark"}));
    });
    const grid = el("div", {class: "heat-grid", role: "group", "aria-label": "Last 12 weeks, one square per day"}, cells);
    grid.addEventListener("keydown", (event) => moveFocus(event, view, cells));
    return card({className: "detail-heatmap", gem: view.habit.colour},
      el("div", {class: "detail-card-head"},
        el("h2", {class: "detail-card-title"}, "Last 12 weeks"),
        el("p", {class: "detail-card-hint"}, "Tap a day to see it")),
      el("div", {class: "heat-frame"},
        el("div", {class: "heat-months", "aria-hidden": "true"}, monthLabels(days)),
        el("div", {class: "heat-weekdays", "aria-hidden": "true"},
          ["M", "", "W", "", "F", "", "S"].map((letter) => el("span", {}, letter))),
        grid),
      el("ul", {class: "heat-legend", "aria-label": "Key"},
        LEGEND.map(([status, text]) => el("li", {},
          el("span", {class: `heat-cell is-static is-${status.replace("_", "-")}`, "aria-hidden": "true"},
            el("span", {class: "heat-mark"})), text))));
  }

  // A month's short name over the week column holding its 1st; the first column names its own month
  // unless the next column already starts a new one (they would collide).
  function monthLabels(days) {
    const weeks = [];
    for (let at = 0; at < days.length; at += 7) weeks.push(days.slice(at, at + 7));
    const holdsFirst = (week) => week && week.find((one) => one.day.endsWith("-01"));
    const monthName = (day) => new Date(`${day}T12:00:00`).toLocaleString("en-GB", {month: "short"});
    return weeks.map((week, index) => {
      let named = holdsFirst(week);
      if (index === 0 && !named && !holdsFirst(weeks[1])) named = week[0];
      return el("span", {style: {gridColumn: String(index + 1)}}, named ? monthName(named.day) : "");
    });
  }

  // Arrow keys walk the grid: up/down a Day, left/right a Week; Home/End the first and last usable Day.
  function moveFocus(event, view, cells) {
    const steps = {ArrowUp: -1, ArrowDown: 1, ArrowLeft: -7, ArrowRight: 7};
    const usable = (node) => node && node.getAttribute("aria-disabled") !== "true";
    const at = cells.indexOf(document.activeElement);
    if (at < 0) return;
    let next = null;
    if (event.key in steps) {
      next = cells[at + steps[event.key]];
      if (!usable(next)) next = null;
    } else if (event.key === "Home") next = cells.find(usable);
    else if (event.key === "End") next = [...cells].reverse().find(usable);
    else return;
    event.preventDefault();
    if (!next) return;
    cells[at].tabIndex = -1;
    next.tabIndex = 0;
    next.focus();
    pick(view, next.dataset.day);
  }

  // Pick a Day: light its square and redraw only the Day panel.
  async function pick(view, day) {
    if (day === view.day) return;
    picked[view.habit.id] = day;
    view.day = day;
    view.panel.querySelectorAll(".heat-grid .heat-cell").forEach((cell) => {
      const on = cell.dataset.day === day;
      if (cell.getAttribute("aria-disabled") !== "true") cell.setAttribute("aria-pressed", String(on));
      cell.tabIndex = on ? 0 : -1;
      if (on) cell.dataset.key = "heat"; else delete cell.dataset.key;
    });
    const section = await dayPanel(view);
    if (view.day !== day) return;  // a later pick won
    const old = view.panel.querySelector(".detail-day");
    if (old) old.replaceWith(section);
  }

  // The picked Day -------------------------------------------------------------------------------------

  async function dayPanel(view) {
    const {habit, stats, day} = view;
    const isToday = day === stats.heatmap.today;
    const info = stats.heatmap.days.find((one) => one.day === day);
    const [dateText, statusText] = splitLabel(info ? info.label : day);
    let row = null;
    let entries = null;
    try {
      const report = await App.api.get(isToday ? "/api/report" : `/api/report?day=${day}`);
      row = [...report.due, ...report.not_due].find((one) => one.id === habit.id) || null;
      if (row && !isToday) row.day = day;
      if (row && row.measured) {
        entries = await App.api.get(`/api/entries?habit=${encodeURIComponent(habit.name)}&day=${day}`);
      }
    } catch (err) {
      App.ui.error(err);
    }
    const previous = neighbour(view, -1);
    const next = neighbour(view, 1);
    return el("section", {class: "detail-day", "aria-labelledby": "detail-day-title"},
      el("div", {class: "detail-day-head"},
        el("h2", {class: "detail-day-title", id: "detail-day-title"}, isToday ? "Today" : dateText),
        el("div", {class: "detail-day-nav"},
          iconButton({icon: "chevron-left", label: "Day before", onclick: () => previous && pick(view, previous),
            attrs: {disabled: !previous, dataset: {key: "day-prev"}}}),
          iconButton({icon: "chevron-right", label: "Day after", onclick: () => next && pick(view, next),
            attrs: {disabled: !next, dataset: {key: "day-next"}}}))),
      card({className: `detail-day-card${row && row.done ? " is-done" : ""}`, gem: habit.colour, glowing: Boolean(row && row.done)},
        row ? dayProgress(view, row, statusText) : dayClosed(view, info, statusText),
        entries ? entryList(view, row, entries) : null));
  }

  function splitLabel(label) {
    const at = label.indexOf(": ");
    return at < 0 ? [label, ""] : [label.slice(0, at), label.slice(at + 2)];
  }

  // The usable Day before or after the picked one, or null at the ends of the heatmap.
  function neighbour(view, step) {
    const days = view.stats.heatmap.days;
    const at = days.findIndex((one) => one.day === view.day);
    const found = days[at + step];
    return found && found.status !== "future" && found.status !== "before" ? found.day : null;
  }

  function dayProgress(view, row, statusText) {
    const fraction = row.done ? 1 : (row.goal_fraction || 0);
    return el("div", {class: "detail-day-row"},
      ring({fraction, size: 56, stroke: 5, gem: row.colour,
        centre: row.done ? icon("check", {size: "lg", className: "detail-day-check"}) : null}),
      el("div", {class: "detail-day-text"},
        el("p", {class: "detail-day-status"}, statusText),
        row.progress ? el("p", {class: "detail-day-progress num"}, row.progress) : null),
      row.measured ? logButton(row) : checkButton(view, row));
  }

  function dayClosed(view, info, statusText) {
    const archivedThen = info && info.status === "archived";
    return el("div", {class: "detail-day-row is-closed"},
      el("span", {class: "detail-day-closed-icon", "aria-hidden": "true"}, icon(archivedThen || view.archived ? "archive" : "info")),
      el("div", {class: "detail-day-text"},
        el("p", {class: "detail-day-status"}, statusText || "Nothing to record"),
        el("p", {class: "detail-day-progress"}, view.archived
          ? "Restore it to check in and log again."
          : "It was Archived that day, so it took no records.")),
      view.archived ? button({label: "Restore", icon: "archive-arrow-up", variant: "secondary", className: "detail-day-action",
        attrs: {dataset: {key: "day-restore"}}, onclick: () => App.habits.restore(view.habit)}) : null);
  }

  function logButton(row) {
    return button({label: `Log ${row.unit}`, icon: "plus", variant: row.done ? "secondary" : "primary", className: "detail-day-action",
      attrs: {style: App.ui.gemStyle(row.colour), dataset: {key: "day-action"}},
      onclick: () => App.entries.record(row)});
  }

  function checkButton(view, row) {
    const node = button({
      label: row.done ? "Undo" : "Check in",
      icon: row.done ? "undo-2" : "check",
      variant: row.done ? "secondary" : "primary",
      className: "detail-day-action",
      attrs: {style: App.ui.gemStyle(row.colour), dataset: {key: "day-action"},
        "aria-label": row.done ? `Undo the check-in for ${row.name}` : `Check in ${row.name}`},
      onclick: () => toggle(row, node),
    });
    return node;
  }

  async function toggle(row, node) {
    if (node.disabled) return;
    node.disabled = true;
    App.ui.buzz();
    const checking = !row.done;
    try {
      const reply = await App.api.post(checking ? "/api/checkin" : "/api/uncheck", {habit: row.name, day: row.day});
      await App.reload();
      App.ui.toast(reply.message, checking
        ? {action: {label: "Undo", run: () => undoCheckIn(row)}}
        : {});
      if (checking && App.today && App.today.allDone) App.today.allDone(reply.report);
    } catch (err) {
      node.disabled = false;
      App.ui.error(err);
    }
  }

  async function undoCheckIn(row) {
    try {
      const reply = await App.api.post("/api/uncheck", {habit: row.name, day: row.day});
      await App.reload();
      App.ui.toast(reply.message);
    } catch (err) {
      App.ui.error(err);
    }
  }

  // A measured Day's Entries: remove at once, with Undo in the toast (it puts the Entry back as it was).
  function entryList(view, row, found) {
    if (!found.entries.length) {
      return el("p", {class: "detail-entries-empty"}, row.day ? "No entries that day." : "No entries yet today.");
    }
    return el("div", {class: "detail-entries"},
      el("h3", {class: "detail-entries-title"}, "Entries"),
      el("ul", {class: "entries-list"}, found.entries.map((entry) =>
        el("li", {class: "entry-item"},
          el("span", {class: "entry-time num"}, entry.time || "--:--"),
          el("span", {class: "entry-amount num"}, entry.text),
          el("button", {type: "button", class: "entry-remove",
            "aria-label": `Remove ${entry.text}${entry.time ? ` at ${entry.time}` : ""}`,
            dataset: {key: `entry-${entry.id}`},
            onclick: (event) => removeEntry(row, entry, event.currentTarget)}, icon("x"))))));
  }

  async function removeEntry(row, entry, node) {
    node.disabled = true;
    try {
      const reply = await App.api.delete(`/api/entries/${entry.id}`);
      await App.reload();
      App.ui.toast(reply.message, {action: {label: "Undo", run: () => restoreEntry(reply.restore)}});
    } catch (err) {
      node.disabled = false;
      App.ui.error(err);
    }
  }

  // Undo puts the Entry back on its own Day at its own time (DELETE's `restore`).
  async function restoreEntry(restore) {
    try {
      const reply = await App.api.post("/api/entries", restore);
      await App.reload();
      App.ui.toast(reply.message);
    } catch (err) {
      App.ui.error(err);
    }
  }

  // Redraws keep focus on the same control (matched by data-key), so a keyboard user isn't thrown to the top.
  function keepFocus(panel, redraw) {
    const active = document.activeElement;
    const key = active && panel.contains(active) && active.dataset ? active.dataset.key : null;
    redraw();
    if (!key) return;
    const again = panel.querySelector(`[data-key="${CSS.escape(key)}"]`) || panel.querySelector('[data-key="heat"]');
    if (again) again.focus({preventScroll: true});
  }

  App.registerScreen("habit", {tab: "habits", fab: false, skeleton: "detail", title: "Habit", load});
})();
