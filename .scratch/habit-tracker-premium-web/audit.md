# habit-tracker web app: audit before the "Dark luxe" redesign

Branch `web-app` @ 1786396, read only. I tested a separate server (`--local --port 8791`) on a temporary database (`scratchpad/premium/audit.db`) with 12 seeded Habits: daily, weekdays, a Weekly target, measured with and without a goal, one Archived, three weeks of history, and three awkward names (`<img src=x onerror=alert(1)>`, `Push/pull day`, `Read 50% #1 ?x`). I went through every flow at 375x812. Screenshots are in `scratchpad/premium/screens/`:

| File | Shows |
|---|---|
| 01-today-overflow-buttons-offscreen.jpg | One long Habit name pushes every card's ✓ and + buttons off the screen |
| 02-habits-list.jpg | The Habits list. The ✏️ is the only hint that a row does something |
| 03-habits-blank-while-loading.jpg | The tab is blank while it loads (no skeleton) |
| 04-edit-sheet-archive-delete-buried.jpg | Archive and Delete sit under "More", below Save, about 1075px down the sheet |
| 05-today.jpg | Today with normal names |
| 06-history-week-strip.jpg / 07-… | The History strip, and a backfill toast covering a card |
| 08-entries-sheet.jpg | The Entries sheet |
| 09-delete-confirm-stacked-sheets.jpg | The Delete sheet stacked on top of the Edit sheet |

Skills applied: design-audit (dimensions, reduction filter, phases), ui-ux-pro-max (priority table: a11y → touch → style → layout → type/colour → motion → forms → nav) and web-design-guidelines (Vercel rules from memory: focus, dialogs, overscroll, touch-action, Intl dates, copy).

Priority tags: **P0** blocks use or is a security hole · **P1** hurts UX a lot · **P2** refinement · **P3** polish.

---

## 1. Discoverability & UX flows (15)

