// Editing a Habit (ticket 05): tapping a row in the Habits tab opens App.habits.openSheet
// filled in from that row, sending PATCH /api/habits/<id>. Under the form sit Archive
// (or Restore for an Archived Habit) and Delete, which asks you to type the name first.
//
//   App.habits.edit(row, {archived})   open the edit sheet for a GET /api/habits row
//   App.habits.restore(habit)          restore an Archived Habit (a row or its name), toast it and reload the screen
//   App.habits.archive(row)            archive it, with Undo in the toast
//   App.habits.confirmDelete(row)      the typed-name Delete confirmation
//   App.habits.editNamed(card), archiveNamed(card), deleteNamed(card)
//                                      the same for a Today card row (found by its id) or a name (Today's ⋯ menu)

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
        icon: "archive-arrow-up", tone: "restore", title: "Restore",
        text: "Bring it back to Today. Its Streak picks up where it left off.",
        label: "Restore", run: async () => {
          const reply = await App.api.post(path(habit, "/restore"));
          closeAndReload(reply.message);
        }})
      : actionCard({
        icon: "archive", tone: "archive", title: "Archive",
        text: "Set it aside. It leaves Today, keeps its history, and you can restore it any time.",
        label: "Archive", run: async () => {
          if (editSheet) editSheet.close();
          await archive(habit);
        }});
    const deleteCard = actionCard({
      icon: "trash", tone: "danger", title: "Delete for good",
      text: "Removes it and all its history. You'll be asked to type its name first.",
      label: "Delete…", run: () => confirmDelete(habit, () => editSheet && editSheet.close(), {archived}),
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

  async function archive(habit) {
    const reply = await App.api.post(path(habit, "/archive"));
    App.ui.toast(reply.message, {action: {label: "Undo", run: () => restore(habit)}});
    App.reload();
  }

  // Today's ⋯ menu knows a Habit by its card (a report row with an id, or a name); find its GET /api/habits row.
  async function named(card) {
    const habits = await App.api.get("/api/habits");
    const matches = typeof card === "string" ? (habit) => habit.name === card : (habit) => habit.id === card.id;
    const found = [...habits.active, ...habits.archived].find(matches);
    if (!found) throw new Error(`Can't find ${typeof card === "string" ? card : card.name}.`);
    return {habit: found, archived: habits.archived.includes(found)};
  }

  const withNamed = (action) => async (card) => {
    try {
      const {habit, archived} = await named(card);
      await action(habit, archived);
    } catch (err) {
      App.ui.error(err);
    }
  };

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
      el("span", {class: "edit-action-icon", "aria-hidden": "true"}, App.ui.icon(icon)),
      el("div", {class: "edit-action-body"},
        el("strong", {class: "edit-action-title"}, title),
        el("p", {class: "edit-action-text"}, text)),
      button);
  }

  // The delete confirmation: the whole screen, so the warning has it to itself.
  // "Archive instead" is the main button (for an Archived Habit, "Keep it"); `onDeleted` runs after a
  // delete in place of reloading the screen (the detail screen leaves for Habits).
  function confirmDelete(habit, closeEditor = () => {}, {archived = false, onDeleted = null} = {}) {
    const matches = () => input.value.trim().toLowerCase() === habit.name.toLowerCase();
    const input = el("input", {class: "field-input delete-input", id: "delete-name", type: "text",
      autocomplete: "off", autocapitalize: "off", spellcheck: "false", enterkeyhint: "done",
      placeholder: habit.name});
    const formId = `delete-form-${Date.now()}`;
    const go = el("button", {type: "submit", form: formId, class: "button button-danger-quiet delete-go", disabled: true},
      "Delete forever");
    const keep = archived
      ? el("button", {type: "button", class: "button button-secondary delete-keep"}, "Keep it")
      : el("button", {type: "button", class: "button button-primary delete-keep", style: App.ui.gemStyle(habit.colour)},
        App.ui.icon("archive"), el("span", {}, "Archive instead"));
    const errorBox = el("p", {class: "sheet-error field-error", role: "alert", hidden: true});
    input.addEventListener("input", () => {
      go.disabled = !matches();
      input.classList.toggle("is-matching", matches());
      errorBox.hidden = true;
    });

    const form = el("form", {class: "delete-form", id: formId, novalidate: true, style: App.ui.gemStyle(habit.colour)},
      el("div", {class: "delete-art", "aria-hidden": "true"},
        App.ui.glyph(habit, {size: 64}),
        el("span", {class: "delete-art-badge"}, App.ui.icon("triangle-exclamation-point", {size: "sm"}))),
      el("h3", {class: "delete-heading"}, `Delete ${habit.name}?`),
      el("p", {class: "delete-warning"},
        "This removes ", el("strong", {}, habit.name), " and ", el("strong", {}, "all its Check-ins and Entries"),
        " for good. It can't be undone."),
      el("p", {class: "delete-tip"}, App.ui.icon("info", {size: "sm"}), el("span", {}, "Just want a break? Archive it instead: the history stays.")),
      el("label", {class: "field-label", for: "delete-name"}, "Type ", el("strong", {}, habit.name), " to confirm"),
      input, errorBox);

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!matches()) return;
      go.disabled = true;
      try {
        const reply = await App.api.delete(path(habit), {confirmation: input.value});
        sheet.close();
        closeEditor();
        App.ui.toast(reply.message);
        if (onDeleted) onDeleted();
        else App.reload();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.hidden = false;
        go.disabled = false;
      }
    });

    const sheet = App.ui.dialog({title: "Delete habit", content: form, footer: [go, keep], variant: "full",
      className: "delete-sheet", focus: input});
    keep.addEventListener("click", async () => {
      sheet.close();
      if (archived) return;
      closeEditor();
      try {
        await archive(habit);
      } catch (err) {
        App.ui.error(err);
      }
    });
    return sheet;
  }

  Object.assign(App.habits, {
    edit, restore, archive, confirmDelete,
    editNamed: withNamed((habit, archived) => edit(habit, {archived})),
    archiveNamed: withNamed((habit) => archive(habit)),
    deleteNamed: withNamed((habit) => confirmDelete(habit)),
  });
})();
