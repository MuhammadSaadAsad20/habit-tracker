// The History tab: a week strip of Days with coloured dots, a date picker, and the picked Day's
// Daily Report drawn with Today's cards, where Check-ins and Entries backfill that Day (ticket 06).
//
// GET /api/week?day= gives the strip (Done out of due per Day); GET /api/report?day= gives the cards.
// Each card row gets `day`, so today.js and entries.js act on the picked Day.
//   App.history.settle(name)  redraw after a change without replaying the entrance, and pop that card

(function () {
  "use strict";

  const {el} = App.ui;
  const state = {picked: null};  // the picked Day, YYYY-MM-DD; today until one is tapped

  async function load(panel) {
    let week, report;
    try {
      [week, report] = await Promise.all([
        App.api.get(`/api/week${state.picked ? `?day=${state.picked}` : ""}`),
        App.api.get(`/api/report${state.picked ? `?day=${state.picked}` : ""}`),
      ]);
    } catch (err) {
      if (state.picked) {  // e.g. the picked Day was removed from under us; go back to today
        state.picked = null;
        return load(panel);
      }
      App.ui.error(err);
      return;
    }
    state.picked = report.day;
    panel.classList.remove("is-settled");
    panel.replaceChildren(
      el("h1", {class: "page-title"}, "History"),
      strip(week, report.day),
      day(report));
  }

  function pick(dayText) {
    state.picked = dayText;
    App.ui.buzz();
    return load(App.panel("history"));
  }

  // Monday to Sunday, with arrows to move a week (never past this week) and a date picker.
  function strip(week, picked) {
    const step = (days) => {
      const date = new Date(`${picked}T12:00:00`);
      date.setDate(date.getDate() + days);
      const text = isoDate(date);
      return pick(text > week.today ? week.today : text);
    };
    const picker = el("input", {type: "date", class: "history-picker-input", max: week.today, value: picked,
      "aria-label": "Pick a date",
      onchange: (event) => { if (event.target.value) pick(event.target.value > week.today ? week.today : event.target.value); }});
    return el("section", {class: "week-card", "aria-label": "Week"},
      el("div", {class: "week-head"},
        el("button", {type: "button", class: "week-arrow", "aria-label": "Previous week", onclick: () => step(-7)}, "‹"),
        el("div", {class: "week-label"},
          el("span", {class: "week-label-text"}, week.label),
          el("label", {class: "history-picker"}, el("span", {"aria-hidden": "true"}, "📆 Pick a date"), picker)),
        el("button", {type: "button", class: "week-arrow", "aria-label": "Next week", disabled: !week.has_next,
          onclick: () => step(7)}, "›")),
      el("ol", {class: "week-days"}, week.days.map((summary) => el("li", {}, dayButton(summary, picked)))),
      el("div", {class: "week-legend", "aria-hidden": "true"},
        legend("all", "All done"), legend("some", "Some"), legend("none", "None"), legend("free", "Nothing due")));
  }

  function dayButton(summary, picked) {
    const mood = dotMood(summary);
    const classes = ["week-day", `is-${mood}`, summary.day === picked && "is-picked", summary.is_today && "is-today"]
      .filter(Boolean).join(" ");
    const label = summary.future ? `${summary.day}, not yet`
      : summary.due ? `${summary.day}: ${summary.done} of ${summary.due} done` : `${summary.day}: nothing due`;
    return el("button", {type: "button", class: classes, disabled: summary.future, "aria-label": label,
      "aria-pressed": summary.day === picked ? "true" : "false", onclick: () => pick(summary.day)},
      el("span", {class: "week-day-letter"}, summary.is_today ? "Today" : summary.letter),
      el("span", {class: "week-day-number"}, summary.number),
      el("span", {class: "week-dot", style: {"--fill": summary.due ? `${(summary.done / summary.due) * 100}%` : "0%"}}));
  }

  function dotMood(summary) {
    if (summary.future) return "future";
    if (!summary.due) return "free";
    if (summary.done === summary.due) return "all";
    return summary.done ? "some" : "none";
  }

  function legend(mood, text) {
    return el("span", {class: `legend-item is-${mood}`}, el("span", {class: "week-dot"}), text);
  }

  // The picked Day's header and its cards, Today's cards with the Day attached.
  function day(report) {
    for (const row of [...report.due, ...report.not_due]) row.day = report.day;
    const parts = [dayHeader(report)];
    if (report.empty) {
      parts.push(App.ui.emptyState({art: "🕰️", title: "No Habits on this Day",
        text: "None of your Habits had been created yet. Try a later Day."}));
      return el("div", {class: "history-day"}, parts);
    }
    if (report.due.length) parts.push(App.today.cards(report.due));
    else parts.push(el("p", {class: "all-not-due"}, "Nothing was due this Day. 🌴"));
    if (report.not_due.length) {
      parts.push(el("h2", {class: "section-title"}, "Not due that Day"));
      parts.push(el("div", {class: "not-due"}, App.today.cards(report.not_due)));
    }
    if (!report.is_today) parts.push(el("p", {class: "history-tip"}, "Missed one? Tap ✓ or ＋ to fill it in. ✨"));
    return el("div", {class: "history-day"}, parts);
  }

  function dayHeader(report) {
    const left = report.due_count - report.done_count;
    let cheer = "Nothing was due.";
    if (report.due_count) {
      if (!left) cheer = report.is_today ? "All done today! 🎉" : "A perfect day! 🌟";
      else if (report.is_today) cheer = `${left} still to go today.`;
      else cheer = `${left} not done. Missed one? Fill it in.`;
    }
    const fraction = report.due_count ? report.done_count / report.due_count : 0;
    return el("header", {class: `day-header${report.all_done ? " is-perfect" : ""}`},
      el("div", {class: "day-header-text"},
        el("p", {class: "day-kicker"}, report.is_today ? "Today" : "Looking back"),
        el("h2", {class: "day-date"}, report.heading),
        el("p", {class: "day-cheer"}, cheer)),
      report.due_count ? el("div", {class: "day-score", role: "img", "aria-label": report.counter,
        style: {"--fill": `${fraction * 100}%`}},
        // .ring-count lets entries.js spot when an Entry made the whole Day Done.
        el("span", {class: "ring-count day-score-count"}, `${report.done_count}/${report.due_count}`),
        el("span", {class: "day-score-caption"}, "done")) : null);
  }

  async function settle(name) {
    await App.reload();
    const panel = App.panel("history");
    panel.classList.add("is-settled");
    const card = [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habit === name);
    if (card) card.classList.add("just-changed");
  }

  function isoDate(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }

  App.history = {settle};
  App.registerTab("history", {load});
})();