1. **P0: The ✓ and + buttons fall off the right edge of the phone.** *Today/History cards, `today.css` `.card-list` grid + `.habit-name {white-space:nowrap}`.* Grid items keep `min-width:auto`, so a no-wrap name sets the min-content width of the shared track. The page grows to 446px wide, and the action buttons sit at x=377–429 on a 375px screen. This happens for **every card**, not only the long one. One realistic name such as "Read before bed 20 min" is already enough to cut off part of the button (card right edge at 391px). This is the most likely cause of "can't find the buttons". **Fix:** `grid-template-columns: minmax(0,1fr)` (or `li{min-width:0}`). Give each card its own layout and let names wrap to 2 lines with `line-clamp`. Add a "very long name" fixture to the manual checklist.
2. **P1: There is no way to edit, archive or delete from Today.** The cards only check in or log. Every management action is in the Habits tab, which a first-time user has no reason to open. **Fix:** long-press a card (and add a visible `⋯` overflow button, Lucide `more-horizontal`) to open an action menu: Edit · Entries · Archive · Delete. Tapping the card body opens a **Habit detail** screen.
3. **P1: Delete and Archive are buried.** *Edit sheet (`habit-edit.js`).* They sit below the emoji grid, the colour grid, the schedule, the unit and goal fields and the Save button, under a "MORE" heading at about 1075px of a 747px-tall sheet (04). Users never scroll a form past its Save button. **Fix:** move them out of the form. Put them in the overflow menu, and in the Habit detail header (`⋯`) or in a "Danger zone" section at the end of the detail screen. Do not put them in the edit form.
4. **P1: Habit list rows only hint at "edit" with a ✏️ emoji.** *`habits.js` `row()`.* Archived rows have no visible Restore button: you have to open the edit sheet and scroll to the bottom. **Fix:** each row gets a chevron (Lucide `chevron-right`) and a `⋯` menu. Archived rows show an inline **Restore** pill. Add swipe-left for Archive/Delete (with a button alternative).
5. **P1: Nothing tells a new user how to complete a Habit.** *The empty ring button on unmeasured cards.* It looks like a radio button with no label or hint, and tapping the card body does nothing. **Fix:** make the whole card body the check-in target for unmeasured Habits. Use a ring that fills on press (a "hold to complete" style, optional). Show a one-time coach mark on the first card: "Tap to complete · hold for options".
6. **P1: On measured cards, the Entries sheet hides behind a small "5/20 pages ›" chip** (23px tall). **Fix:** in Habit detail, Entries become a list. On the card, a tap on the body opens detail, + logs, and a long-press offers "View entries".
7. **P1: Deleting takes 5 steps and the keyboard covers the buttons.** Row → scroll → Delete… → second sheet with typed name → Delete forever. The typed field autofocuses, so the phone keyboard covers "Delete forever" (09). **Fix:** keep the typed confirmation (spec story 23), but use one full-screen confirm with the field and button above the keyboard (`visualViewport`-aware or sticky footer). Offer "Archive instead" as the primary button.
8. **P1: The Save button is below the fold** in both the Add and Edit sheets (submit at y≈1110 of a 747px sheet). Validation errors appear next to Save, not next to the field (for example "A Habit's name can't be blank." shows at the bottom). **Fix:** sticky footer with Save/Cancel. Put field errors under their field (`aria-describedby`) and scroll to and focus the first invalid field.
9. **P1: The Add/Edit form is one long wall.** It holds the name, 3 emoji rows plus 5 group tabs plus a free-text box, 9 swatches, the schedule, the unit and the goal. **Fix:** progressive disclosure. Step 1 is name, schedule and an optional measure. Look (icon and gem colour) becomes a compact row ("💧 Sapphire ›") that opens its own picker sheet.
10. **P2: History opens on today**, which repeats Today. On a Monday the whole strip is today plus 6 disabled future days (06). **Fix:** open on yesterday, or show a 5-week heatmap or month grid with the week strip pinned. Make the strip sticky when scrolling (right now it scrolls away, so you lose which Day you are editing).
11. **P2: Backfilling has no clear mode.** Past Days use the same cards as Today. The only cue is a "Looking back" kicker and a tip at the very bottom. **Fix:** a persistent amber "Editing Wed 2 Dec" banner with a "Back to today" action.
12. **P2: Toasts cover the bottom card and the Undo window is short.** Three toasts stack above the tab bar, over the content (07). Undo lasts 6s. **Fix:** a single toast slot with newest-replaces. Pause the timer on touch or focus. Allow 8–10s for Undo (WCAG 2.2.1 timing).
13. **P2: Toast copy is CLI wording, not app wording.** "Removed Entry #25." exposes database ids. "Checked in Gym on 2026-12-07." and "Updated Stretch from 2026-12-07." use ISO dates. **Fix:** the API rewrites these in `wording.py`, for example "Removed 15 pages" or "Gym done · today". Use relative or Intl dates ("Wed 2 Dec"). The Entries sheet also prints the raw `found.day` ISO string for past Days.
14. **P2: "Auto" emoji and colour don't match the name for existing Habits.** CLI-made and renamed Habits get an emoji by id: Read 🌱, Drink water 📚, Meditate 💧, Floss 🍎, renamed "Stretch" 🦷. The add sheet's Auto uses name suggestions, so the same choice behaves two ways. **Fix:** `default_look` should try `suggested_emojis(name)` first and fall back to id only when nothing matches. In the redesign, replace emoji with a Lucide icon set chosen by keyword, keeping emoji as an option.
15. **P3: "streak 0 days" is printed on every unstarted card**, which reads as a negative message. **Fix:** hide the streak below 1. Show a quiet "New" or the best streak in detail instead.

## 2. Visual design: what makes it read as "basic" (14)

