// Entries for measured Habits: the card's + button, the number pad, the Undo toast and the Entries sheet.
//
//   App.entries.button(row)            the round + button on a measured card (today.js's entryButton)
//   App.entries.record(row)            open the number pad and record an Entry for today, or for row.day (History)
//   App.entries.list(row, day)         the sheet listing a Day's Entries, each with a remove button
//
// `row` is a card from GET /api/report. After a change the current tab reloads,
// and the changed card's progress bar slides from where it was to where it is now.

(function () {
  "use strict";

  const {el} = App.ui;

  function button(row) {
    return el("button", {type: "button", class: "entry-plus", "aria-label": `Record ${row.unit || "an Entry"} for ${row.name}`,
      onclick: (event) => { event.stopPropagation(); record(row); }}, "+");
  }

  function record(row) {
    const left = row.goal ? row.goal - row.total : 0;
    App.ui.numberPad({
      title: `${row.name}`,
      unit: row.unit,
      colour: row.colour,
      emoji: row.emoji,
      chips: left > 0 ? [{label: `🎯 ${format(left)} to goal`, value: format(left)}] : [],
      submit: async (amount) => {
        const result = await App.api.post("/api/entries", {habit: row.name, amount, day: row.day});
        await refresh(row);
        App.ui.toast(result.message, {action: {label: "Undo", run: () => undo(row, result.entry_id)}});
      },
    });
  }

  async function undo(row, entryId) {
    try {
      const result = await App.api.delete(`/api/entries/${entryId}`);
      await refresh(row);
      App.ui.toast(result.message);
    } catch (err) {
      App.ui.error(err);
    }
  }

  async function list(row, day) {
    const body = el("div", {class: "entries"});
    const sheet = App.ui.sheet({title: `${row.emoji} ${row.name}`, content: body});
    const draw = async () => {
      let found;
      try {
        found = await App.api.get(`/api/entries?habit=${encodeURIComponent(row.name)}${day ? `&day=${day}` : ""}`);
      } catch (err) {
        App.ui.error(err);
        sheet.close();
        return;
      }
      const items = found.entries.map((entry) => entryItem(entry, async () => {
        const result = await App.api.delete(`/api/entries/${entry.id}`);
        App.ui.toast(result.message);
        await refresh(row);
        await draw();
      }));
      body.replaceChildren(
        el("p", {class: "entries-day"}, day ? found.day : "Today's Entries"),
        items.length
          ? el("ul", {class: "entries-list", style: {"--c": row.colour}}, items)
          : el("p", {class: "entries-empty"}, "No Entries yet. Tap + to add one ✨"),
        day && day !== row.day ? null : el("button", {type: "button", class: "button button-primary entries-add", style: {"--c": row.colour},
          onclick: () => { sheet.close(); record(row); }}, `＋ Add ${row.unit || "an Entry"}`));
    };
    await draw();
  }

  function entryItem(entry, remove) {
    let armed = false;
    const removeButton = el("button", {type: "button", class: "entry-remove",
      "aria-label": `Remove ${entry.text}${entry.time ? ` at ${entry.time}` : ""}`,
      onclick: async () => {
        if (!armed) {
          armed = true;
          removeButton.classList.add("is-armed");
          removeButton.textContent = "Remove?";
          setTimeout(() => {
            if (!removeButton.isConnected) return;
            armed = false;
            removeButton.classList.remove("is-armed");
            removeButton.textContent = "✕";
          }, 3000);
          return;
        }
        removeButton.disabled = true;
        try {
          await remove();
        } catch (err) {
          App.ui.error(err);
          removeButton.disabled = false;
        }
      }}, "✕");
    return el("li", {class: "entry-item"},
      el("span", {class: "entry-time"}, entry.time || "--:--"),
      el("span", {class: "entry-amount"}, entry.text),
      removeButton);
  }

  // Reload the tab without replaying the cards' entrance (as a check-in does), slide the changed card's
  // bar and the done ring from where they were, pop the card, and celebrate when this made everything Done.
  async function refresh(row) {
    const before = barWidth(row.name);
    const wasDone = findCard(row.name)?.classList.contains("is-done");
    const ring = App.panel(App.current)?.querySelector(".ring-fill");
    const ringBefore = ring ? ring.getAttribute("stroke-dashoffset") : null;
    await App.reload();
    const panel = App.panel(App.current);
    if (panel) panel.classList.add("is-settled");
    const card = findCard(row.name);
    if (!card) return;
    card.classList.add("just-changed");
    slide(card.querySelector(".progress-bar > span"), "width", before);
    const fill = panel.querySelector(".ring-fill");
    if (fill && ringBefore !== null) {
      const target = fill.getAttribute("stroke-dashoffset");
      fill.setAttribute("stroke-dashoffset", ringBefore);
      fill.getBoundingClientRect();
      requestAnimationFrame(() => fill.setAttribute("stroke-dashoffset", target));
    }
    if (!wasDone && card.classList.contains("is-done")) {
      const box = card.querySelector(".entry-plus").getBoundingClientRect();
      App.ui.confetti({x: box.left + box.width / 2, y: box.top + box.height / 2, count: 18, power: 0.9});
      const count = panel.querySelector(".ring-count");
      const [done, due] = count ? count.textContent.split("/") : [];
      if (done && done === due) {
        App.ui.confetti();
        App.ui.cheer(App.current === "today" ? "All done today!" : "All done that day!");
      }
    }
  }

  function slide(node, property, from) {
    if (!node || from === null) return;
    const target = node.style[property];
    node.style.transition = "none";
    node.style[property] = from;
    void node.offsetWidth;
    node.style.transition = "";
    node.style[property] = target;
  }

  function findCard(name) {
    const panel = App.panel(App.current);
    return panel && [...panel.querySelectorAll(".habit-card")].find((card) => card.dataset.habit === name);
  }

  function barWidth(name) {
    const card = findCard(name);
    const bar = card && card.querySelector(".progress-bar > span");
    return bar ? bar.style.width : null;
  }

  function format(number) {
    return String(Math.round(number * 100) / 100);
  }

  App.entries = {button, record, list};
})();
