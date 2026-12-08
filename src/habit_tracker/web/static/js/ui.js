// ui: builders for the components in css/components.css. Every screen draws with these; build DOM
// only through them (no innerHTML: Habit names are user text).
//
//   App.ui.el("p", {class: "x", onclick: fn, style: {"--gem": hex}}, "text", node, ...)   any element
//   App.ui.svg("circle", {cx: 5})                       an SVG element
//   App.ui.icon("flame", {size: "sm"|"lg"|"xl", label}) a Lucide icon from /icons/sprite.svg (ids = tools/lucide file names);
//                                                       decorative unless given a label
//   App.ui.glyph(habit, {size: 44})                     a Habit's icon (habit.icon) or legacy emoji in its gem tile
//   App.ui.gemStyle(hex)                                {"--gem": hex} for a style attribute (checked hex only)
//   App.ui.button({label, icon, variant: "primary"|"secondary"|"quiet"|"danger", block, onclick, type})
//   App.ui.iconButton({icon, label, onclick, variant: "glass"|"gem", pressed})   44px, label becomes aria-label
//   App.ui.card({tag: "article", interactive, glowing, gem, class}, ...children)   a .glass-card
//   App.ui.ring({fraction, size: 40, stroke: 4, gem, label, centre})                one progress ring
//   App.ui.multiRing({rings: [{fraction, gem}], size: 140, stroke, gap, label, centre})  concentric rings, outermost first
//   App.ui.setRing(ringNode, fraction)                  move a ring (or each ring of a multi-ring, given an array); it sweeps
//   App.ui.skeleton("today"|"list"|"detail")            placeholder for a screen's first load
//   App.ui.emptyState({icon, title, text, button: {label, icon, run}})
//   App.ui.celebrate(text)                              the one gem bloom (skipped motion when reduced) and a status line
//   App.ui.buzz()                                       a tiny vibration where supported
//   App.ui.reducedMotion()                              whether the user asked for less motion
//
// Overlays (dialogs, menus, toasts, number pad) are in js/overlays.js.