1. **P1: Emoji everywhere instead of an icon system.** The tab bar (☀️🌈📅, greyscaled when inactive), section icons (📦🗑️♻️💡), schedule segments (🌞📅🎯), ✏️ affordances and 🔥 streaks all render differently per OS and look like a hobby project. **Fix:** inline Lucide SVGs at 1.75px stroke, 20/24px, `currentColor` (`sun`, `list-checks`, `calendar-days`, `flame`, `archive`, `trash-2`, `rotate-ccw`, `pencil`, `more-horizontal`, `plus`, `check`). Vendor them as one `icons.svg` sprite (`<use href>`) so there is no CDN.
2. **P1: The system font stack** (`ui-rounded`, Nunito fallback) renders as Segoe UI or Roboto on most phones. **Fix:** self-host a premium open-source variable font. Options: **Inter** (UI) or **Manrope**, with **Fraunces** or **Instrument Serif** for the big date and numbers. Or use **Geist** and **Geist Mono** for figures. Use `font-display:swap` and preload one woff2.
3. **P1: The bright pastel "kids' app" palette.** The cream background with a purple/orange radial wash, 11% tints and saturated fills reads playful, not luxe. **Fix:** a dark luxe token set:
   - `--bg #0B0B10`, `--surface rgba(255,255,255,.04)`, `--surface-2 rgba(255,255,255,.07)`, `--stroke rgba(255,255,255,.08)`
   - `--text #F4F2FA`, `--text-2 #A8A3B8` (≥7:1 / ≥4.5:1)
   - Gem accents tuned for dark: Ruby `#FF5A7A`, Amber `#FFB547`, Emerald `#34D399`, Sapphire `#60A5FA`, Amethyst `#A78BFA`, Topaz `#FACC15`, Aquamarine `#2DD4BF`, Rose quartz `#F9A8D4`
4. **P1: Card hierarchy is flat.** Every card has the same weight and done-state is a full colour flood, so a list of done cards becomes a wall of colour (05). **Fix:** glass cards (`backdrop-filter: blur(20px)`, 1px inner highlight, `--stroke` border). Done-state uses a gem-coloured ring and glow plus a check, not a full fill. Pending cards stay calm.
5. **P1: The hero is a loud gradient slab** (purple→pink→orange) with decorative circles. **Fix:** a dark hero with a big serif date and a large animated multi-ring (one thin ring per due Habit in its gem colour, or one ring plus per-Habit ticks). The count goes in tabular figures.
6. **P2: Progress bars are 8px pills on white.** **Fix:** per-card mini progress rings (32–40px) in the gem colour with a soft `drop-shadow` glow. Animate `stroke-dashoffset` with a spring curve.
7. **P2: Weights fight each other.** 800 is used for headings, chips, labels, buttons and toasts. **Fix:** 3 weights only (400/500/650). Set a type scale: 12/14/16/20/28/40, with -0.02em tracking on display sizes.
8. **P2: Uppercase 13px labels with 0.08em tracking** ("NAME", "EMOJI", "NOT DUE TODAY") look like a form template. **Fix:** sentence-case 13px `--text-2` labels. Section headers use quiet small caps or a hairline divider.
9. **P2: Spacing rhythm is inconsistent.** Card padding is 14px, sheets 20px, hero 22/20px, with gaps of 6/8/10/12/14/18px. **Fix:** a 4pt token scale (`--space-1..8`) used everywhere, and radii tokens of 12/20/28.
10. **P2: Shadows are tuned for a light theme** (`rgba(42,33,64,.08)`) and are invisible on dark. **Fix:** on dark, show elevation with surface lightness, a 1px top highlight, and coloured glow (`0 0 24px color-mix(in oklab, var(--gem) 35%, transparent)`) only on active or done elements.
11. **P2: The confetti, chime and bouncy overshoot easing (`cubic-bezier(.34,1.56,.64,1)`) on everything** feel toy-like. **Fix:** keep one celebratory moment, but use a subtle gem-coloured particle shimmer or ring "bloom". Use the `cubic-bezier(.2,.8,.2,1)` and spring families. Make the chime opt-in.
12. **P2: The cards replay their entrance animation on every reload.** That includes tab switches, the 60-second auto-refresh (`main.js`), `visibilitychange` and every History day pick (03, 06 show half-faded cards). It feels slow and janky. **Fix:** animate entrance once per session. Refreshes diff in place, and skeletons show only on the first load.
13. **P3: No loading state.** Tabs are blank until the fetch resolves (03). **Fix:** glass skeleton cards with a shimmer (shimmer off when reduced motion is on).
14. **P3: The manifest, theme colour and icon are light/purple** (`theme_color #7C4DFF`, `background_color #FFF7EF`, `apple-mobile-web-app-status-bar-style: default`). **Fix:** `#0B0B10`, `black-translucent` status bar, `<meta name="color-scheme" content="dark">`, and a new dark gem app icon (the PNGs must be regenerated).

