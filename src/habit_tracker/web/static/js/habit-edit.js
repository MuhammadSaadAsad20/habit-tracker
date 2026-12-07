// Editing a Habit (ticket 05): tapping a row in the Habits tab opens App.habits.openSheet
// filled in from that row, sending PATCH /api/habits/<id>. Under the form sit Archive
// (or Restore for an Archived Habit) and Delete, which asks you to type the name first.
//
//   App.habits.edit(row, {archived})   open the edit sheet for a GET /api/habits row
//   App.habits.restore(habit)          restore an Archived Habit (a row or its name), toast it and reload the tab

(function () {
  "use strict";

  const {el} = App.ui;
  const path = (habit, more = "") => `/api/habits/${habit.id}${more}`;

  function edit(habit, {archived = false} = {}) {
    let editSheet = null;
    const closeAndReload = (message, options) => {
      if (editSheet) editSheet.close();
      App.ui.toast(message, options);
      App.reload();
    };

    const archiveCard = archived
      ? actionCard({
        icon: "♻️", tone: "restore", title: "Restore",
        text: "Bring it back to Today. Its Streak picks up where it left off.",
        label: "Restore", run: async () => {
          const reply = await App.api.post(path(habit, "/restore"));
          App.ui.confetti({count: 40, power: 0.8});
          closeAndReload(reply.message);
        }})
      : actionCard({
        icon: "📦", tone: "archive", title: "Archive",
        text: "Set it aside. It leaves Today, keeps its history, and you can restore it any time.",
        label: "Archive", run: async () => {
          const reply = await App.api.post(path(habit, "/archive"));
          closeAndReload(reply.message, {action: {label: "Undo", run: () => restore(habit)}});
        }});
    const deleteCard = actionCard({
      icon: "🗑️", tone: "danger", title: "Delete for good",
      text: "Removes it and all its history. You'll be asked to type its name first.",
      label: "Delete…", run: () => confirmDelete(habit, () => editSheet && editSheet.close()),
    });

    editSheet = App.habits.openSheet({
      title: archived ? "Edit archived habit" : "Edit habit",
      submitLabel: "Save changes",
      habit,
      save: (form) => App.api.patch(path(habit), form),
      extra: el("div", {class: "edit-actions"},
        el("h3", {class: "edit-actions-title"}, "More"), archiveCard, deleteCard),
    });
    editSheet.panel.classList.add("is-editing");
    return editSheet;
  }

  // The error toast knows only the Archived Habit's name, so a name is looked up for its id.
  async function restore(habit) {
    try {
      if (typeof habit === "string") {
        const {archived} = await App.api.get("/api/habits");
        habit = archived.find((row) => row.name === habit) || {id: 0};
      }
      const reply = await App.api.post(path(habit, "/restore"));
      App.ui.toast(reply.message);
      App.reload();
    } catch (err) {
      App.ui.error(err);
    }
  }

  // One row under the form: an icon, a line of what it does and its button.
  function actionCard({icon, tone, title, text, label, run}) {
    const button = el("button", {type: "button", class: `button edit-action-button is-${tone}`}, label);
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        await run();
      } catch (err) {
        App.ui.error(err);
      } finally {
        button.disabled = false;
      }
    });
    return el("div", {class: `edit-action is-${tone}`},
      el("span", {class: "edit-action-icon", "aria-hidden": "true"}, icon),
      el("div", {class: "edit-action-body"},
        el("strong", {class: "edit-action-title"}, title),
        el("p", {class: "edit-action-text"}, text)),
      button);
  }

  // The delete confirmation: its own sheet, so the warning has the screen to itself.
  function confirmDelete(habit, closeEditor) {
    const matches = () => input.value.trim().toLowerCase() === habit.name.toLowerCase();
    const input = el("input", {class: "field-input delete-input", id: "delete-name", type: "text",
      autocomplete: "off", autocapitalize: "off", spellcheck: "false", enterkeyhint: "done",
      placeholder: habit.name});
    const go = el("button", {type: "submit", class: "button button-danger delete-go", disabled: true},
      "Delete forever");
    const keep = el("button", {type: "button", class: "button button-quiet delete-keep"}, "Keep it");
    const errorBox = el("p", {class: "sheet-error", role: "alert", hidden: true});
    input.addEventListener("input", () => {
      go.disabled = !matches();
      input.classList.toggle("is-matching", matches());
      errorBox.hidden = true;
    });

    const form = el("form", {class: "delete-form", novalidate: true, style: {"--c": habit.colour}},
      el("div", {class: "delete-art", "aria-hidden": "true"},
        el("span", {class: "delete-art-emoji"}, habit.emoji),
        el("span", {class: "delete-art-badge"}, "!")),
      el("h3", {class: "delete-heading"}, `Delete ${habit.name}?`),
      el("p", {class: "delete-warning"},
        "This removes ", el("strong", {}, habit.name), " and ", el("strong", {}, "all its Check-ins and Entries"),
        " for good. It can't be undone."),
      el("p", {class: "delete-tip"}, "💡 Just want a break? Archive it instead: the history stays."),
      el("label", {class: "field-label", for: "delete-name"}, "Type ", el("strong", {}, habit.name), " to confirm"),
      input, errorBox,
      el("div", {class: "delete-buttons"}, keep, go));

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!matches()) return;
      go.disabled = true;
      try {
        const reply = await App.api.delete(path(habit), {confirmation: input.value});
        sheet.close();
        closeEditor();
        App.ui.toast(`🗑️ ${reply.message}`);
        App.reload();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.hidden = false;
        go.disabled = false;
      }
    });

    const sheet = App.ui.sheet({title: "Delete habit", content: form});
    sheet.panel.classList.add("delete-sheet");
    keep.addEventListener("click", () => sheet.close());
    setTimeout(() => input.focus({preventScroll: true}), 350);
    return sheet;
  }

  App.habits.edit = edit;
  App.habits.restore = restore;
})();
