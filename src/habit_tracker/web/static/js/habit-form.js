// The Add / Edit Habit dialog: one full-screen dialog with a sticky Cancel / Save footer.
//
//   App.habitForm.open()               Add a Habit (POST /api/habits)
//   App.habitForm.open({id: 3})        Edit Habit 3 (PATCH /api/habits/3), looked up in GET /api/habits
//   App.habitForm.open({habit: row})   Edit from a GET /api/habits row you already have
//
// Each resolves to the dialog handle (or null if the Habit couldn't be found). On Save it closes,
// toasts the server's message and redraws the current screen (App.reload).
//
// It holds the name; the Schedule (Every day / On these weekdays with day chips / N days a week with
// a stepper, offered by GET /api/looks); a "Measure it?" switch revealing Unit and Daily goal; and a
// "Look" row opening the icon and gem picker sheet, each with "Automatic". The hero at the top is the
// Habit as it will look, with its Schedule line from POST /api/habits/describe (quiet: worded by the
// server, debounced, never an error colour).
//
// A refusal shows under the field it is about (the error's `field`, see js/core.js) and focus moves
// there. An edit sends only what changed. Archive and Delete are not in this form: they live in the
// ⋯ menus and on Habit detail.

(function () {
  "use strict";

  const {el, icon, glyph, button} = App.ui;
  const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  const SCHEDULE_ICONS = {EVERY_DAY: "repeat", ON_THESE_WEEKDAYS: "calendar-days", WEEKLY_TARGET: "target"};
  const AUTO_LOOK = {icon: "sparkles", colour: "#A78BFA"};  // before the name suggests anything
  let choices = null;  // GET /api/looks, fetched once
  let forms = 0;

  async function open({id = null, habit = null} = {}) {
    try {
      if (!habit && id !== null && id !== undefined) habit = await find(id);
      if (!choices) choices = await App.api.get("/api/looks");
    } catch (err) {
      App.ui.error(err);
      return null;
    }
    return build(habit);
  }

  async function find(id) {
    const habits = await App.api.get("/api/habits");
    const found = [...habits.active, ...habits.archived].find((one) => String(one.id) === String(id));
    if (!found) throw new Error("That Habit isn't here any more.");
    return found;
  }

  function build(habit) {
    const uid = `habit-form-${++forms}`;
    const errorNodes = {};  // each field's error line, by the field's name
    const editing = Boolean(habit);
    const state = {
      name: editing ? habit.name : "",
      schedule: editing ? habit.schedule : choices.schedules[0].value,
      // Only a Weekdays Schedule starts with its days ticked; the others list all seven.
      weekdays: new Set(editing && habit.schedule === "ON_THESE_WEEKDAYS" ? habit.weekdays : []),
      weekly_target: editing && habit.weekly_target ? habit.weekly_target : 3,
      measured: Boolean(editing && habit.unit),
      unit: editing && habit.unit ? habit.unit : "",
      daily_goal: editing && habit.daily_goal !== null && habit.daily_goal !== undefined ? String(habit.daily_goal) : "",
      icon: editing ? habit.chosen_icon : null,  // null: automatic
      colour: editing ? habit.chosen_colour : null,
    };
    const start = editing ? sent(state) : null;
    // What "Automatic" shows: the name's suggestion, else (editing) the look it has now.
    let suggestion = {icon: null, colour: null};
    const auto = () => ({
      icon: suggestion.icon || (editing && !habit.chosen_icon ? habit.icon : AUTO_LOOK.icon),
      colour: suggestion.colour || (editing && !habit.chosen_colour ? habit.colour : AUTO_LOOK.colour),
    });
    const look = () => ({icon: state.icon || auto().icon, colour: state.colour || auto().colour});

    // Hero: the Habit as it will look ------------------------------------------------------------
    const heroGlyph = el("span", {class: "form-hero-glyph"});
    const heroName = el("p", {class: "form-hero-name"});
    const heroLine = el("p", {class: "form-hero-line", "aria-live": "polite"});
    const hero = el("div", {class: "form-hero"}, heroGlyph,
      el("div", {class: "form-hero-text"}, heroName, heroLine));

    // Name ------------------------------------------------------------------------------------------
    const nameInput = el("input", {class: "field-input form-name-input", id: `${uid}-name`, type: "text", maxlength: "60",
      autocomplete: "off", autocapitalize: "sentences", enterkeyhint: "done", spellcheck: "true",
      placeholder: "Read, Stretch, Morning run", value: state.name});
    nameInput.addEventListener("input", () => { state.name = nameInput.value; paint(); suggestSoon(); });
    nameInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); nameInput.blur(); }
    });

    // Schedule --------------------------------------------------------------------------------------
    const segments = choices.schedules.map((choice) => el("button", {type: "button", class: "segment", role: "radio",
      dataset: {value: choice.value}, onclick: () => { state.schedule = choice.value; paint(); }},
    icon(SCHEDULE_ICONS[choice.value] || "repeat"), el("span", {}, choice.label)));
    const segmented = el("div", {class: "segmented", role: "radiogroup", "aria-labelledby": `${uid}-schedule-label`}, segments);
    roving(segmented, segments, 3, (node) => node.click());

    const dayChips = DAYS.map((day, index) => el("button", {type: "button", class: "day-chip", "aria-label": day,
      "aria-pressed": "false", dataset: {day: String(index)}, onclick: () => {
        if (state.weekdays.has(index)) state.weekdays.delete(index); else state.weekdays.add(index);
        clearError("weekdays");
        paint();
      }}, day[0]));
    const daysBox = el("div", {class: "schedule-detail"},
      el("div", {class: "day-chips", role: "group", "aria-label": "Days of the week"}, dayChips),
      errorLine("weekdays"));

    const stepperValue = el("output", {class: "stepper-value num", "aria-live": "polite"});
    const stepperCaption = el("span", {class: "stepper-caption"});
    const minus = el("button", {type: "button", class: "stepper-button", "aria-label": "One day fewer",
      onclick: () => step(-1)}, icon("minus"));
    const plus = el("button", {type: "button", class: "stepper-button", "aria-label": "One day more",
      onclick: () => step(1)}, icon("plus"));
    const stepperDots = el("div", {class: "stepper-dots", "aria-hidden": "true"}, DAYS.map(() => el("span", {class: "stepper-dot"})));
    const targetBox = el("div", {class: "schedule-detail"},
      el("div", {class: "stepper"}, minus, el("div", {class: "stepper-middle"}, stepperValue, stepperCaption), plus),
      stepperDots, errorLine("weekly_target"));
    function step(by) {
      state.weekly_target = Math.max(1, Math.min(7, state.weekly_target + by));
      clearError("weekly_target");
      paint();
      stepperValue.classList.remove("is-bumping");
      void stepperValue.offsetWidth;  // restart the animation
      stepperValue.classList.add("is-bumping");
    }

    // Measure it? -----------------------------------------------------------------------------------
    const measureSwitch = el("button", {type: "button", class: "switch", role: "switch", id: `${uid}-measure`,
      "aria-labelledby": `${uid}-measure-label`, "aria-describedby": `${uid}-measure-hint`,
      onclick: () => {
        state.measured = !state.measured;
        clearError("unit");
        clearError("daily_goal");
        paint();
        if (state.measured && !state.unit) unitInput.focus();
      }}, el("span", {class: "switch-thumb"}));
    const unitInput = el("input", {class: "field-input", id: `${uid}-unit`, type: "text", maxlength: "30",
      autocomplete: "off", autocapitalize: "off", enterkeyhint: "next", placeholder: "pages, km, glasses", value: state.unit});
    const goalInput = el("input", {class: "field-input goal-input", id: `${uid}-goal`, type: "text", inputmode: "decimal",
      autocomplete: "off", enterkeyhint: "done", placeholder: "20", value: state.daily_goal});
    const goalUnit = el("span", {class: "goal-unit", "aria-hidden": "true"});
    unitInput.addEventListener("input", () => { state.unit = unitInput.value; clearError("unit"); paint(); });
    goalInput.addEventListener("input", () => { state.daily_goal = goalInput.value; clearError("daily_goal"); paint(); });
    unitInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); goalInput.focus(); }
    });
    goalInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); goalInput.blur(); }
    });
    const measureBox = el("div", {class: "measure-fields", id: `${uid}-measure-fields`},
      field("Unit", unitInput, "unit"),
      field("Daily goal", el("div", {class: "goal-box"}, goalInput, goalUnit), "daily_goal", "optional"));
    measureSwitch.setAttribute("aria-controls", measureBox.id);

    // Look ------------------------------------------------------------------------------------------
    const lookGlyph = el("span", {class: "look-row-glyph"});
    const lookValue = el("span", {class: "look-row-value"});
    const lookRow = el("button", {type: "button", class: "look-row", id: `${uid}-look`, "aria-haspopup": "dialog",
      "aria-describedby": `${uid}-look-error`, onclick: () => openLookPicker()},
    lookGlyph,
    el("span", {class: "look-row-text"}, el("span", {class: "look-row-label"}, "Look"), lookValue),
    icon("chevron-right", {className: "look-row-chevron"}));

    // Errors -----------------------------------------------------------------------------------------
    const formError = el("p", {class: "field-error form-error", role: "alert", hidden: true});
    function errorLine(key) {
      const node = el("p", {class: "field-error", id: `${uid}-${key}-error`, hidden: true});
      errorNodes[key] = node;
      return node;
    }
    function field(label, control, key, hint = null) {
      const input = control.matches("input") ? control : control.querySelector("input");
      input.setAttribute("aria-describedby", `${uid}-${key}-error`);
      return el("div", {class: "field"},
        el("label", {class: "field-label", for: input.id}, label, hint ? el("span", {class: "field-hint"}, hint) : null),
        control, errorLine(key));
    }
    // The control each field's error belongs to (and where focus goes).
    const controls = {
      name: () => nameInput,
      schedule: () => segments.find((s) => s.dataset.value === state.schedule) || segments[0],
      weekdays: () => dayChips[0],
      weekly_target: () => (plus.disabled ? minus : plus),
      unit: () => unitInput,
      daily_goal: () => goalInput,
      look: () => lookRow,
    };
    const lineFor = {schedule: "weekdays"};  // the Schedule's own refusals show under its details

    function showError(key, message) {
      clearErrors();
      const box = errorNodes[lineFor[key] || key];
      const control = controls[key] && controls[key]();
      if (!box || !control || control.closest("[hidden]") || box.parentElement.closest("[hidden]")) {
        formError.replaceChildren(icon("triangle-exclamation-point", {size: "sm"}), el("span", {}, message));
        formError.hidden = false;
        formError.scrollIntoView({block: "nearest"});
        return;
      }
      box.replaceChildren(icon("triangle-exclamation-point", {size: "sm"}), el("span", {}, message));
      box.hidden = false;
      box.setAttribute("role", "alert");
      control.setAttribute("aria-invalid", "true");
      box.classList.remove("is-shaking");
      void box.offsetWidth;
      box.classList.add("is-shaking");
      control.focus({preventScroll: true});
      control.scrollIntoView({block: "center", behavior: App.ui.reducedMotion() ? "auto" : "smooth"});
    }
    function clearError(key) {
      const box = errorNodes[key];
      if (box) { box.hidden = true; box.removeAttribute("role"); }
      const control = controls[key] && controls[key]();
      if (control) control.removeAttribute("aria-invalid");
      if (key === "weekly_target") { minus.removeAttribute("aria-invalid"); plus.removeAttribute("aria-invalid"); }
      if (key === "weekdays") dayChips.forEach((chip) => chip.removeAttribute("aria-invalid"));
      formError.hidden = true;
    }
    function clearErrors() { Object.keys(errorNodes).forEach(clearError); }
    nameInput.addEventListener("input", () => clearError("name"));

    // The form ---------------------------------------------------------------------------------------
    const form = el("form", {class: "habit-form", id: uid, novalidate: true},
      hero,
      field("Name", nameInput, "name"),
      el("fieldset", {class: "field form-section"},
        el("legend", {class: "field-label", id: `${uid}-schedule-label`}, "Schedule"),
        segmented, daysBox, targetBox),
      el("div", {class: "form-section measure"},
        el("div", {class: "measure-row"},
          el("div", {class: "measure-text"},
            el("span", {class: "measure-label", id: `${uid}-measure-label`}, "Measure it?"),
            el("span", {class: "measure-hint", id: `${uid}-measure-hint`}, "Count pages or km, with a Daily goal")),
          measureSwitch),
        measureBox),
      el("div", {class: "form-section"}, lookRow, errorLine("look")),
      formError);

    const submit = el("button", {type: "submit", form: uid, class: "button button-primary form-save"},
      icon("check"), el("span", {}, editing ? "Save changes" : "Add habit"));
    const submitLabel = submit.querySelector("span");
    const cancel = button({label: "Cancel", variant: "secondary", onclick: () => dialog.close()});

    let saving = false;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (saving) return;
      if (state.measured && !state.unit.trim()) {
        showError("unit", "Give it a Unit, such as pages or km, or switch Measure it off.");
        return;
      }
      const value = editing ? changes() : sent(state);
      if (editing && !Object.keys(value).length) {
        dialog.close();
        App.ui.toast(`Nothing to change in ${habit.name}`);
        return;
      }
      saving = true;
      submit.disabled = true;
      submitLabel.textContent = "Saving…";
      try {
        const reply = editing
          ? await App.api.patch(`/api/habits/${habit.id}`, value)
          : await App.api.post("/api/habits", value);
        dialog.close();
        App.ui.toast(reply.message || "Saved");
        App.reload();
      } catch (err) {
        showError(err.field, err.message);
      } finally {
        saving = false;
        submit.disabled = false;
        submitLabel.textContent = editing ? "Save changes" : "Add habit";
      }
    });

    // What to send ----------------------------------------------------------------------------------
    // The whole form, as Add sends it (and the preview describes it).
    function sent(s) {
      const unit = s.measured ? s.unit.trim() : "";
      return {
        name: s.name,
        schedule: s.schedule,
        weekdays: [...s.weekdays].sort((a, b) => a - b),
        weekly_target: s.weekly_target,
        unit,
        daily_goal: unit ? s.daily_goal.trim() : "",
        icon: s.icon,
        colour: s.colour,
      };
    }

    // Only what an edit changed: the Schedule as a whole, the Unit, the Daily goal, the look.
    function changes() {
      const now = sent(state);
      const value = {};
      if (now.name.trim() !== start.name.trim()) value.name = now.name;
      if (scheduleKey(now) !== scheduleKey(start)) {
        Object.assign(value, {schedule: now.schedule, weekdays: now.weekdays, weekly_target: now.weekly_target});
      }
      if (now.unit !== start.unit) value.unit = now.unit;
      if (now.unit && (now.daily_goal !== start.daily_goal || now.unit !== start.unit)) value.daily_goal = now.daily_goal;
      if (now.icon !== start.icon) {
        value.icon = now.icon;
        if (habit.chosen_emoji) value.emoji = null;  // a picked icon replaces an emoji chosen before icons
      }
      if (now.colour !== start.colour) value.colour = now.colour;
      return value;
    }

    function scheduleKey(value) {
      if (value.schedule === "ON_THESE_WEEKDAYS") return `${value.schedule}:${value.weekdays.join("")}`;
      if (value.schedule === "WEEKLY_TARGET") return `${value.schedule}:${value.weekly_target}`;
      return value.schedule;
    }

    // Drawing ------------------------------------------------------------------------------------------
    function paint() {
      const shown = look();
      const gem = shown.colour;
      dialog.node.style.setProperty("--gem", gem);
      heroGlyph.replaceChildren(glyph({icon: shown.icon, colour: gem}, {size: 56}));
      heroName.textContent = state.name.trim() || (editing ? habit.name : "Your new habit");
      heroName.classList.toggle("is-placeholder", !state.name.trim());

      segments.forEach((segment) => {
        const picked = segment.dataset.value === state.schedule;
        segment.classList.toggle("is-picked", picked);
        segment.setAttribute("aria-checked", String(picked));
        segment.tabIndex = picked ? 0 : -1;
      });
      const schedule = choices.schedules.find((choice) => choice.value === state.schedule);
      daysBox.hidden = !(schedule && schedule.shows_weekdays);
      targetBox.hidden = !(schedule && schedule.shows_weekly_target);
      dayChips.forEach((chip) => {
        const on = state.weekdays.has(Number(chip.dataset.day));
        chip.classList.toggle("is-on", on);
        chip.setAttribute("aria-pressed", String(on));
      });
      stepperValue.textContent = String(state.weekly_target);
      stepperCaption.textContent = state.weekly_target === 1 ? "day a week" : "days a week";
      minus.disabled = state.weekly_target <= 1;
      plus.disabled = state.weekly_target >= 7;
      stepperDots.querySelectorAll(".stepper-dot").forEach((dot, index) => dot.classList.toggle("is-on", index < state.weekly_target));

      measureSwitch.setAttribute("aria-checked", String(state.measured));
      measureBox.hidden = !state.measured;
      const unit = state.unit.trim();
      goalUnit.textContent = unit;
      goalInput.style.setProperty("--unit-room", `${Math.min(unit.length, 14) * 0.6 + 1.5}em`);

      lookGlyph.replaceChildren(glyph({icon: shown.icon, colour: gem}, {size: 36}));
      const iconLabel = (choices.icons.find((one) => one.name === shown.icon) || {label: "Icon"}).label;
      const gemName = (choices.gems.find((one) => one.colour.toUpperCase() === String(gem).toUpperCase()) || {name: "Custom colour"}).name;
      const automatic = !state.icon && !state.colour;
      lookValue.replaceChildren(el("span", {}, `${iconLabel} · ${gemName}`),
        automatic ? el("span", {class: "look-row-badge"}, "Automatic") : null);
      describeSoon();
    }

    // The quiet Schedule line: worded by the server, after a pause, never an error colour.
    let describeTimer = null;
    let described = "";
    function describeSoon() {
      const value = sent(state);
      const key = JSON.stringify([value.schedule, value.weekdays, value.weekly_target, value.unit, value.daily_goal]);
      if (key === described) return;
      described = key;
      clearTimeout(describeTimer);
      describeTimer = setTimeout(async () => {
        try {
          const reply = await App.api.post("/api/habits/describe", value);
          if (described !== key) return;
          heroLine.textContent = reply.description ?? reply.problem;
          heroLine.classList.toggle("is-problem", !reply.description);
        } catch (err) { /* the line is a nicety; Save still says what's wrong */ }
      }, heroLine.textContent ? 350 : 0);
    }

    // Ideas for "Automatic" from the name, as the server will pick them.
    let suggestTimer = null;
    function suggestSoon() {
      clearTimeout(suggestTimer);
      suggestTimer = setTimeout(suggest, 220);
    }
    async function suggest() {
      const name = state.name;
      try {
        const reply = await App.api.get(`/api/looks?name=${encodeURIComponent(name)}`);
        if (name !== state.name) return;
        suggestion = editing && name.trim() === habit.name ? {icon: null, colour: null}
          : {icon: reply.suggested_icon, colour: reply.suggested_gem};
        paint();
      } catch (err) { /* the picker still works */ }
    }

    // The look picker: gem and icon, each with Automatic. Changes show at once behind it.
    function openLookPicker() {
      const gemOptions = [null, ...choices.gems.map((gem) => gem.colour)].map((colour) => {
        const gem = choices.gems.find((one) => one.colour === colour);
        return el("button", {type: "button", role: "radio", class: `swatch${colour ? "" : " swatch-auto"}`,
          "aria-label": colour ? gem.name : "Automatic gem", title: colour ? gem.name : "Automatic",
          style: colour ? {"--gem": colour} : null, dataset: {value: colour || ""},
          onclick: () => { state.colour = colour; clearError("look"); paintPicker(); paint(); }},
        colour ? null : icon("sparkles", {size: "sm"}));
      });
      const iconOptions = [null, ...choices.icons.map((one) => one.name)].map((name) => {
        const label = name ? choices.icons.find((one) => one.name === name).label : "Automatic icon";
        return el("button", {type: "button", role: "radio", class: `icon-option${name ? "" : " is-auto"}`,
          "aria-label": label, title: name ? label : "Automatic", dataset: {value: name || ""},
          onclick: () => { state.icon = name; clearError("look"); paintPicker(); paint(); }},
        icon(name || "sparkles"), name ? null : el("span", {class: "icon-option-auto"}, "Auto"));
      });
      const gemGroup = el("div", {class: "swatches", role: "radiogroup", "aria-label": "Gem"}, gemOptions);
      const iconGroup = el("div", {class: "icon-options", role: "radiogroup", "aria-label": "Icon"}, iconOptions);
      roving(gemGroup, gemOptions, 5, (node) => node.click());
      roving(iconGroup, iconOptions, 6, (node) => node.click());

      const previewGlyph = el("span", {});
      const previewText = el("p", {class: "look-preview-text"});
      const reset = button({label: "Use automatic", icon: "sparkles", variant: "quiet", className: "look-reset",
        onclick: () => { state.icon = null; state.colour = null; paintPicker(); paint(); }});
      const content = el("div", {class: "look-picker"},
        el("div", {class: "look-preview"}, previewGlyph,
          el("div", {class: "look-preview-body"}, previewText,
            el("p", {class: "look-preview-hint"}, "Automatic picks from the name, so Read gets a book."))),
        el("h3", {class: "field-label look-group-label"}, "Gem"), gemGroup,
        el("h3", {class: "field-label look-group-label"}, "Icon"), iconGroup);

      function paintPicker() {
        const shown = look();
        picker.node.style.setProperty("--gem", shown.colour);
        previewGlyph.replaceChildren(glyph({icon: shown.icon, colour: shown.colour}, {size: 56}));
        const iconLabel = (choices.icons.find((one) => one.name === shown.icon) || {label: "Icon"}).label;
        const gem = choices.gems.find((one) => one.colour.toUpperCase() === String(shown.colour).toUpperCase());
        previewText.textContent = `${iconLabel} · ${gem ? gem.name : "Custom colour"}`;
        reset.disabled = !state.icon && !state.colour;
        for (const [nodes, value] of [[gemOptions, state.colour || ""], [iconOptions, state.icon || ""]]) {
          nodes.forEach((node) => {
            const picked = node.dataset.value === value;
            node.classList.toggle("is-picked", picked);
            node.setAttribute("aria-checked", String(picked));
            node.tabIndex = picked ? 0 : -1;
          });
        }
      }

      const done = button({label: "Done", variant: "primary", onclick: () => picker.close()});
      const picker = App.ui.dialog({title: "Look", content, footer: [reset, done], className: "look-sheet"});
      paintPicker();
    }

    // Open: a new Habit starts at its name; editing doesn't pop the phone keyboard over the form.
    const dialog = App.ui.dialog({title: editing ? "Edit habit" : "New habit", content: form, footer: [cancel, submit],
      variant: "full", className: "habit-form-dialog", focus: editing ? null : nameInput});
    paint();
    if (state.name) suggest();
    return dialog;
  }

  // Arrow keys move between radios (left/right by one, up/down by a row of `columns`); Tab enters
  // the group at the picked one. `pick` chooses the radio arrived at.
  function roving(group, nodes, columns, pick) {
    group.addEventListener("keydown", (event) => {
      const at = nodes.indexOf(document.activeElement);
      if (at < 0) return;
      const moves = {ArrowRight: 1, ArrowLeft: -1, ArrowDown: columns, ArrowUp: -columns};
      let next = null;
      if (event.key in moves) next = Math.max(0, Math.min(nodes.length - 1, at + moves[event.key]));
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = nodes.length - 1;
      if (next === null) return;
      event.preventDefault();
      nodes[next].focus();
      pick(nodes[next]);
    });
  }

  App.habitForm = {open};
})();