## 3. Accessibility (12)

1. **P1: White text on gem fills fails contrast.** Tangerine 3.16:1, Amber 3.19:1, Green 3.30:1, Ocean 3.68:1 and Raspberry 4.1:1, all below 4.5:1. This affects done cards, the preview and buttons. **Fix:** on dark, put text in `--text` on glass and use the gem colour only for rings, icons and glows. If a gem fill carries text, use dark ink (`#0B0B10`) on it.
2. **P1: `--ink-faint #A49DB8` on white is 2.59:1.** It is used for hints, placeholders, "optional", cold streak chips and the emoji hint. The Not-due section's `opacity:.62` pushes everything inside it below AA. **Fix:** secondary text ≥4.5:1. Show "not due" with a label or icon, not opacity.
3. **P1: Sheets are not real modal dialogs.** Focus stays on the row behind the sheet (`activeElement` = `habit-row-button` after opening Edit). There is no focus trap, focus isn't returned on close, the background stays scrollable (no scroll lock, no `overscroll-behavior: contain`), and the background isn't `inert`. **Fix:** use the native `<dialog>` with `showModal()`, which gives a trap, `inert`, Escape and `::backdrop`. Focus the title or first field and restore focus to the trigger on close.
4. **P1: Escape closes every open sheet at once.** Each sheet adds its own `keydown` listener on `document`, so Escape on the Delete sheet also closes the Edit sheet (verified). The number pad's global key handler also stays active under other sheets. **Fix:** close only the topmost sheet (a stack in `ui.js`, or `<dialog>`'s `cancel` event).
5. **P1: Focus is lost on every redraw.** `panel.replaceChildren(...)` after a check-in, entry, day pick or the 60s auto-reload drops focus to `<body>` (verified after a History backfill). Keyboard and screen-reader users lose their place every minute. **Fix:** keyed DOM patching, or restore focus to the element with the same `data-habit` and role after redraw. Skip the auto-reload while focus is inside the panel.
6. **P1: Tap targets under 44px.** The progress "entries" chip is 23px tall. Not-due check buttons are 39×39. The History date input is 26px tall. Week-day buttons are 43px wide. **Fix:** at least 44×44 hit areas (pad with `::before` insets if the visual is smaller).
7. **P2: Colour alone carries meaning.** The week dots (All/Some/None/Nothing due) differ by colour and fill, the legend is `aria-hidden`, and "None" (red ring) and "Nothing due" (grey ring) look alike. **Fix:** distinct shapes or icons (filled check, half ring, empty ring, dash) plus the existing aria-labels.
8. **P2: Emoji-only controls have poor names.** Emoji picker buttons are labelled with the raw emoji (`aria-label="🏃"`), so screen readers say "person running" or nothing at all. The emoji tablist has `role=tab` but no `tabpanel`, no `aria-controls` and no arrow-key handling. Radio groups (swatches, schedule) don't support arrow keys or roving tabindex. **Fix:** proper names ("Running"), real radio inputs styled as chips, or the full ARIA keyboard pattern.
9. **P2: The measured card body is a `div` with `onclick`**, which is invisible to keyboard and screen readers. A button duplicates it, but the div still eats taps unpredictably. **Fix:** one real `<a>`/`<button>` per action. The card itself links to detail.
10. **P2: `.field-input:focus { outline: none }`** replaces the focus ring with an 18% tinted glow that is barely visible, especially on dark. **Fix:** a 2px `--focus` ring (`#FFFFFF` or the gem colour at ≥3:1) on `:focus-visible` everywhere.
11. **P2: Toasts.** Error toasts are `role=alert` inside an `aria-live=polite` region, so they may be announced twice. Action toasts disappear on a timer, and a keyboard user can't reach Undo in time. **Fix:** one live region and a focusable toast. Pause on focus and hover.
12. **P3: Decorative motion.** The empty-state art wobbles forever (`infinite`), and the chime plays without consent. Reduced motion is honoured globally (good), but sound isn't. **Fix:** no infinite animation. Sound is off by default.

