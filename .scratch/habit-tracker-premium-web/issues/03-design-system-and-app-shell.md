# 03: Dark luxe design system and app shell

**What to build:** The foundation every screen will use:
- **Assets:** commit the font (Plus Jakarta Sans woff2 and its OFL licence) from the approved assets folder named in the spec. Build `static/icons/sprite.svg` from the Lucide SVGs with a committed stdlib script in `tools/`, and add Lucide's LICENSE.
- **Tokens:** a design-token stylesheet with near-black backgrounds, glass surfaces, hairline strokes, text colours at ≥4.5:1, 8 gems, a 4-point spacing scale, radii, a type scale with 3 weights, and motion curves.
- **Components:**
  - glass card
  - progress ring and multi-ring
  - icon button with a proper name
  - `⋯` action menu, opened by click and by long-press
  - a dialog stack on native `<dialog>`/`showModal()`, with focus trapped and restored and only the top dialog closed by Escape
  - a single toast slot: newest replaces the last, Undo lasts about 10 seconds, and the timer pauses on touch or focus
  - skeleton placeholders
  - visible focus rings and 44px targets
- **Shell:**
  - a hash router (`#/today`, `#/habits`, `#/habit/<id>`, `#/insights`, `#/day/<date>`)
  - a glass bottom tab bar with Lucide icons (Today, Habits, Insights)
  - a floating gem **+**
  - the reload policy (only on a new Day or when the tab becomes visible again, never mid-request or mid-input)
- **Manifest and icons:** a dark manifest, the status-bar meta and a new dark gem app icon (SVG and PNGs).
- **Packaging:** `static/**/*` package-data globs and content types for `.woff2` and `.svg`.

Re-skin the existing screens onto the new tokens and components just enough that the whole app keeps working in the dark theme. The full screen redesigns are tickets 04-07.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 6-11, 19, 32, 33; Implementation Decisions on assets, packaging, front-end structure)

**Blocked by:** None (can start immediately)

**Status:** done

- [x] The font, the sprite (built by the committed script), and licence files are in `static/`; a test checks that every file `index.html` references, including the font and sprite, is package data and is served with the right content type
- [x] Tokens and components exist and are documented at the top of their files, so later tickets reuse them rather than inventing their own
- [x] Dialogs: focus moves in and returns on close, only the top one closes on Escape, and the background is inert. Checked by hand
- [x] The router, tab bar, floating **+**, toast slot and skeletons work at 375×812 and 430×932, checked by hand with screenshots in `screenshots/`
- [x] No emoji left in the interface chrome (tabs, section icons, buttons)
- [x] All existing tests still pass

## Comments

- Closed: merged into `premium-web` at dcbd625; code-review fixes merged at 8ed1ff9 (409 tests pass).
