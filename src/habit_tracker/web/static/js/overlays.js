// overlays: everything that floats over a screen. Built on native <dialog> + showModal(), so focus
// is trapped inside, the page behind is inert, and Escape closes only the top dialog.
//
//   const d = App.ui.dialog({
//     title: "New habit",              // the dialog's name; focus lands on it unless `focus` is given
//     content: node,                   // the scrolling body
//     footer: [cancelButton, saveButton] or null,   // a sticky footer (stays above the phone keyboard)
//     variant: "sheet" | "full" | "center",         // bottom sheet (default), whole screen, or centred
//     focus: inputNode,                // optional: what to focus first
//     onClose: () => {},               // after it has gone; focus is back on what opened it
//     className: "habit-sheet",
//   });
//   d.close();  d.node (the <dialog>);  d.body;  App.ui.dialogOpen() is true while any is open
//   App.ui.sheet({title, content, onClose})   the old name, kept for callers: a bottom-sheet dialog
//
//   App.ui.menu(anchorOrPoint, [{label, icon, run, danger, disabled}, "divider", ...])
//     the ⋯ action menu next to a button (or at {x, y}); arrow keys move, Escape closes
//   App.ui.menuButton({label: "More for Read", items: () => [...]})   a 44px ⋯ button opening that menu
//   App.ui.longPress(node, (point) => ...)    press and hold (or right-click) on node; the click after is swallowed
//
//   App.ui.toast("Updated Stretch")           one toast at a time; the newest replaces the last
//   App.ui.toast("Removed 15 pages", {action: {label: "Undo", run}})   lasts 10s; paused while touched or focused
//   App.ui.error(err)                          an error toast (with Restore when err.archivedHabitId is set)
//
//   App.ui.numberPad({title, unit, habit, chips: [{label, value}], submit: async (text) => {...}})
//     a sheet with a keypad; a rejected submit keeps it open and shakes