## 4. Bugs & code issues (13)

1. **P0: The card overflow bug** (UX §1.1). `today.css` `.card-list{display:grid}` with nowrap `.habit-name`. Fix: `grid-template-columns:minmax(0,1fr)`.
2. **P1: A Habit with "/" in its name can't be edited, archived, restored or deleted from the app.** `routes/habits.py` uses `<name>` → `[^/]+`. wsgiref decodes `%2F` into `/` before routing, so `PATCH /api/habits/Push%2Fpull%20day` returns 404 "Not found." (verified). Habits can be made with "/" from the CLI or the Add sheet. **Fix:** address Habits by **id** in URLs (`/api/habits/<id>`), and expose `id` in `/api/habits` and report rows. This also hardens other awkward names.
3. **P1: A bad `Content-Length` header or a JSON body on a static GET causes a 500 and a traceback.** `Request.from_environ` runs for every request, outside `_api`'s try block. `int("abc")` raises ValueError, and invalid JSON on `GET /` raises HabitError, which escapes to wsgiref (both verified as 500). **Fix:** parse the body only for `/api/` non-GET requests, inside the try. Catch ValueError and return 400.
4. **P1: The 60-second auto-reload and `visibilitychange` reload** replay animations, lose focus and scroll anchoring, and can race a pending tap (a toggle in flight plus a reload). **Fix:** reload only when the Day changed or the tab regained visibility. Skip it if a request is in flight or focus is inside the panel.
5. **P2: Check-in confetti fires before the server confirms.** On error the card flips back but the celebration already played. Fix: celebrate on the reply.
6. **P2: `HEAD /` returns 404** (`_static` accepts only GET). Some link previewers and health checks use HEAD. Fix: treat HEAD as GET without a body.
7. **P2: `/api/habits/describe` returns 400 on every keystroke** while the form is invalid, which fills the console with errors during normal typing (seen in the console). Fix: return 200 `{description:null, problem:"…"}` for preview validation.
8. **P2: `refresh()` in `entries.js`** reads `card.querySelector(".entry-plus")` after reload. If the card left (archived elsewhere) or became non-measured it returns early, but `App.ui.allDone(report)` is skipped for History. Small, and it ties into §4.4. Fix it with the same in-place diffing.
9. **P2: Inconsistent "Auto" look between add and edit** (UX §1.14). The logic is split across `looks.default_look` (by id) and `picked_look` (by name), so the edit preview and the stored look can disagree.
10. **P2: Package data only covers `static/*` and `static/*/*`** (`pyproject.toml`). Fonts in `static/fonts/inter/…` or icon subfolders would silently be left out of an install. `CONTENT_TYPES` has no `.woff2` (it falls back to `mimetypes`, which on Windows may return `application/octet-stream`). **Fix for the redesign:** use `static/**/*` globs and add `".woff2": "font/woff2"`. Extend the static-files test to cover fonts and the sprite.
11. **P3: Dead or fragile code.** `ui.js`'s header comment mentions "coming soon" placeholder states that no longer exist. In `today.js`, `entryButton()` only wraps `App.entries.button`. `.check-circle` "ticket 02" comments are left over. The stray `"is-measured"` class is unused in CSS. The `streak-chip` 🔥 is set twice (JS emoji and the CSS greyscale filter for cold). `App.ui.sweepRing` is skipped on History. These are harmless but worth pruning during the rewrite.
12. **P3: `formValue()` always sends schedule, weekdays, unit and goal on edit**, even when untouched. The domain guards against it today ("Nothing to change"), but it is fragile: if the description or settings format ever changes, an unchanged form could write a new settings row "from today". Fix: send only the changed fields, as is already done for colour and emoji.
13. **P3: `history.js` load error fallback.** If `/api/week` fails for a picked Day it silently resets to today, and a real server error is hidden. Fix: show an inline error state with Retry.

