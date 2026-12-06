// Entries for measured Habits: the card's + button, the number pad, the Undo toast and the Entries sheet.
//
//   App.entries.button(row)            the round + button on a measured card (today.js's entryButton)
//   App.entries.record(row)            open the number pad and record an Entry for today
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
        const result = await App.api.post("/api/entries", {habit: row.name, amount});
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
        day ? null : el("button", {type: "button", class: "button button-primary entries-add", style: {"--c": row.colour},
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

  // Reload the tab, then slide the changed card's bar from its old width and give the card a little pop.
  async function refresh(row) {
    const before = barWidth(row.name);
    await App.reload();
    const card = findCard(row.name);
    if (!card) return;
    card.classList.add("is-bumped");
    const bar = card.querySelector(".progress-bar > span");
    if (bar && before !== null) {
      const target = bar.style.width;
      bar.style.transition = "none";
      bar.style.width = before;
      void bar.offsetWidth;
      bar.style.transition = "";
      bar.style.width = target;
    }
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