(function () {
  "use strict";

  const {el, icon, iconButton, button, glyph, buzz} = App.ui;
  const stack = [];
  let ids = 0;

  // Dialogs ----------------------------------------------------------------------------------------

  function dialog({title, content, footer = null, variant = "sheet", focus = null, onClose = null, className = ""}) {
    const opener = document.activeElement;
    const openerLabel = opener && opener.getAttribute ? opener.getAttribute("aria-label") : null;
    const titleId = `dialog-title-${++ids}`;
    const titleNode = el("h2", {class: "dialog-title heading", id: titleId, tabindex: "-1"}, title);
    const body = el("div", {class: "dialog-body"}, content);
    const node = el("dialog", {class: `dialog dialog-${variant} ${className}`.trim(), "aria-labelledby": titleId},
      el("header", {class: "dialog-head"}, titleNode, iconButton({icon: "x", label: "Close", onclick: () => handle.close()})),
      body,
      footer ? el("footer", {class: "dialog-foot"}, footer) : null);

    let closed = false;
    let finished = false;
    // Leave the modal state first, so the page is no longer inert and focus can go back to the opener.
    const finish = () => {
      if (finished) return;
      finished = true;
      if (node.contains(document.querySelector(".toast-slot"))) placeToastSlot(node);
      if (node.open) node.close();
      node.remove();
      const index = stack.indexOf(handle);
      if (index >= 0) stack.splice(index, 1);
      restoreFocus(opener, openerLabel);
      if (onClose) onClose();
    };
    const handle = {
      node, body, panel: node,
      close() {
        if (closed) return;
        closed = true;
        node.classList.add("is-closing");
        if (App.ui.reducedMotion()) finish();
        else setTimeout(finish, 240);
      },
    };

    // Escape fires `cancel` on the top modal only; close it with its exit animation.
    node.addEventListener("cancel", (event) => { event.preventDefault(); handle.close(); });
    // If the browser closes it some other way, tidy up all the same.
    node.addEventListener("close", () => { if (!closed) { closed = true; finish(); } });
    // A tap on the backdrop (the <dialog> itself, outside its content) closes it.
    node.addEventListener("click", (event) => { if (event.target === node) handle.close(); });

    document.body.append(node);
    node.showModal();
    stack.push(handle);
    (focus || titleNode).focus({preventScroll: true});
    return handle;
  }

  // Put focus back on what opened a dialog; if a redraw replaced it, on its twin with the same name.
  function restoreFocus(opener, label) {
    let target = opener && opener.isConnected ? opener : null;
    if (!target && label) {
      target = [...document.querySelectorAll("[aria-label]")].find((node) => node.getAttribute("aria-label") === label && !node.closest("dialog"));
    }
    if (target && typeof target.focus === "function") target.focus({preventScroll: true});
  }

  // Full-screen dialogs fit what the phone keyboard leaves visible, so their sticky footer (Save,
  // Delete) stays on screen: css/components.css sizes .dialog-full by these two variables.
  if (window.visualViewport) {
    const viewport = window.visualViewport;
    const fit = () => {
      document.documentElement.style.setProperty("--viewport-height", `${Math.round(viewport.height)}px`);
      document.documentElement.style.setProperty("--viewport-top", `${Math.round(viewport.offsetTop)}px`);
    };
    viewport.addEventListener("resize", fit);
    viewport.addEventListener("scroll", fit);
    fit();
  }

  function sheet({title, content, onClose} = {}) {
    return dialog({title, content, onClose});
  }

  function dialogOpen() {
    return stack.length > 0 || Boolean(document.querySelector("dialog[open]"));
  }

  // Menus ------------------------------------------------------------------------------------------

  function menu(anchor, items) {
    const opener = anchor instanceof Element ? anchor : document.activeElement;
    const buttons = [];
    const list = el("div", {role: "menu", class: "menu-list"}, items.map((item) => {
      if (item === "divider") return el("div", {class: "menu-divider", role: "separator"});
      const node = el("button", {type: "button", role: "menuitem", class: `menu-item${item.danger ? " is-danger" : ""}`,
        disabled: Boolean(item.disabled), onclick: () => choose(item)},
      item.icon ? icon(item.icon) : null, el("span", {}, item.label));
      buttons.push(node);
      return node;
    }));
    const node = el("dialog", {class: "menu", "aria-label": "Actions"}, list);

    const openerLabel = opener && opener.getAttribute ? opener.getAttribute("aria-label") : null;
    let closed = false;
    const finish = () => {
      if (node.open) node.close();
      node.remove();
      restoreFocus(opener, openerLabel);
    };
    // Choosing an item closes at once (its action may open a dialog that must find focus on the opener);
    // Escape and a tap outside fade it out.
    const close = (animate = true) => {
      if (closed) return;
      closed = true;
      if (!animate || App.ui.reducedMotion()) return finish();
      node.classList.add("is-closing");
      setTimeout(finish, 150);
    };
    const choose = (item) => {
      close(false);
      item.run();
    };

    node.addEventListener("cancel", (event) => { event.preventDefault(); close(); });
    node.addEventListener("close", () => { if (!closed) { closed = true; finish(); } });
    node.addEventListener("click", (event) => { if (event.target === node) close(); });
    node.addEventListener("keydown", (event) => {
      const enabled = buttons.filter((b) => !b.disabled);
      const at = enabled.indexOf(document.activeElement);
      let next = null;
      if (event.key === "ArrowDown") next = enabled[(at + 1) % enabled.length];
      else if (event.key === "ArrowUp") next = enabled[(at - 1 + enabled.length) % enabled.length];
      else if (event.key === "Home") next = enabled[0];
      else if (event.key === "End") next = enabled[enabled.length - 1];
      else if (event.key === "Tab") { event.preventDefault(); return; }
      if (next) { event.preventDefault(); next.focus(); }
    });

    document.body.append(node);
    node.showModal();
    place(node, anchor);
    const first = buttons.find((b) => !b.disabled);
    if (first) first.focus({preventScroll: true});
    return {close};
  }

  // Put the menu under (or above) its anchor, right-aligned to it, inside the screen.
  function place(node, anchor) {
    const margin = 12;
    const box = anchor instanceof Element ? anchor.getBoundingClientRect()
      : {left: anchor.x, right: anchor.x, top: anchor.y, bottom: anchor.y};
    const width = node.offsetWidth;
    const height = node.offsetHeight;
    let left = Math.min(box.right, window.innerWidth - margin) - width;
    left = Math.max(margin, left);
    const below = box.bottom + 6;
    const fitsBelow = below + height < window.innerHeight - margin;
    const top = fitsBelow ? below : Math.max(margin, box.top - 6 - height);
    node.style.left = `${left}px`;
    node.style.top = `${top}px`;
    node.style.setProperty("--menu-origin", `${fitsBelow ? "top" : "bottom"} right`);
  }

  function menuButton({label, items, icon: iconName = "ellipsis", className = ""}) {
    const node = iconButton({icon: iconName, label, className: `menu-button ${className}`.trim(),
      attrs: {"aria-haspopup": "menu"},
      onclick: (event) => { event.stopPropagation(); menu(node, typeof items === "function" ? items() : items); }});
    return node;
  }

  function longPress(node, onPress, {delay = 480} = {}) {
    let timer = null;
    let start = null;
    let fired = false;
    const cancel = () => { clearTimeout(timer); timer = null; };
    node.classList.add("has-long-press");
    node.addEventListener("pointerdown", (event) => {
      if (event.button !== 0 || event.pointerType === "mouse") return;
      fired = false;
      start = {x: event.clientX, y: event.clientY};
      cancel();
      timer = setTimeout(() => {
        fired = true;
        buzz();
        onPress({x: start.x, y: start.y});
      }, delay);
    });
    node.addEventListener("pointermove", (event) => {
      if (timer && start && Math.hypot(event.clientX - start.x, event.clientY - start.y) > 10) cancel();
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach((type) => node.addEventListener(type, cancel));
    // A finished long-press must not also count as a tap.
    node.addEventListener("click", (event) => {
      if (fired) { fired = false; event.preventDefault(); event.stopPropagation(); }
    }, true);
    // Right-click (and some phones' own long-press) opens the same menu.
    node.addEventListener("contextmenu", (event) => {
      event.preventDefault();
      if (fired) return;
      cancel();
      onPress({x: event.clientX, y: event.clientY});
    });
  }

  // Toast ------------------------------------------------------------------------------------------

  let current = null;

  function toast(message, {error = false, action = null, duration = null} = {}) {
    const slot = document.querySelector(".toast-slot");
    if (current) current.drop();
    const life = action ? 10000 : duration || (error ? 6000 : 3500);
    const item = el("div", {class: `toast${error ? " is-error" : ""}`, style: {"--life": `${life}ms`}},
      icon(error ? "triangle-exclamation-point" : "circle-check"),
      el("span", {class: "toast-text"}, message),
      action ? el("button", {type: "button", class: "toast-action", onclick: () => { handle.dismiss(); action.run(); }}, action.label) : null,
      action ? el("span", {class: "toast-life", "aria-hidden": "true"}) : null);

    let remaining = life;
    let started = Date.now();
    let timer = setTimeout(() => handle.dismiss(), remaining);
    let hovered = false;
    let focused = false;
    const pause = () => {
      if (!timer) return;
      clearTimeout(timer);
      timer = null;
      remaining -= Date.now() - started;
      item.classList.add("is-paused");
    };
    const resume = () => {
      if (timer || hovered || focused || !item.isConnected) return;
      started = Date.now();
      remaining = Math.max(remaining, 2500);
      timer = setTimeout(() => handle.dismiss(), remaining);
      item.classList.remove("is-paused");
    };
    item.addEventListener("pointerenter", () => { hovered = true; pause(); });
    item.addEventListener("pointerdown", () => { hovered = true; pause(); });
    item.addEventListener("pointerleave", () => { hovered = false; resume(); });
    item.addEventListener("focusin", () => { focused = true; pause(); });
    item.addEventListener("focusout", () => { focused = false; resume(); });

    const handle = {
      dismiss() {
        clearTimeout(timer);
        if (!item.isConnected) return;
        item.classList.add("is-leaving");
        setTimeout(() => item.remove(), 200);
        if (current === handle) current = null;
      },
      drop() {
        clearTimeout(timer);
        item.remove();
      },
    };
    current = handle;
    placeToastSlot();
    slot.replaceChildren(item);
    return handle;
  }

  // A modal dialog makes the rest of the page inert and sits above it, so a toast (and its Undo)
  // raised while one is open goes inside the top dialog; it returns to the page when that closes.
  function placeToastSlot(leaving = null) {
    const slot = document.querySelector(".toast-slot");
    if (!slot) return;
    const open = stack.filter((handle) => handle.node !== leaving);
    const host = open.length ? open[open.length - 1].node : document.body;
    if (slot.parentElement !== host) host.append(slot);
  }

  function error(err) {
    const message = err && err.message ? err.message : String(err);
    const id = err && err.archivedHabitId;
    const action = id ? {label: "Restore", run: () => App.habits.restore({id})} : null;
    return toast(message, {error: true, action});
  }

  // Number pad -------------------------------------------------------------------------------------

  function numberPad({title, unit, habit = null, chips = [], submit}) {
    let typed = "";
    const amount = el("span", {class: "pad-amount"});
    const display = el("div", {class: "pad-display", "aria-live": "polite"},
      habit ? glyph(habit, {size: 40}) : null,
      amount,
      unit ? el("span", {class: "pad-unit"}, unit) : null);
    const addButton = button({label: "Add", variant: "primary", block: true, onclick: () => send()});
    const addLabel = addButton.querySelector("span");

    const show = () => {
      amount.textContent = typed || "0";
      amount.classList.toggle("is-placeholder", !typed);
      addButton.disabled = !typed;
      const shown = typed.replace(/\.$/, "");
      addLabel.textContent = typed ? `Add ${shown}${unit ? ` ${unit}` : ""}` : "Add";
    };
    const press = (key) => {
      buzz();
      if (key === "back") typed = typed.slice(0, -1);
      else if (key === ".") { if (!typed.includes(".")) typed = (typed || "0") + "."; }
      else if (typed.replace(".", "").length < 7) typed = typed === "0" ? key : typed + key;
      show();
    };
    const shake = () => {
      display.classList.remove("is-shaking");
      void display.offsetWidth;  // restart the animation
      display.classList.add("is-shaking");
    };
    let busy = false;
    const send = async () => {
      if (!typed || busy) return;
      busy = true;
      addButton.disabled = true;
      try {
        await submit(typed);
        handle.close();
      } catch (err) {
        shake();
        error(err);
        addButton.disabled = false;
      } finally {
        busy = false;
      }
    };

    const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "back"].map((key) =>
      el("button", {type: "button", class: `pad-key${key === "back" ? " is-back" : ""}`,
        "aria-label": key === "back" ? "Delete" : key === "." ? "Decimal point" : key,
        onclick: () => press(key)}, key === "back" ? icon("chevron-left", {size: "lg"}) : key));
    const chipRow = chips.length
      ? el("div", {class: "pad-chips"}, chips.map((chip) =>
        el("button", {type: "button", class: "chip", onclick: () => { typed = String(chip.value); buzz(); show(); }},
          icon("target", {size: "sm"}), chip.label)))
      : null;
    const content = el("div", {class: "pad", style: habit ? App.ui.gemStyle(habit.colour) : {}},
      display, chipRow, el("div", {class: "pad-keys"}, keys), addButton);

    const handle = dialog({title, content, className: "pad-dialog"});
    handle.node.style.setProperty("--gem", (habit && habit.colour) || "var(--accent)");
    // Typing works while the pad is the top dialog (its own keydown, not the page's).
    handle.node.addEventListener("keydown", (event) => {
      if (event.target instanceof HTMLButtonElement && event.key === "Enter") return;
      if (/^[0-9.]$/.test(event.key)) press(event.key);
      else if (event.key === "Backspace") press("back");
      else if (event.key === "Enter") send();
      else return;
      event.preventDefault();
    });
    show();
    return handle;
  }

  Object.assign(App.ui, {dialog, sheet, dialogOpen, menu, menuButton, longPress, toast, error, numberPad});
})();