## 5. Security (7)

1. **P0: Arbitrary file read (path traversal through backslashes on Windows).** *`api.py` `_static`.* The check splits only on `/`. wsgiref percent-decodes `PATH_INFO`, and Windows `Path.joinpath` treats `\` and drive letters as separators. Two requests I verified on port 8791 (local only):
   - `GET /..%5capi.py` and `GET /css/..%5c..%5capi.py` returned the server's source code.
   - `GET /C:%5cWindows%5cwin.ini` returned **`C:\Windows\win.ini`**, so any file the user can read is exposed. That includes the habit database and `~/.ssh` keys.

   The default `habit-web` binds `0.0.0.0` with no login, so **anyone on the same Wi-Fi can read the PC's files**. **Fix (urgent, before the redesign):** reject any part containing `\`, `:` or NUL. Then resolve the result and require `resolved.is_relative_to(static_root.resolve())`. Better still, serve only from a whitelist built at start-up (walk `static/` once into a dict of `{url_path: (bytes, type)}`). Add tests for `..%5c`, `%2e%2e`, `C:%5c` and `//`.
2. **P1: CSRF: any website the user visits can change their data.** The API accepts `text/plain` bodies (no Content-Type check), and there is no Origin or Host check. A cross-site `fetch(..., {mode:"no-cors", body:'{"habit":"Floss"}'})` checks Habits in and out (verified: a `text/plain` POST with `Origin: http://evil.example` succeeded). Entries can be removed by id, and edits are possible. **Fix:** require `Content-Type: application/json` on writes (which forces a CORS preflight that the server never approves). Also reject writes whose `Origin` (or `Sec-Fetch-Site: cross-site`) doesn't match the `Host`.
3. **P1: DNS rebinding.** The `Host` header isn't checked (`Host: evil.example` → 200). Fix: allow only `localhost`, `127.0.0.1` and the printed LAN IP:port.
4. **P2: Request bodies have no size limit.** `environ["wsgi.input"].read(int(CONTENT_LENGTH))` will try to allocate whatever the client claims. A negative or absent length on some servers can block a thread. Threads are unbounded (`ThreadingMixIn`), so the server is easy to knock over from the LAN. **Fix:** cap at about 16 KB (413 above it) and reject a negative length. Consider a short socket timeout.
5. **P2: No security headers.** Add `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` or CSP `frame-ancestors 'none'` (against clickjacking the Delete flow), and a strict CSP (`default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'`). The page has no inline scripts, so this is easy. Note: `el()` sets inline `style` via CSSOM, which CSP allows.
6. **P3: XSS through Habit names: not exploitable today (good).** `ui.el` builds DOM with `textContent` and `setAttribute`. The name `<img src=x onerror=alert(1)>` rendered as text on every screen, in aria-labels and in dataset. Colours are validated against `^#[0-9A-F]{6}$` before reaching `--c`. **Keep it this way in the redesign:** no `innerHTML` or template-string HTML. Icons come from a static sprite via `<use>`. If you add `innerHTML` for SVG, never interpolate data into it.
7. **P3: No login while listening on all interfaces is by design** (spec, with a printed warning). Combined with §5.1–5.3 it becomes serious. Consider making `--local` the default, with `--lan` opting in, or a one-time pairing token shown in the terminal or as a QR code.

