// The Habits tab: every Habit from GET /api/habits as a colourful row, Archived ones apart,
// and the add sheet (POST /api/habits). load(panel, {add: true}) opens the add sheet
// straight away (Today's empty state asks for it).
//
// Tapping a row opens its edit sheet (habit-edit.js, App.habits.edit). The sheet is shared with editing:
//
//   App.habits.openSheet({
//     title: "Edit habit", submitLabel: "Save",
//     habit: row,                        // a GET /api/habits row to start from (omit to start blank)
//     save: (form) => App.api.patch(...), // resolves to {message}; a rejection's message shows in the sheet
//     extra: node,                       // optional: more controls under the form (archive, delete)
//   })
//
// The form it sends: {name, emoji, colour, schedule, weekdays, weekly_target, unit, daily_goal},
// with emoji and colour null when left on "Auto". Editing sends them only when changed, so
// a null there means "back to automatic" and an untouched look stays as it is. The Schedule
// segments and which details each shows come from GET /api/looks, and the preview's line from
// POST /api/habits/describe, so this file knows no Schedule itself. App.habits.row(habit) draws one list row.

(function () {
  "use strict";

  const {el} = App.ui;
  const DAYS = [["M", "Mon"], ["T", "Tue"], ["W", "Wed"], ["T", "Thu"], ["F", "Fri"], ["S", "Sat"], ["S", "Sun"]];
  let pickerChoices = null;  // GET /api/looks, fetched once.

  async function load(panel, options = {}) {
    let habits;
    try {
      habits = await App.api.get("/api/habits");
    } catch (err) {
      App.ui.error(err);
      return;
    }
    panel.replaceChildren(...draw(habits));
    if (options.add) openAddSheet();
  }

  function draw(habits) {
    const header = el("div", {class: "habits-header"},
      el("h1", {class: "page-title"}, "Habits"),
      el("button", {type: "button", class: "button button-primary add-habit-button", onclick: openAddSheet},
        el("span", {"aria-hidden": "true"}, "＋"), "Add habit"));
    if (!habits.active.length && !habits.archived.length) {
      return [header, App.ui.emptyState({
        art: "🌈",
        title: "No Habits yet.",
        text: "Pick a name, an emoji and a colour, and you're away.",
        button: {label: "＋ Add your first habit", run: openAddSheet},
      })];
    }
    const parts = [header];
    if (habits.active.length) parts.push(list(habits.active));
    else parts.push(el("p", {class: "habits-note"}, "Every Habit is Archived. Add a new one above."));
    if (habits.archived.length) {
      parts.push(el("h2", {class: "section-title"}, "Archived"));
      parts.push(el("div", {class: "is-archived"}, list(habits.archived, true)));
    }
    return parts;
  }

  // Each row is a button that opens its edit sheet (habit-edit.js).
  function list(habits, archived = false) {
    return el("ul", {class: "habit-rows"}, habits.map((habit) => el("li", {},
      el("button", {type: "button", class: "habit-row-button", "aria-label": `Edit ${habit.name}`,
        onclick: () => App.habits.edit(habit, {archived})}, row(habit)))));
  }

  function row(habit) {
    return el("article", {class: "habit-row", style: {"--c": habit.colour}, dataset: {habit: habit.name}},
      el("div", {class: "habit-row-emoji", "aria-hidden": "true"}, habit.emoji),
      el("div", {class: "habit-row-body"},
        el("h3", {class: "habit-row-name"}, habit.name),
        el("p", {class: "habit-row-description"}, habit.description)),
      el("span", {class: "habit-row-chevron", "aria-hidden": "true"}, "✏️"));
  }

  function openAddSheet() {
    openSheet({
      title: "New habit",
      submitLabel: "Add habit",
      save: (form) => App.api.post("/api/habits", form),
    });
  }

  // The add (and edit) sheet.
  function openSheet({title, submitLabel, habit = null, save, extra = null}) {
    const state = {
      name: habit ? habit.name : "",
      emoji: habit ? habit.chosen_emoji : null,  // null: "Auto"
      colour: habit ? habit.chosen_colour : null,
      schedule: habit ? habit.schedule : null,  // null: the first the pickers offer
      // Every day and Weekly targets list all seven days; only picked Weekdays start ticked.
      weekdays: new Set(habit && habit.weekdays.length < 7 ? habit.weekdays : []),
      weekly_target: habit && habit.weekly_target ? habit.weekly_target : 3,
      unit: habit && habit.unit ? habit.unit : "",
      daily_goal: habit && habit.daily_goal !== null && habit.daily_goal !== undefined ? String(habit.daily_goal) : "",
      suggested: [],
      group: 0,
    };
    const startLook = {emoji: state.emoji, colour: state.colour};
    // While an edited Habit stays on Auto, the preview shows the automatic look it has now.
    const keptAuto = (key) => habit && state[key] === null && startLook[key] === null ? habit[key] : null;

    // Preview: the card as it will look.
    const previewEmoji = el("div", {class: "preview-emoji", "aria-hidden": "true"});
    const previewName = el("div", {class: "preview-name"});
    const previewNote = el("div", {class: "preview-note"});
    const preview = el("div", {class: "habit-preview"}, previewEmoji, el("div", {}, previewName, previewNote));

    // Name
    const nameInput = el("input", {class: "field-input", id: "habit-name", type: "text", maxlength: "60",
      autocomplete: "off", enterkeyhint: "done", placeholder: "e.g. Read, Drink water, Morning run", value: state.name});
    nameInput.addEventListener("input", () => {
      state.name = nameInput.value;
      paint();
      suggestSoon();
    });

    // Emoji picker
    const suggestedRow = el("div", {class: "emoji-suggested"});
    const groupTabs = el("div", {class: "emoji-groups", role: "tablist"});
    const emojiGrid = el("div", {class: "emoji-grid"});
    const ownEmoji = el("input", {class: "field-input own-emoji", type: "text", maxlength: "8",
      placeholder: "Or type any emoji", "aria-label": "Any emoji"});
    ownEmoji.addEventListener("input", () => {
      const typed = ownEmoji.value.trim();
      state.emoji = typed || null;
      paint();
    });

    // Colour picker
    const swatches = el("div", {class: "swatches", role: "radiogroup", "aria-label": "Colour"});

    // Schedule
    const scheduleButtons = el("div", {class: "segmented", role: "radiogroup", "aria-label": "Schedule"});
    const dayChips = el("div", {class: "day-chips", role: "group", "aria-label": "Weekdays"},
      DAYS.map(([letter, name], day) => el("button", {type: "button", class: "day-chip", "aria-label": name,
        dataset: {day: String(day)}, onclick: () => {
          if (state.weekdays.has(day)) state.weekdays.delete(day); else state.weekdays.add(day);
          paint();
        }}, letter)));
    const stepperValue = el("output", {class: "stepper-value", "aria-live": "polite"});
    const minus = el("button", {type: "button", class: "stepper-button", "aria-label": "One day fewer",
      onclick: () => { state.weekly_target = Math.max(1, state.weekly_target - 1); paint(); bump(); }}, "−");
    const plus = el("button", {type: "button", class: "stepper-button", "aria-label": "One day more",
      onclick: () => { state.weekly_target = Math.min(7, state.weekly_target + 1); paint(); bump(); }}, "＋");
    const stepper = el("div", {class: "stepper"}, minus,
      el("div", {class: "stepper-middle"}, stepperValue, el("span", {class: "stepper-caption"}, "days a week")), plus);
    const stepperDots = el("div", {class: "stepper-dots", "aria-hidden": "true"},
      DAYS.map(() => el("span", {class: "stepper-dot"})));
    const daysBox = el("div", {class: "schedule-detail"}, dayChips);
    const targetBox = el("div", {class: "schedule-detail"}, stepper, stepperDots);
    const bump = () => {
      stepperValue.classList.remove("is-bumping");
      void stepperValue.offsetWidth;
      stepperValue.classList.add("is-bumping");
    };

    // Unit and Daily goal
    const unitInput = el("input", {class: "field-input", id: "habit-unit", type: "text", maxlength: "30",
      autocomplete: "off", placeholder: "e.g. pages, glasses, km", value: state.unit});
    const goalInput = el("input", {class: "field-input", id: "habit-goal", type: "text", inputmode: "decimal",
      autocomplete: "off", placeholder: "e.g. 20", value: state.daily_goal});
    unitInput.addEventListener("input", () => { state.unit = unitInput.value; paint(); });
    goalInput.addEventListener("input", () => { state.daily_goal = goalInput.value; paint(); });
    const goalUnit = el("span", {class: "goal-unit"});

    const errorBox = el("p", {class: "sheet-error", role: "alert", hidden: true});
    const submit = el("button", {type: "submit", class: "button button-primary sheet-submit"}, submitLabel);

    const form = el("form", {class: "habit-form", novalidate: true},
      preview,
      field("Name", nameInput, "habit-name"),
      el("fieldset", {class: "field"},
        el("legend", {class: "field-label"}, "Emoji"),
        suggestedRow, groupTabs, emojiGrid, ownEmoji),
      el("fieldset", {class: "field"},
        el("legend", {class: "field-label"}, "Colour"), swatches),
      el("fieldset", {class: "field"},
        el("legend", {class: "field-label"}, "Schedule"), scheduleButtons, daysBox, targetBox),
      el("div", {class: "field-pair"},
        field("Unit", unitInput, "habit-unit", "optional"),
        field("Daily goal", el("div", {class: "goal-box"}, goalInput, goalUnit), "habit-goal", "optional")),
      errorBox,
      submit,
      extra);

    form.addEventListener("input", () => { errorBox.hidden = true; });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      submit.disabled = true;
      errorBox.hidden = true;
      try {
        const reply = await save(formValue());
        sheet.close();
        App.ui.toast(reply.message || "Saved.");
        App.reload();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.hidden = false;
        errorBox.classList.remove("is-shaking");
        void errorBox.offsetWidth;
        errorBox.classList.add("is-shaking");
        errorBox.scrollIntoView({block: "nearest", behavior: "smooth"});
      } finally {
        submit.disabled = false;
      }
    });

    function formValue() {
      const value = {
        name: state.name,
        emoji: state.emoji,
        colour: state.colour,
        schedule: state.schedule,
        weekdays: [...state.weekdays].sort(),
        weekly_target: state.weekly_target,
        unit: state.unit,
        daily_goal: state.unit.trim() ? state.daily_goal : "",
      };
      if (habit && state.emoji === startLook.emoji) delete value.emoji;
      if (habit && state.colour === startLook.colour) delete value.colour;
      return value;
    }

    function drawPickers() {
      if (!pickerChoices) return;
      if (!state.schedule) state.schedule = pickerChoices.schedules[0].value;
      scheduleButtons.replaceChildren(...pickerChoices.schedules.map((choice) =>
        el("button", {type: "button", class: "segment", role: "radio", dataset: {value: choice.value},
          onclick: () => { state.schedule = choice.value; paint(); }},
        el("span", {class: "segment-icon", "aria-hidden": "true"}, choice.icon), el("span", {}, choice.label))));
      swatches.replaceChildren(
        swatch(null, "Auto"),
        ...pickerChoices.colours.map((choice) => swatch(choice.colour, choice.name)));
      groupTabs.replaceChildren(...pickerChoices.emoji_groups.map((group, index) =>
        el("button", {type: "button", class: "emoji-group", role: "tab",
          "aria-selected": String(index === state.group),
          onclick: () => { state.group = index; drawEmojiGrid(); paint(); }}, group.label)));
      drawEmojiGrid();
    }

    function drawEmojiGrid() {
      const group = pickerChoices.emoji_groups[state.group];
      emojiGrid.replaceChildren(...group.emojis.map((emoji) => emojiButton(emoji)));
    }

    function drawSuggested() {
      const auto = el("button", {type: "button", class: "emoji-option emoji-auto", dataset: {emoji: ""},
        "aria-label": "Auto emoji", onclick: () => pickEmoji(null)},
      el("span", {"aria-hidden": "true"}, "✨"), el("span", {class: "emoji-auto-label"}, "Auto"));
      const ideas = state.suggested.length ? state.suggested.map((emoji) => emojiButton(emoji, true))
        : [el("span", {class: "emoji-hint"}, "Type a name for ideas, or pick one below")];
      suggestedRow.replaceChildren(auto, ...ideas);
    }

    function emojiButton(emoji, suggested = false) {
      return el("button", {type: "button", class: `emoji-option${suggested ? " is-suggested" : ""}`,
        dataset: {emoji}, "aria-label": emoji, onclick: () => pickEmoji(emoji)}, emoji);
    }

    function pickEmoji(emoji) {
      state.emoji = state.emoji === emoji ? null : emoji;
      ownEmoji.value = "";
      paint();
    }

    function swatch(colour, name) {
      return el("button", {type: "button", role: "radio", "aria-label": name, title: name,
        class: `swatch${colour ? "" : " swatch-auto"}`, dataset: {colour: colour || ""},
        style: colour ? {"--c": colour} : null,
        onclick: () => { state.colour = colour; paint(); }});
    }

    let suggestTimer = null;
    function suggestSoon() {
      clearTimeout(suggestTimer);
      suggestTimer = setTimeout(suggest, 220);
    }

    async function suggest() {
      try {
        const reply = await App.api.get(`/api/looks?name=${encodeURIComponent(state.name)}`);
        state.suggested = reply.suggested;
        drawSuggested();
        paint();
      } catch (err) { /* Ideas are a nicety; the pickers still work. */ }
    }

    // Bring every control in line with the state.
    function paint() {
      const autoEmoji = keptAuto("emoji") || state.suggested[0] || "✨";
      const shownEmoji = state.emoji || autoEmoji;
      previewEmoji.textContent = shownEmoji;
      previewName.textContent = state.name.trim() || "Your new habit";
      describeSoon();
      preview.style.setProperty("--c", state.colour || keptAuto("colour") || "#7C4DFF");
      preview.classList.toggle("is-auto-colour", !state.colour && !keptAuto("colour"));

      form.querySelectorAll(".emoji-option").forEach((button) => {
        const picked = button.dataset.emoji === (state.emoji || "");
        button.classList.toggle("is-picked", picked);
        button.setAttribute("aria-pressed", String(picked));
      });
      swatches.querySelectorAll(".swatch").forEach((button) => {
        const picked = button.dataset.colour === (state.colour || "");
        button.classList.toggle("is-picked", picked);
        button.setAttribute("aria-checked", String(picked));
      });
      groupTabs.querySelectorAll(".emoji-group").forEach((button, index) => {
        button.setAttribute("aria-selected", String(index === state.group));
      });

      scheduleButtons.querySelectorAll(".segment").forEach((button) => {
        const picked = button.dataset.value === state.schedule;
        button.classList.toggle("is-picked", picked);
        button.setAttribute("aria-checked", String(picked));
      });
      const schedule = pickerChoices && pickerChoices.schedules.find((choice) => choice.value === state.schedule);
      daysBox.hidden = !(schedule && schedule.shows_weekdays);
      targetBox.hidden = !(schedule && schedule.shows_weekly_target);
      dayChips.querySelectorAll(".day-chip").forEach((chip) => {
        const on = state.weekdays.has(Number(chip.dataset.day));
        chip.classList.toggle("is-on", on);
        chip.setAttribute("aria-pressed", String(on));
      });
      stepperValue.textContent = String(state.weekly_target);
      minus.disabled = state.weekly_target <= 1;
      plus.disabled = state.weekly_target >= 7;
      stepperDots.querySelectorAll(".stepper-dot").forEach((dot, index) => {
        dot.classList.toggle("is-on", index < state.weekly_target);
      });

      const hasUnit = Boolean(state.unit.trim());
      goalInput.disabled = !hasUnit;
      goalInput.placeholder = hasUnit ? "e.g. 20" : "Add a Unit first";
      goalUnit.textContent = hasUnit ? state.unit.trim() : "";
      form.style.setProperty("--c", state.colour || keptAuto("colour") || "#7C4DFF");
    }

    // The preview's line, worded by the API as the Habit list will word it; a refusal shows instead.
    let describeTimer = null;
    let described = "";
    function describeSoon() {
      if (!state.schedule) return;
      const sent = JSON.stringify(formValue());
      if (sent === described) return;
      described = sent;
      clearTimeout(describeTimer);
      describeTimer = setTimeout(async () => {
        try {
          const preview = await App.api.post("/api/habits/describe", JSON.parse(sent));
          previewNote.textContent = preview.description ?? preview.problem;
        } catch (err) {
          previewNote.textContent = err.message;
        }
      }, 150);
    }

    const sheet = App.ui.sheet({title, content: form});
    sheet.panel.classList.add("habit-sheet");
    drawSuggested();
    paint();
    (pickerChoices ? Promise.resolve() : App.api.get("/api/looks").then((choices) => { pickerChoices = choices; }))
      .then(() => { drawPickers(); paint(); })
      .catch(App.ui.error);
    if (state.name) suggest();
    // A new Habit starts at its name; editing doesn't pop the phone's keyboard over the sheet.
    if (!habit) setTimeout(() => nameInput.focus({preventScroll: true}), 350);
    return sheet;
  }

  function field(label, control, id, hint) {
    return el("div", {class: "field"},
      el("label", {class: "field-label", for: id}, label, hint ? el("span", {class: "field-hint"}, hint) : null),
      control);
  }

  App.habits = {openSheet, row};
  App.registerTab("habits", {load});
})();
