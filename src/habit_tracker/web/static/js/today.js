// The Today tab: today's Daily Report from GET /api/report, drawn as colourful cards.
//
// The API words everything (progress, streak, counter); this file only draws it.
// Extension points:
//   - checkButton(row): the round button on an unmeasured card; tap to check in, tap again to uncheck
//   - entryButton(row): the + button on a measured card; it and the tappable progress live in js/entries.js
//   - App.today.card(row) and App.today.cards(rows) are shared with History (ticket 06); a row with
//     a `day` (History sets it) checks in, records and lists Entries on that Day

(function () {
  "use strict";

  const {el} = App.ui;
  const RING = 2 * Math.PI * 40;

  async function load(panel) {
    let report;
    try {
      report = await App.api.get("/api/report");
    } catch (err) {
      App.ui.error(err);
      return;
    }
    panel.classList.remove("is-settled");
    panel.replaceChildren(...draw(report));
  }

  function draw(report) {
    if (report.empty) {
      return [
        hero(report),
        App.ui.emptyState({
          art: "🌱",
          title: report.empty_message,
          text: "Add your first habit and it'll show up here as a bright little card.",
          button: {label: "＋ Add a habit", run: () => App.show("habits", {add: true})},
        }),
      ];
    }
    const parts = [hero(report)];
    if (report.due.length) parts.push(cards(report.due));
    else parts.push(el("p", {class: "all-not-due"}, "Nothing due today. Enjoy the break! 🌴"));
    if (report.not_due.length) {
      parts.push(el("h2", {class: "section-title"}, "Not due today"));
      parts.push(el("div", {class: "not-due"}, cards(report.not_due)));
    }
    return parts;
  }

  function hero(report) {
    const fraction = report.due_count ? report.done_count / report.due_count : 0;
    return el("header", {class: "hero"},
      el("div", {class: "hero-text"},
        el("p", {class: "hero-kicker"}, "Today"),
        el("h1", {class: "hero-date"}, report.heading),
        el("p", {class: "hero-cheer"}, cheer(report))),
      report.due_count ? ring(fraction, `${report.done_count}/${report.due_count}`, report.counter) : null);
  }

  function cheer(report) {
    if (report.empty) return "Let's start something good.";
    if (!report.due_count) return "A free day ☀️";
    const left = report.due_count - report.done_count;
    if (!left) return "All done today! 🎉";
    if (!report.done_count) return `${left} to go. You've got this!`;
    return `${left} to go. Keep it up! 💪`;
  }

  function ring(fraction, count, label) {
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", "0 0 100 100");
    svg.setAttribute("aria-hidden", "true");
    for (const [cls, offset] of [["ring-track", 0], ["ring-fill", RING * (1 - fraction)]]) {
      const circle = document.createElementNS(svgNS, "circle");
      circle.setAttribute("class", cls);
      circle.setAttribute("cx", "50");
      circle.setAttribute("cy", "50");
      circle.setAttribute("r", "40");
      circle.setAttribute("stroke-dasharray", String(RING));
      circle.setAttribute("stroke-dashoffset", String(cls === "ring-fill" && fraction === 0 ? RING : offset));
      svg.append(circle);
    }
    return el("div", {class: "ring", role: "img", "aria-label": label},
      svg,
      el("div", {class: "ring-label"},
        el("span", {class: "ring-count"}, count),
        el("span", {class: "ring-caption"}, "done")));
  }

  function cards(rows) {
    return el("ul", {class: "card-list"}, rows.map((row) => el("li", {}, card(row))));
  }

  function card(row) {
    const classes = ["habit-card", row.done && "is-done", row.measured && "is-measured"].filter(Boolean).join(" ");
    return el("article", {class: classes, style: {"--c": row.colour}, dataset: {habit: row.name}},
      el("div", {class: "habit-emoji", "aria-hidden": "true"}, row.emoji),
      el("div", {class: "habit-body", onclick: row.measured ? () => App.entries.list(row, row.day) : null},
        el("h3", {class: "habit-name"}, row.name),
        el("div", {class: "habit-meta"},
          row.progress ? progressPart(row) : null,
          el("span", {class: `streak-chip${row.streak_count ? "" : " is-cold"}`},
            el("span", {class: "streak-fire", "aria-hidden": "true"}, "🔥"), row.streak)),
        row.goal_fraction === null ? null
          : el("div", {class: "progress-bar", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": "100",
            "aria-valuenow": String(Math.round(row.goal_fraction * 100))},
          el("span", {style: {width: `${row.goal_fraction * 100}%`}}))),
      el("div", {class: "habit-action"}, row.measured ? entryButton(row) : checkButton(row)));
  }

  // Tap to check in, tap again to uncheck (ticket 02).
  function checkButton(row) {
    return el("button", {
      type: "button",
      class: "check-circle check-button",
      "aria-pressed": row.done ? "true" : "false",
      "aria-label": row.done ? `${row.name} is done. Tap to undo.` : `Check in ${row.name}`,
      onclick: (event) => toggle(row, event.currentTarget),
    }, "✓");
  }

  async function toggle(row, button) {
    if (button.disabled) return;
    const panel = button.closest(".tab-panel");
    const cardNode = button.closest(".habit-card");
    const before = panel.querySelector(".ring-fill");
    const fromOffset = before ? before.getAttribute("stroke-dashoffset") : null;
    const checking = !row.done;
    button.disabled = true;
    App.ui.buzz();
    cardNode.classList.toggle("is-done", checking);  // look done at once; the reply confirms it
    if (checking) {
      const box = button.getBoundingClientRect();
      App.ui.confetti({x: box.left + box.width / 2, y: box.top + box.height / 2, count: 18, power: 0.9});
    }
    let reply;
    try {
      reply = await App.api.post(checking ? "/api/checkin" : "/api/uncheck", {habit: row.name, day: row.day});
    } catch (err) {
      cardNode.classList.toggle("is-done", !checking);
      button.disabled = false;
      App.ui.error(err);
      return;
    }
    if (App.current === "today") settle(panel, reply.report, row.name, fromOffset);
    else await App.history.settle(row.name);  // History redraws its Day and its week strip's dots
    App.ui.toast(reply.message);
    if (checking && reply.report.all_done) {
      App.ui.confetti();
      App.ui.cheer(reply.report.is_today ? "All done today!" : "All done that day!");
    }
  }

  // Redraw after a tap without replaying the cards' entrance; pop the tapped card and sweep the ring.
  function settle(panel, report, name, fromOffset) {
    panel.classList.add("is-settled");
    panel.replaceChildren(...draw(report));
    const changed = [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habit === name);
    if (changed) changed.classList.add("just-changed");
    const fill = panel.querySelector(".ring-fill");
    if (fill && fromOffset !== null) {
      const target = fill.getAttribute("stroke-dashoffset");
      fill.setAttribute("stroke-dashoffset", fromOffset);
      fill.getBoundingClientRect();  // apply the old offset first so the change animates
      requestAnimationFrame(() => fill.setAttribute("stroke-dashoffset", target));
    }
  }

  // The + button that opens the number pad (js/entries.js).
  function entryButton(row) {
    return App.entries.button(row);
  }

  // A measured card's progress opens that Day's Entries; the text is a real button for keyboards.
  function progressPart(row) {
    if (!row.measured) return el("span", {class: "habit-progress"}, row.progress);
    return el("button", {type: "button", class: "habit-progress is-tappable",
      "aria-label": `${row.progress}: show ${row.day ? "that Day's" : "today's"} Entries`, onclick: (event) => { event.stopPropagation(); App.entries.list(row, row.day); }}, row.progress);
  }

  App.today = {card, cards};
  App.registerTab("today", {load});
})();
