// ui: shared pieces every tab draws with. Put new shared widgets (number pad, confetti) here.
//
//   App.ui.el("p", {class: "x", onclick: fn}, "text", childNode, ...)  build DOM safely (no innerHTML)
//   App.ui.toast("Checked in Read.")                                  short message at the bottom
//   App.ui.toast("Archived Read.", {action: {label: "Restore", run: fn}})
//   App.ui.error(err)                                                 a red toast with err.message, and a
//                                                                     Restore button when err.archivedHabit is set
//   const sheet = App.ui.sheet({title: "Add habit", content: node, onClose})  ...  sheet.close()
//   App.ui.emptyState({art: "🌱", title, text, button: {label, run}})
//   App.ui.sweepRing(panel, fromOffset)  slide the done ring's fill from where it was to where it is now
//   App.ui.allDone(report)               confetti and the "All done" cheer for a report whose all_done is true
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
    const message = err && err.message ? err.message : String(err);
    const name = err && err.archivedHabit;
    const action = name ? {label: "Restore", run: () => App.habits.restore(name)} : null;
    return toast(message, {error: true, duration: 5000, action});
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

  // The done ring (Today's hero) animates from its old offset; call after redrawing the panel.
  function sweepRing(panel, fromOffset) {
    const fill = panel && panel.querySelector(".ring-fill");
    if (!fill || fromOffset === null || fromOffset === undefined) return;
    const target = fill.getAttribute("stroke-dashoffset");
    fill.setAttribute("stroke-dashoffset", fromOffset);
    fill.getBoundingClientRect();  // apply the old offset first so the change animates
    requestAnimationFrame(() => fill.setAttribute("stroke-dashoffset", target));
  }

  // The big celebration once a change makes every due Habit Done (the API's all_done).
  function allDone(report) {
    if (!report || !report.all_done) return;
    App.ui.confetti();
    App.ui.cheer(report.is_today ? "All done today!" : "All done that day!");
  }

  App.ui = {el, toast, error, sheet, emptyState, numberPad, sweepRing, allDone};

  // Confetti, cheer and a tap buzz (ticket 02). All of them skip the motion when the user asks for less.
  //   App.ui.confetti()                         a big burst from the top of the screen
  //   App.ui.confetti({x, y, count: 16, power}) a small pop from a point (a tapped button)
  //   App.ui.cheer("All done today!")           a bouncing banner with a short chime
  //   App.ui.buzz()                             a tiny vibration where the phone supports it

  const CONFETTI_COLOURS = ["#FF5C8A", "#FFB020", "#2EC4B6", "#7C4DFF", "#3A86FF", "#FF7A45", "#22C55E", "#F72585"];

  function reducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function confetti({x = null, y = null, count = 140, power = 1} = {}) {
    if (reducedMotion()) return;
    const canvas = el("canvas", {class: "confetti", "aria-hidden": "true"});
    const ratio = window.devicePixelRatio || 1;
    const width = window.innerWidth;
    const height = window.innerHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    document.body.append(canvas);
    const context = canvas.getContext("2d");
    context.scale(ratio, ratio);
    const burst = x !== null;
    const pieces = Array.from({length: count}, () => {
      const angle = burst ? Math.random() * Math.PI * 2 : Math.PI / 2 + (Math.random() - 0.5) * 1.4;
      const speed = (burst ? 3 + Math.random() * 4 : 6 + Math.random() * 9) * power;
      return {
        x: burst ? x : width * (0.15 + Math.random() * 0.7),
        y: burst ? y : -10 - Math.random() * 40,
        vx: Math.cos(angle) * speed * (burst ? 1 : 0.6),
        vy: burst ? Math.sin(angle) * speed - 2 : Math.random() * 3,
        size: (burst ? 5 : 7) + Math.random() * 6,
        spin: Math.random() * Math.PI,
        spinSpeed: (Math.random() - 0.5) * 0.3,
        colour: CONFETTI_COLOURS[Math.floor(Math.random() * CONFETTI_COLOURS.length)],
        round: Math.random() < 0.3,
      };
    });
    const lifetime = burst ? 900 : 2600;
    const started = performance.now();
    function frame(now) {
      const age = now - started;
      context.clearRect(0, 0, width, height);
      context.globalAlpha = Math.max(0, 1 - Math.max(0, age - lifetime * 0.6) / (lifetime * 0.4));
      for (const piece of pieces) {
        piece.vy += burst ? 0.25 : 0.18;
        piece.vx *= 0.985;
        piece.x += piece.vx;
        piece.y += piece.vy;
        piece.spin += piece.spinSpeed;
        context.save();
        context.translate(piece.x, piece.y);
        context.rotate(piece.spin);
        context.fillStyle = piece.colour;
        if (piece.round) {
          context.beginPath();
          context.arc(0, 0, piece.size / 2.6, 0, Math.PI * 2);
          context.fill();
        } else {
          context.fillRect(-piece.size / 2, -piece.size / 4, piece.size, piece.size / 2);
        }
        context.restore();
      }
      if (age < lifetime) requestAnimationFrame(frame);
      else canvas.remove();
    }
    requestAnimationFrame(frame);
  }

  function cheer(text) {
    document.querySelectorAll(".cheer").forEach((old) => old.remove());
    const banner = el("div", {class: "cheer", role: "status"},
      el("span", {class: "cheer-art", "aria-hidden": "true"}, "🎉"),
      el("span", {class: "cheer-text"}, text));
    document.body.append(banner);
    chime();
    setTimeout(() => banner.classList.add("is-leaving"), 2200);
    setTimeout(() => banner.remove(), 2600);
  }

  // A soft three-note "ta-da" with the Web Audio API; silent where it isn't available.
  function chime() {
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return;
    try {
      const audio = new Audio();
      [523.25, 659.25, 783.99, 1046.5].forEach((pitch, index) => {
        const start = audio.currentTime + index * 0.09;
        const tone = audio.createOscillator();
        const volume = audio.createGain();
        tone.type = "triangle";
        tone.frequency.value = pitch;
        volume.gain.setValueAtTime(0.0001, start);
        volume.gain.exponentialRampToValueAtTime(0.12, start + 0.02);
        volume.gain.exponentialRampToValueAtTime(0.0001, start + 0.35);
        tone.connect(volume).connect(audio.destination);
        tone.start(start);
        tone.stop(start + 0.4);
      });
      setTimeout(() => audio.close(), 1200);
    } catch (err) {
      // No sound is fine.
    }
  }

  function buzz() {
    if (navigator.vibrate && !reducedMotion()) navigator.vibrate(12);
  }

  Object.assign(App.ui, {confetti, cheer, buzz});
})();
