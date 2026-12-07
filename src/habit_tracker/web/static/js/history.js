// The Insights screen (#/insights, and #/day/<date> for a picked Day; ticket 07 redesigns it as a
// month heatmap): a week strip of Days, a date picker, and the picked Day's Daily Report drawn with
// Today's cards, where Check-ins and Entries backfill that Day.
//
// GET /api/week?day= gives the strip (Done out of due per Day); GET /api/report?day= gives the cards.
// Each card row gets `day`, so today.js and entries.js act on the picked Day.
//   App.history.settle(name)  redraw after a change without replaying the entrance, and pop that card

(function () {
  "use strict";

  const {el} = App.ui;
  const state = {picked: null};  // the picked Day, YYYY-MM-DD; today until one is tapped

  async function load(panel, {params = {}} = {}) {
    state.picked = params.date || null;
    let week, report;
    try {
      [week, report] = await Promise.all([
        App.api.get(`/api/week${state.picked ? `?day=${state.picked}` : ""}`),
        App.api.get(`/api/report${state.picked ? `?day=${state.picked}` : ""}`),
      ]);
    } catch (err) {
      if (state.picked) {  // e.g. the picked Day was removed from under us; go back to today
        App.go("#/insights");
        return;
      }
      App.ui.error(err);
      return;
    }
    state.picked = report.day;
    panel.replaceChildren(
      el("div", {class: "screen-head"}, el("h1", {class: "title"}, "Insights")),
      strip(week, report.day),
      day(report));
  }

  function pick(dayText) {
    App.ui.buzz();
    App.go(dayText === todayText ? "#/insights" : `#/day/${dayText}`);
  }

  let todayText = null;

  // Monday to Sunday, with arrows to move a week (never past this week) and a date picker.
  function strip(week, picked) {
    todayText = week.today;
    const step = (days) => {
      const date = new Date(`${picked}T12:00:00`);
      date.setDate(date.getDate() + days);
      const text = isoDate(date);
      return pick(text > week.today ? week.today : text);
    };
    const picker = el("input", {type: "date", class: "history-picker-input", max: week.today, value: picked,
      "aria-label": "Pick a date",
      onchange: (event) => { if (event.target.value) pick(event.target.value > week.today ? week.today : event.target.value); }});
    return el("section", {class: "week-card glass-card", "aria-label": "Week"},
      el("div", {class: "week-head"},
        App.ui.iconButton({icon: "chevron-left", label: "Previous week", onclick: () => step(-7)}),
        el("div", {class: "week-label"},
          el("span", {class: "week-label-text"}, week.label),
          el("label", {class: "history-picker"}, App.ui.icon("calendar", {size: "sm"}), el("span", {"aria-hidden": "true"}, "Pick a date"), picker)),
        App.ui.iconButton({icon: "chevron-right", label: "Next week", onclick: () => step(7), attrs: {disabled: !week.has_next}})),
      el("ol", {class: "week-days"}, week.days.map((counts) => el("li", {}, dayButton(counts, picked)))),
      el("div", {class: "week-legend", "aria-hidden": "true"},
        legend("all", "All done"), legend("some", "Some"), legend("none", "None"), legend("free", "Nothing due")));
  }

  function dayButton(counts, picked) {
    const mood = dotMood(counts);
    const classes = ["week-day", `is-${mood}`, counts.day === picked && "is-picked", counts.is_today && "is-today"]
      .filter(Boolean).join(" ");
    const label = counts.future ? `${counts.day}, not yet`
      : counts.due ? `${counts.day}: ${counts.done} of ${counts.due} done` : `${counts.day}: nothing due`;
    return el("button", {type: "button", class: classes, disabled: counts.future, "aria-label": label,
      "aria-pressed": counts.day === picked ? "true" : "false", onclick: () => pick(counts.day)},
      el("span", {class: "week-day-letter"}, counts.is_today ? "Today" : counts.letter),
      el("span", {class: "week-day-number"}, counts.number),
      el("span", {class: "week-dot", style: {"--fill": counts.due ? `${(counts.done / counts.due) * 100}%` : "0%"}}));
  }

  function dotMood(counts) {
    if (counts.future) return "future";
    if (!counts.due) return "free";
    if (counts.done === counts.due) return "all";
    return counts.done ? "some" : "none";
  }

  function legend(mood, text) {
    return el("span", {class: `legend-item is-${mood}`}, el("span", {class: "week-dot"}), text);
  }

  // The picked Day's header and its cards, Today's cards with the Day attached.
  function day(report) {
    for (const row of [...report.due, ...report.not_due]) row.day = report.day;
    const parts = [dayHeader(report)];
    if (report.empty) {
      parts.push(App.ui.emptyState({icon: "rotate-ccw-clock", title: "No Habits on this Day",
        text: "None of your Habits had been created yet. Try a later Day."}));
      return el("div", {class: "history-day"}, parts);
    }
    if (report.due.length) parts.push(App.today.cards(report.due));
    else parts.push(el("p", {class: "all-not-due muted"}, "Nothing was due this Day."));
    if (report.not_due.length) {
      parts.push(el("h2", {class: "section-title"}, "Not due that Day"));
      parts.push(App.today.cards(report.not_due, true));
    }
    if (!report.is_today) parts.push(el("p", {class: "history-tip muted"}, "Missed one? Tap its check or + to fill it in."));
    return el("div", {class: "history-day"}, parts);
  }

  function dayHeader(report) {
    const left = report.due_count - report.done_count;
    let cheer = "Nothing was due.";
    if (report.due_count) {
      if (!left) cheer = report.is_today ? "Everything done today." : "Everything done that Day.";
      else if (report.is_today) cheer = `${left} still to go today.`;
      else cheer = `${left} not done. Missed one? Fill it in.`;
    }
    const fraction = report.due_count ? report.done_count / report.due_count : 0;
    return el("header", {class: `day-header${report.all_done ? " is-perfect" : ""}`},
      el("div", {class: "day-header-text"},
        el("p", {class: "eyebrow"}, report.is_today ? "Today" : "Looking back"),
        el("h2", {class: "day-date heading"}, report.heading),
        el("p", {class: "day-cheer muted"}, cheer)),
      report.due_count ? App.ui.ring({fraction, size: 64, stroke: 5, label: report.counter,
        centre: el("span", {class: "day-score-count num"}, `${report.done_count}/${report.due_count}`)}) : null);
  }

  async function settle(name) {
    await App.reload();
    const panel = App.panel("insights");
    const card = [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habit === name);
    if (card) card.classList.add("just-changed");
  }

  function isoDate(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }

  App.history = {settle};
  App.registerScreen("insights", {tab: "insights", fab: false, skeleton: "list", title: "Insights", load});
})();