---

## Recommended information architecture for the Dark luxe redesign

**Navigation:** a 3-item bottom bar (glass, Lucide icons with labels): **Today · Habits · Insights** (History becomes Insights). A floating **+** (gem gradient, 56px) sits above the bar on Today and Habits to add a Habit.

**Screens**

1. **Today**
   - Hero: serif date and a large animated multi-ring with "4 of 7".
   - Due cards (glass, gem glow when done), then a collapsible "Not due today" section.
   - Card gestures:
     - Tap the round control: check in or out. On a measured card it opens the number pad.
     - Tap the card body: opens **Habit detail**.
     - Long-press or the visible `⋯`: action menu (Log entry · View entries · Edit · Archive · Delete).
     - Swipe right: quick complete (optional, with a button alternative).
   - The first visit shows a one-time hint.
2. **Habit detail** (pushed screen with a back arrow, URL `#/habit/<id>`)
   - Header: icon, name, gem, schedule line, and a `⋯` menu (Edit · Archive · Delete).
   - Stats: current and best streak, 30-day completion %, and a heatmap of the last 12 weeks.
   - Today's progress ring plus the "Log" and "Check in" buttons.
   - The **Entries** list for the selected Day, with swipe-to-delete and Undo.
   - At the bottom, a **"Manage"** section with **Edit**, **Archive / Restore** and a red **Delete…** (typed-name confirmation on a full-screen sheet with the keyboard-safe footer).
3. **Habits** (manage)
   - Search or filter, then grouped lists: Active / Archived.
   - Row: icon, name, schedule, chevron, `⋯`. Archived rows show an inline **Restore**.
   - Tap opens Habit detail. The `⋯` menu holds Edit · Archive/Restore · Delete. Swipe left reveals Archive and Delete.
4. **Add / Edit Habit** (full-height `<dialog>` with a sticky Save footer)
   - Step 1: Name, then Schedule (segmented: Every day / Weekdays / N per week), then "Measure it?" toggle (Unit and Daily goal).
   - Step 2 is a compact "Look" row that opens the icon and gem picker sheet.
   - Inline errors under each field. No Archive or Delete in this form.
5. **Insights** (was History)
   - A month calendar heatmap (gem-tinted by % done) with a sticky week strip.
   - Selecting a past Day opens **Day view** with an amber "Editing Wed 2 Dec · Back to today" banner. The same cards backfill Check-ins and Entries.
6. **Global**
   - One toast slot (Undo 8–10s, pausable).
   - Every sheet is a `<dialog>` with focus trap and restore, and only the top one closes on Escape.
   - Skeletons on first load. In-place updates afterwards, with no replayed entrance animations.

**Where each action lives**

| Action | Primary | Secondary |
|---|---|---|
| Check in / out | Today card control | Habit detail button; Day view (backfill) |
| Log entry | Card + / number pad | Detail "Log"; long-press menu |
| View / remove entries | Habit detail Entries list | Long-press "View entries" |
| Undo entry | Toast Undo | Detail list swipe-delete |
| Add Habit | Floating + (Today, Habits) | Empty state CTA |
| Edit / rename | Detail `⋯` → Edit | Card long-press; Habits row `⋯` |
| Archive / Restore | Detail `⋯` and Manage section | Card long-press; Habits row `⋯` / inline Restore; swipe |
| Delete | Detail Manage section (typed confirm) | Card long-press; Habits row `⋯`; swipe |
| Backfill a Day | Insights calendar → Day view | Habit detail heatmap → tap a day |

**Suggested order:** first fix security §5.1–5.4 and bug §4.1–4.3 as their own small, test-first tickets (they are independent of the visual work). Then build the token system, fonts and icons, then the IA changes (detail screen, overflow menus), then motion and polish.
