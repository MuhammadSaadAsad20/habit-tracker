// ui: shared pieces every tab draws with. Put new shared widgets (number pad, confetti) here.
//
//   App.ui.el("p", {class: "x", onclick: fn}, "text", childNode, ...)  build DOM safely (no innerHTML)
//   App.ui.toast("Checked in Read.")                                  short message at the bottom
//   App.ui.toast("Archived Read.", {action: {label: "Restore", run: fn}})
//   App.ui.error(err)                                                 a red toast with err.message
//   const sheet = App.ui.sheet({title: "Add habit", content: node, onClose})  ...  sheet.close()
//   App.ui.emptyState({art: "🌱", title, text, button: {label, run}})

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

  App.ui = {el, toast, error, sheet, emptyState};
})();
