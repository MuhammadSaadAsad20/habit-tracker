// Entries for measured Habits: the card's + button, the number pad, the Undo toast and the Entries sheet.
//
//   App.entries.button(row)            the round + button on a measured card
//   App.entries.record(row)            open the number pad and record an Entry for today, or for row.day (Insights)
//   App.entries.list(row, day)         the sheet listing a Day's Entries, each with a remove button (and Undo)
//
// `row` is a card from GET /api/report. After a change the current screen redraws in place
// (the hero ring sweeps), the changed card pops, and the day's celebration plays when it made all Done.

(function () {
  "use strict";

  const {el, icon} = App.ui;

  function button(row) {
    return el("button", {type: "button", class: "entry-plus", "aria-label": `Record ${row.unit || "an Entry"} for ${row.name}`,
      // A patched card carries its current row (js/today.js); read it at tap time.
      onclick: (event) => { event.stopPropagation(); record(event.currentTarget.closest(".habit-card")?.row || row); }},
    icon("plus", {size: "lg"}));
  }

  function record(row) {
    const left = row.goal ? row.goal - row.total : 0;
    App.ui.numberPad({
      title: `${row.name}`,
      unit: row.unit,
      habit: row,
      chips: left > 0 ? [{label: `${format(left)} to goal`, value: format(left)}] : [],
      submit: async (amount) => {
        const result = await App.api.post("/api/entries", {habit: row.name, amount, day: row.day});
        if (App.today.seeHint) App.today.seeHint();
        await refresh(row, result.report);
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

  // The toast's Undo after a removal: put the Entry back on its own Day at its own time (DELETE's `restore`).
  async function restore(row, body) {
    try {
      const result = await App.api.post("/api/entries", body);
      await refresh(row, result.report);
      App.ui.toast(result.message);
    } catch (err) {
      App.ui.error(err);
    }
  }

  async function list(row, day) {
    const body = el("div", {class: "entries"});
    const sheet = App.ui.dialog({title: row.name, content: body});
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
        await refresh(row);
        await draw();
        App.ui.toast(result.message, {action: {label: "Undo", run: async () => {
          await restore(row, result.restore);
          if (sheet.node.isConnected) await draw();
        }}});
      }));
      body.replaceChildren(
        el("p", {class: "entries-day label"},
          found.day_label === "today" ? "Today's entries" : `Entries for ${found.day_label}`),
        items.length
          ? el("ul", {class: "entries-list", style: App.ui.gemStyle(row.colour)}, items)
          : el("p", {class: "entries-empty muted"}, "No entries yet."),
        day && day !== row.day ? null : App.ui.button({label: `Add ${row.unit || "an entry"}`, icon: "plus", variant: "primary",
          block: true, className: "entries-add", attrs: {style: App.ui.gemStyle(row.colour)},
          onclick: () => { sheet.close(); record(row); }}));
    };
    await draw();
  }

  function entryItem(entry, remove) {
    let armed = false;
    const label = `Remove ${entry.text}${entry.time ? ` at ${entry.time}` : ""}`;
    const removeButton = el("button", {type: "button", class: "entry-remove", "aria-label": label,
      onclick: async () => {
        if (!armed) {
          armed = true;
          removeButton.classList.add("is-armed");
          removeButton.replaceChildren("Remove?");
          setTimeout(() => {
            if (!removeButton.isConnected) return;
            armed = false;
            removeButton.classList.remove("is-armed");
            removeButton.replaceChildren(icon("x"));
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
      }}, icon("x"));
    return el("li", {class: "entry-item"},
      el("span", {class: "entry-time num"}, entry.time || "--:--"),
      el("span", {class: "entry-amount"}, entry.text),
      removeButton);
  }

  // Redraw the screen in place, pop the changed card, and celebrate when this made everything Done;
  // `report` (POST /api/entries's) says whether it did.
  async function refresh(row, report = null) {
    const findCard = () => {
      const panel = App.panel(App.current);
      return panel && [...panel.querySelectorAll(".habit-card")].find((node) => node.dataset.habit === row.name);
    };
    const wasDone = findCard()?.classList.contains("is-done");
    await App.reload();
    const card = findCard();
    if (!card) return;
    card.classList.add("just-changed");
    if (!wasDone && card.classList.contains("is-done")) App.today.allDone(report);
  }

  function format(number) {
    return String(Math.round(number * 100) / 100);
  }

  App.entries = {button, record, list};
})();
