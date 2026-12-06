// ui: shared pieces every tab draws with. Put new shared widgets (number pad, confetti) here.
//
//   App.ui.el("p", {class: "x", onclick: fn}, "text", childNode, ...)  build DOM safely (no innerHTML)
//   App.ui.toast("Checked in Read.")                                  short message at the bottom
//   App.ui.toast("Archived Read.", {action: {label: "Restore", run: fn}})
//   App.ui.error(err)                                                 a red toast with err.message
//   const sheet = App.ui.sheet({title: "Add habit", content: node, onClose})  ...  sheet.close()
//   App.ui.emptyState({art: "🌱", title, text, button: {label, run}})
//   App.ui.numberPad({title, unit, colour, emoji, chips: [{label, value}], submit: async (text) => {...}})
//     a sheet with a big keypad; submit gets the typed text, and a rejection keeps the sheet open

(function () {
  "use strict";

  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
      else if (key === "class") node.className = value;
      else if (key === "style" && typeof value === "object") {
        for (const [property, setting] of Object.entries(value)) {
          if (property.startsWith("--")) node.style.setProperty(property, setting);  // CSS custom properties
          else node.style[property] = setting;
        }
      }
      else if (key === "dataset") Object.assign(node.dataset, value);
      else if (value === true) node.setAttribute(key, "");
      else node.setAttribute(key, value);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function toast(message, {error = false, action = null, duration = 3500} = {}) {
    const box = document.querySelector(".toasts");
    const item = el("div", {class: `toast${error ? " is-error" : ""}`, role: error ? "alert" : "status"},
      el("span", {class: "toast-text"}, message));
    const dismiss = () => {
      if (!item.isConnected) return;
      item.classList.add("is-leaving");
      setTimeout(() => item.remove(), 200);
    };
    if (action) {
      const life = Math.max(duration, 6000);
      item.classList.add("has-action");
      item.style.setProperty("--life", `${life}ms`);
      item.append(el("button", {type: "button", class: "toast-action", onclick: () => { dismiss(); action.run(); }},
        action.label));
    }
    box.append(item);
    while (box.children.length > 3) box.firstElementChild.remove();
    setTimeout(dismiss, action ? Math.max(duration, 6000) : duration);
    return {dismiss};
  }

  function error(err) {
    return toast(err && err.message ? err.message : String(err), {error: true, duration: 5000});
  }

  function sheet({title, content, onClose} = {}) {
    const close = () => {
      if (!backdrop.isConnected) return;
      backdrop.remove();
      document.removeEventListener("keydown", onKey);
      if (onClose) onClose();
    };
    const onKey = (event) => { if (event.key === "Escape") close(); };
    const panel = el("div", {class: "sheet", role: "dialog", "aria-modal": "true", "aria-label": title},
      el("div", {class: "sheet-header"},
        el("h2", {class: "sheet-title"}, title),
        el("button", {type: "button", class: "sheet-close", "aria-label": "Close", onclick: close}, "✕")),
      content);
    const backdrop = el("div", {class: "sheet-backdrop", onclick: (event) => { if (event.target === backdrop) close(); }},
      panel);
    document.addEventListener("keydown", onKey);
    document.body.append(backdrop);
    return {close, panel};
  }

  function emptyState({art, title, text, button}) {
    return el("div", {class: "empty-state"},
      el("div", {class: "empty-state-art", "aria-hidden": "true"}, art),
      el("h2", {}, title),
      text ? el("p", {}, text) : null,
      button ? el("button", {type: "button", class: "button button-primary", onclick: button.run}, button.label) : null);
  }

  function buzz() {
    if (navigator.vibrate) navigator.vibrate(8);
  }

  function numberPad({title, unit, colour, emoji, chips = [], submit}) {
    let typed = "";
    const amount = el("span", {class: "pad-amount"});
    const display = el("div", {class: "pad-display", "aria-live": "polite"},
      emoji ? el("span", {class: "pad-emoji", "aria-hidden": "true"}, emoji) : null,
      amount,
      unit ? el("span", {class: "pad-unit"}, unit) : null);
    const addButton = el("button", {type: "button", class: "button button-primary pad-submit", onclick: () => send()},
      "Add");

    const show = () => {
      amount.textContent = typed || "0";
      amount.classList.toggle("is-placeholder", !typed);
      addButton.disabled = !typed;
      const shown = typed.replace(/\.$/, "");
      addButton.textContent = typed ? `Add ${shown}${unit ? ` ${unit}` : ""}` : "Add";
    };
    const press = (key) => {
      buzz();
      if (key === "⌫") typed = typed.slice(0, -1);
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
        sheetHandle.close();
      } catch (err) {
        shake();
        error(err);
        addButton.disabled = false;
      } finally {
        busy = false;
      }
    };

    const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "⌫"].map((key) =>
      el("button", {type: "button", class: `pad-key${key === "⌫" ? " is-back" : ""}`,
        "aria-label": key === "⌫" ? "Delete" : key === "." ? "Decimal point" : key,
        onclick: () => press(key)}, key));
    const chipRow = chips.length
      ? el("div", {class: "pad-chips"}, chips.map((chip) =>
        el("button", {type: "button", class: "pad-chip", onclick: () => { typed = String(chip.value); buzz(); show(); }},
          chip.label)))
      : null;
    const content = el("div", {class: "pad", style: colour ? {"--c": colour} : {}},
      display, chipRow, el("div", {class: "pad-keys"}, keys), addButton);

    const onKey = (event) => {
      if (/^[0-9.]$/.test(event.key)) press(event.key);
      else if (event.key === "Backspace") press("⌫");
      else if (event.key === "Enter") send();
      else return;
      event.preventDefault();
    };
    document.addEventListener("keydown", onKey);
    const sheetHandle = sheet({title, content, onClose: () => document.removeEventListener("keydown", onKey)});
    show();
    return sheetHandle;
  }

  App.ui = {el, toast, error, sheet, emptyState, numberPad};
})();
