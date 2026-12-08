// The Insights screen (#/insights) and its Day view (#/day/<date>).
//
// Insights: a sticky week strip, a month calendar heatmap (GET /api/month?month=YYYY-MM) and the
// month's totals. Each Day is tinted by how much was Done and marked by shape: a filled disc (all
// done), a half disc (some), an empty ring (none) and a dash (nothing due). Month arrows never go past
// this month, nor back before the first Habit.
//
// Day view: an amber "Editing Wed 2 Dec · Back to today" banner and the week strip (both sticky) over
// Today's hero and cards for that Day (App.today.draw), where Check-ins and Entries backfill it. Each
// card row gets `day`, so today.js and entries.js act on that Day.
//
// Every redraw after the first is a keyed in-place patch (App.today.patch): focus stays where it was
// and nothing replays. Handlers read what they act on (data-day, state) at tap time, never a stale copy.
//   App.history.settle(habitId)  redraw after a change and pop that Habit's card

(function () {
  "use strict";

  const {el, icon} = App.ui;
  // month: the month shown (YYYY-MM, null = this month); week: a Day in the week the strip shows
  // (null = this week, or the Day view's Day); date: the Day view's Day (null on Insights).
  const state = {month: null, week: null, date: null};
  let todayText = null;

  async function load(panel, {params = {}, reload = false} = {}) {
    const date = params.date || null;
    if (!reload) {
      if (date !== state.date) state.week = null;  // a new Day (or back to the month) shows its own week
      state.date = date;
      if (date) state.month = date.slice(0, 7);
    }
    let tree;
    try {
      tree = date ? await dayView(date) : await insights();
    } catch (err) {
      App.ui.error(err);
      if (date) {  // e.g. a future Day typed into the address bar: replace it, so Back doesn't return to it
        history.replaceState(null, "", "#/insights");
        App.go("#/insights");
      }
      return;
    }
    show(panel, tree);
  }

  function show(panel, tree) {
    const root = panel.querySelector(":scope > .insights");
    if (!root) {
      panel.replaceChildren(tree);
      return;
    }
    App.today.keepFocus(panel, () => App.today.patch(root, tree));
  }

  // Insights ---------------------------------------------------------------------------------------

  async function insights() {
    const [month, week] = await Promise.all([
      App.api.get(`/api/month${state.month ? `?month=${state.month}` : ""}`),
      App.api.get(`/api/week${state.week ? `?day=${state.week}` : ""}`),
    ]);
    todayText = month.today;
    state.month = month.month;
    return el("div", {class: "insights", "data-key": "insights"},
      el("div", {class: "screen-head", "data-key": "head"}, el("h1", {class: "title"}, "Insights")),
      el("div", {class: "insights-sticky", "data-key": "sticky"}, strip(week, null)),
      calendar(month),
      totals(month),
      // The backfill tip only once something was due: with no Habits there is nothing to fill in.
      month.totals.tracked_days || month.previous
        ? el("p", {class: "insights-tip muted", "data-key": "tip"},
          icon("pen-line", {size: "sm"}), el("span", {}, "Tap a Day to fill in what you missed."))
        : null);
  }

  function calendar(month) {
    const blanks = Array.from({length: month.first_weekday}, (_, i) => el("li", {class: "cal-blank", "aria-hidden": "true", "data-key": `blank-${i}`}));
    return el("section", {class: "cal-card glass-card", "aria-label": `${month.label} heatmap`, "data-key": "calendar"},
      el("div", {class: "cal-head"},
        App.ui.iconButton({icon: "chevron-left", label: "Previous month", onclick: () => moveMonth("previous"),
          attrs: {disabled: !month.previous, "data-key": "previous"}}),
        el("h2", {class: "cal-title heading", "aria-live": "polite"}, month.label),
        App.ui.iconButton({icon: "chevron-right", label: "Next month", onclick: () => moveMonth("next"),
          attrs: {disabled: !month.next, "data-key": "next"}})),
      el("ol", {class: "cal-weekdays", "aria-hidden": "true"},
        ["M", "T", "W", "T", "F", "S", "S"].map((letter, i) => el("li", {"data-key": `wd-${i}`}, letter))),
      // Keyed by month: a new month is a new grid (it fades in); the same month patches in place.
      el("ol", {class: "cal-grid", "data-key": `grid-${month.month}`, dataset: {previous: month.previous || "", next: month.next || ""}},
        blanks, month.days.map((counts) => el("li", {"data-key": counts.day}, dayCell(counts)))),
      legend());
  }

  function dayCell(counts) {
    const classes = ["cal-day", `is-${counts.status}`, `level-${level(counts)}`, counts.is_today && "is-today"].filter(Boolean).join(" ");
    return el("button", {type: "button", class: classes, disabled: counts.future, "aria-label": dayLabel(counts),
      dataset: {day: counts.day}, onclick: (event) => pick(event.currentTarget.dataset.day)},
    el("span", {class: "cal-number num"}, String(counts.number)),
    el("span", {class: "mark", "aria-hidden": "true"}));
  }

  // How strongly a Day is tinted: 0 (nothing Done) to 4 (everything Done).
  function level(counts) {
    if (!counts.due) return 0;
    if (counts.done === counts.due) return 4;
    return Math.min(3, Math.ceil((counts.done / counts.due) * 3));
  }

  function dayLabel(counts) {
    const name = `${shortDate(counts.day)}${counts.is_today ? " (today)" : ""}`;
    if (counts.future) return `${name}, not yet`;
    if (!counts.due) return `${name}: nothing due`;
    return `${name}: ${counts.done} of ${counts.due} done`;
  }

  function legend() {
    const item = (status, text) => el("li", {class: `legend-item is-${status}`, "data-key": status},
      el("span", {class: "mark", "aria-hidden": "true"}), text);
    return el("ul", {class: "cal-legend", "aria-label": "Key", "data-key": "legend"},
      item("full", "All done"), item("partial", "Some"), item("none", "None"), item("nothing_due", "Nothing due"));
  }

  function totals(month) {
    const {percent, perfect_days: perfect, tracked_days: tracked} = month.totals;
    const when = month.next ? month.label.split(" ")[0] : "this month";
    if (percent === null && !month.previous && !month.next) {
      // No Habit has ever been due: point at the one thing that fills this screen in.
      return el("section", {class: "month-totals glass-card is-empty", "data-key": "totals"},
        el("p", {class: "muted"}, "Add a Habit and each Day lights up here as you keep it."),
        App.ui.button({label: "Add a habit", icon: "plus", variant: "primary", onclick: () => App.habits.add()}));
    }
    if (percent === null) {
      return el("section", {class: "month-totals glass-card is-empty", "data-key": "totals"},
        el("p", {class: "muted"}, `Nothing was due ${month.next ? `in ${when}` : "this month yet"}.`));
    }
    return el("section", {class: "month-totals glass-card", "aria-label": `${month.label} totals`, "data-key": "totals"},
      App.ui.ring({fraction: percent / 100, size: 64, stroke: 5, label: `${percent}% done`,
        centre: el("span", {class: "totals-percent num"}, `${percent}%`)}),
      el("div", {class: "totals-text"},
        el("p", {class: "totals-lead"}, `${percent}% of due Habits done ${month.next ? `in ${when}` : "so far this month"}`),
        el("p", {class: "totals-detail muted"},
          icon("trophy", {size: "sm"}),
          el("span", {class: "num"}, `${perfect} perfect ${perfect === 1 ? "Day" : "Days"} of ${tracked}`))));
  }

  function moveMonth(which) {
    const grid = App.panel("insights").querySelector(".cal-grid");
    const target = grid && grid.dataset[which];
    if (!target) return;
    App.ui.buzz();
    state.month = target;
    App.reload();
  }

  // Day view ---------------------------------------------------------------------------------------

  async function dayView(date) {
    const [report, week] = await Promise.all([
      App.api.get(`/api/report?day=${date}`),
      App.api.get(`/api/week?day=${state.week || date}`),
    ]);
    todayText = week.today;
    for (const row of [...report.due, ...report.not_due]) row.day = report.day;
    const body = report.empty
      ? [App.ui.emptyState({icon: "rotate-ccw-clock", title: "No Habits on this Day",
        text: "None of your Habits had been created yet. Try a later Day."})]
      : App.today.draw(report);
    return el("div", {class: "insights is-day-view", "data-key": "day-view"},
      el("div", {class: "insights-sticky", "data-key": "sticky"}, banner(report), strip(week, report.day)),
      el("div", {class: "day-body today", "data-key": `day-${report.day}`}, body));
  }

  function banner(report) {
    return el("div", {class: "edit-banner", role: "status", "data-key": "banner"},
      icon("pen-line", {size: "sm"}),
      el("p", {class: "edit-banner-text"}, el("span", {class: "edit-banner-label"}, "Editing "), shortDate(report.day)),
      el("a", {class: "edit-banner-back", href: "#/today"}, "Back to today"));
  }

  // Week strip -------------------------------------------------------------------------------------

  // Monday to Sunday. In the Day view a head row names the week and moves it (never past this week);
  // on Insights the strip is this week, and the month below goes further back.
  function strip(week, picked) {
    const head = picked ? el("div", {class: "week-head", "data-key": "week-head"},
      App.ui.iconButton({icon: "chevron-left", label: "Previous week", onclick: () => moveWeek(-7),
        attrs: {"data-key": "week-previous"}}),
      el("p", {class: "week-label"}, week.label),
      App.ui.iconButton({icon: "chevron-right", label: "Next week", onclick: () => moveWeek(7),
        attrs: {disabled: !week.has_next, "data-key": "week-next"}})) : null;
    return el("nav", {class: "week-strip glass-card", "aria-label": `Week of ${week.label}`, "data-key": "strip",
      dataset: {start: week.start}},
    head,
    el("ol", {class: "week-days", "data-key": "days"}, week.days.map((counts) =>
      el("li", {"data-key": counts.day}, weekDay(counts, picked)))));
  }

  function weekDay(counts, picked) {
    const isPicked = counts.day === picked;
    const classes = ["week-day", `is-${counts.status}`, `level-${level(counts)}`, isPicked && "is-picked", counts.is_today && "is-today"]
      .filter(Boolean).join(" ");
    return el("button", {type: "button", class: classes, disabled: counts.future, "aria-label": dayLabel(counts),
      "aria-current": isPicked ? "date" : null, dataset: {day: counts.day},
      onclick: (event) => pick(event.currentTarget.dataset.day)},
    el("span", {class: "week-day-letter"}, counts.letter),
    el("span", {class: "week-day-number num"}, String(counts.number)),
    el("span", {class: "mark", "aria-hidden": "true"}));
  }

  function moveWeek(days) {
    const stripNode = App.panel("insights").querySelector(".week-strip");
    if (!stripNode) return;
    const date = new Date(`${stripNode.dataset.start}T12:00:00`);
    date.setDate(date.getDate() + days);
    const text = isoDate(date);
    if (todayText && text > todayText) return;
    App.ui.buzz();
    state.week = text;
    App.reload();
  }

  // Today opens Today; a past Day opens its Day view.
  function pick(dayText) {
    App.ui.buzz();
    App.go(dayText === todayText ? "#/today" : `#/day/${dayText}`);
  }

  // After a check-in or Entry in the Day view: patch, then pop the changed card.
  async function settle(habitId) {
    await App.reload();
    const panel = App.panel("insights");
    const card = [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habitId === String(habitId));
    if (!card) return;
    card.classList.remove("just-changed");
    void card.offsetWidth;
    card.classList.add("just-changed");
  }

  // "Wed 2 Dec", as the API words Days.
  const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function shortDate(text) {
    const date = new Date(`${text}T12:00:00`);
    return `${WEEKDAYS[date.getDay()]} ${date.getDate()} ${MONTHS[date.getMonth()]}`;
  }

  function isoDate(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }

  App.history = {settle};
  App.registerScreen("insights", {tab: "insights", fab: false, skeleton: "list", title: "Insights", load});
})();