(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const SPRITE = "/icons/sprite.svg";
  const HEX = /^#[0-9A-Fa-f]{6}$/;

  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    setAttributes(node, attrs);
    append(node, children);
    return node;
  }

  function svg(tag, attrs = {}, ...children) {
    const node = document.createElementNS(SVG_NS, tag);
    setAttributes(node, attrs);
    append(node, children);
    return node;
  }

  function setAttributes(node, attrs) {
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
      else if (key === "class") node.setAttribute("class", value);
      else if (key === "style" && typeof value === "object") {
        for (const [property, setting] of Object.entries(value)) {
          if (setting === null || setting === undefined) continue;
          if (property.startsWith("--")) node.style.setProperty(property, setting);  // CSS custom properties
          else node.style[property] = setting;
        }
      }
      else if (key === "dataset") Object.assign(node.dataset, value);
      else if (value === true) node.setAttribute(key, "");
      else node.setAttribute(key, String(value));
    }
  }

  function append(node, children) {
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
  }

  function icon(name, {size = null, label = null, className = ""} = {}) {
    const classes = ["icon", size && `icon-${size}`, className].filter(Boolean).join(" ");
    const attrs = label ? {class: classes, role: "img", "aria-label": label} : {class: classes, "aria-hidden": "true", focusable: "false"};
    return svg("svg", attrs, svg("use", {href: `${SPRITE}#${name}`}));
  }

  function gemStyle(hex) {
    return HEX.test(hex || "") ? {"--gem": hex} : {};
  }

  // A Habit's look: its Lucide icon when it has one (ticket 02), else its emoji (older looks).
  function glyph(habit, {size = null, className = ""} = {}) {
    const style = {...gemStyle(habit.colour), "--glyph-size": size ? `${size}px` : null};
    const inner = habit.icon ? icon(habit.icon) : el("span", {"aria-hidden": "true"}, habit.emoji || "");
    return el("span", {class: `glyph ${className}`.trim(), style, "aria-hidden": "true"}, inner);
  }

  function button({label, icon: iconName = null, variant = "secondary", block = false, onclick = null, type = "button", className = "", attrs = {}}) {
    const classes = ["button", `button-${variant}`, block && "button-block", className].filter(Boolean).join(" ");
    return el("button", {type, class: classes, onclick, ...attrs}, iconName ? icon(iconName) : null, el("span", {}, label));
  }

  function iconButton({icon: iconName, label, onclick = null, variant = null, pressed = null, className = "", attrs = {}}) {
    const classes = ["icon-button", variant && `is-${variant}`, className].filter(Boolean).join(" ");
    return el("button", {type: "button", class: classes, "aria-label": label, title: label, onclick,
      "aria-pressed": pressed === null ? null : String(pressed), ...attrs}, icon(iconName));
  }

  function card({tag = "article", interactive = false, glowing = false, gem = null, className = "", attrs = {}} = {}, ...children) {
    const classes = ["glass-card", interactive && "is-interactive", glowing && "is-glowing", className].filter(Boolean).join(" ");
    return el(tag, {class: classes, style: gemStyle(gem), ...attrs}, ...children);
  }

  // Rings ------------------------------------------------------------------------------------------

  function circle(cls, radius, centre, stroke, fraction) {
    const length = 2 * Math.PI * radius;
    const node = svg("circle", {class: cls, cx: centre, cy: centre, r: radius, "stroke-width": stroke,
      "stroke-dasharray": length.toFixed(2), "stroke-dashoffset": (length * (1 - clamp(fraction))).toFixed(2)});
    node.dataset.length = String(length);
    if (cls === "ring-fill" && !(fraction > 0)) node.classList.add("is-empty");
    return node;
  }

  function ring({fraction = 0, size = 40, stroke = 4, gem = null, label = null, centre = null} = {}) {
    return multiRing({rings: [{fraction, gem}], size, stroke, gap: 0, label, centre});
  }

  function multiRing({rings, size = 140, stroke = null, gap = null, label = null, centre = null}) {
    const count = Math.max(1, rings.length);
    const width = stroke || Math.max(3, Math.min(10, (size * 0.36) / count - 2));
    const space = gap === null ? Math.max(2, width * 0.45) : gap;
    const middle = size / 2;
    const drawing = svg("svg", {viewBox: `0 0 ${size} ${size}`, "aria-hidden": "true"});
    rings.forEach((one, index) => {
      const radius = middle - width / 2 - index * (width + space) - 2;
      if (radius <= width) return;
      const group = svg("g", {style: gemStyle(one.gem)});
      group.append(circle("ring-track", radius, middle, width, 1), circle("ring-fill", radius, middle, width, one.fraction));
      drawing.append(group);
    });
    const attrs = label ? {role: "img", "aria-label": label} : {"aria-hidden": "true"};
    return el("div", {class: `ring${rings.length > 1 ? " multi-ring" : ""}`, style: {width: `${size}px`, height: `${size}px`}, ...attrs},
      drawing, centre ? el("div", {class: "ring-centre"}, centre) : null);
  }

  // Move a ring's fill to a new fraction (one number, or one per ring); the CSS transition sweeps it.
  function setRing(ringNode, fractions) {
    const fills = [...ringNode.querySelectorAll(".ring-fill")];
    const list = Array.isArray(fractions) ? fractions : [fractions];
    fills.forEach((fill, index) => {
      const fraction = clamp(list[index] ?? list[list.length - 1]);
      const length = Number(fill.dataset.length);
      fill.classList.toggle("is-empty", !(fraction > 0));
      fill.setAttribute("stroke-dashoffset", (length * (1 - fraction)).toFixed(2));
    });
  }

  function clamp(value) {
    return Math.max(0, Math.min(1, Number(value) || 0));
  }

  // Placeholders -----------------------------------------------------------------------------------

  function skeleton(kind = "list") {
    const block = (cls) => el("div", {class: `skeleton-block ${cls}`});
    const parts = {
      today: [block("skeleton-hero"), block("skeleton-card"), block("skeleton-card"), block("skeleton-card"), block("skeleton-card")],
      list: [block("skeleton-line"), block("skeleton-card"), block("skeleton-card"), block("skeleton-card")],
      detail: [block("skeleton-hero"), block("skeleton-card"), block("skeleton-card")],
    }[kind] || [block("skeleton-card")];
    return el("div", {class: "skeleton", "aria-busy": "true", "aria-label": "Loading"}, parts);
  }

  function emptyState({icon: iconName = "sparkles", title, text = null, button: action = null, gem = null}) {
    return el("div", {class: "empty-state"},
      el("span", {class: "glyph empty-state-art", style: gemStyle(gem), "aria-hidden": "true"}, icon(iconName)),
      el("h2", {class: "heading"}, title),
      text ? el("p", {}, text) : null,
      action ? button({label: action.label, icon: action.icon || null, variant: "primary", onclick: action.run}) : null);
  }

  // Motion and feedback ----------------------------------------------------------------------------

  function reducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function buzz() {
    if (navigator.vibrate && !reducedMotion()) navigator.vibrate(10);
  }

  const BLOOM_GEMS = ["#A78BFA", "#60A5FA", "#2DD4BF", "#F9A8D4"];

  function celebrate(text) {
    document.querySelectorAll(".bloom").forEach((old) => old.remove());
    const rings = BLOOM_GEMS.map((gem, index) => el("span", {class: "bloom-ring", style: {"--gem": gem, "--delay": `${index * 140}ms`}}));
    const node = el("div", {class: "bloom", role: "status"}, rings, text ? el("span", {class: "bloom-text"}, text) : null);
    document.body.append(node);
    setTimeout(() => node.remove(), 2400);
  }

  App.ui = {el, svg, icon, gemStyle, glyph, button, iconButton, card, ring, multiRing, setRing, skeleton, emptyState,
    reducedMotion, buzz, celebrate};
})();
