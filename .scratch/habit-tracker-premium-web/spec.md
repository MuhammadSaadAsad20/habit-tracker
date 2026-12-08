# Spec: habit-tracker web app v2, "Dark luxe"

Status: ready-for-agent

## Problem Statement

The web app works, but on my phone it looks basic: a pastel "kids' app" palette, emoji everywhere instead of icons, the system font, flat cards. It isn't user friendly: I couldn't find buttons such as Delete. One long **Habit** name pushes every card's buttons off the screen. Edit, **Archive** and Delete are buried under the Save button of a long form, and nothing on the Today screen leads to them. An audit also found real problems:
- Anyone on my Wi-Fi can read any file on my PC through the static file server.
- Other websites can change my data.
- A **Habit** with "/" in its name can't be managed.
- Sheets aren't real dialogs: focus gets lost, and Escape closes everything.

I want a premium, shippable app.

Audit with screenshots: `C:\Users\saada\AppData\Local\Temp\claude\s\141932448146\scratchpad\premium\audit.md` (copied into this folder as `audit.md`).

## Solution

A redesign in a **Dark luxe** style, on the same stdlib server and the same database:
- **Base:** a deep near-black background, glass cards, and one gem-tone accent per **Habit** with a soft glow.
- **Motion:** animated progress rings.
- **Assets:** the Plus Jakarta Sans font and Lucide line icons, both self-hosted.

Navigation is rebuilt so every action is easy to find:
- **Today:**
  - a hero with an animated multi-ring
  - glass cards, each with a clear complete control and a visible `⋯` menu (Log entry, View entries, Edit, **Archive**, Delete)
  - tapping a card opens a new **Habit detail** screen with stats, **Entries** and a Manage section
- **Habits:** a manage list with chevrons, `⋯` menus and inline Restore.
- **Add / Edit:** a dialog with a sticky Save footer and errors shown under each field.
- **Insights:** replaces History, with a month heatmap and a Day view for backfilling.

The server is hardened first. The CLI and the desktop window don't change.

## User Stories

### Safe to run on my Wi-Fi

1. As a user, I want the server to serve only the app's own files, so that nobody on my Wi-Fi can read other files on my PC.
2. As a user, I want other websites I visit to be unable to change my **Habits**, so that my data is safe while the server runs.
3. As a user, I want bad or oversized requests refused cleanly (400/413) rather than crashing or hanging the server, so that it stays up.
4. As a user, I want the server to answer only when it's addressed by its own name (`localhost`, `127.0.0.1`, or the PC's Wi-Fi address it prints), so that DNS-rebinding tricks fail.
5. As a user, I want sensible security headers (no sniffing, no framing, a strict content security policy), so that the Delete flow can't be clickjacked.

### Premium look

6. As a user, I want a dark, premium look: a deep background, glass cards with a hairline border and an inner highlight, refined type in Plus Jakarta Sans, Lucide line icons everywhere (no emoji in the interface itself), a 4-point spacing scale, and three font weights, so that it feels like a high-end app.
7. As a user, I want each **Habit** to have a gem colour (Ruby, Amber, Emerald, Sapphire, Amethyst, Topaz, Aquamarine, Rose quartz) and an icon, so that I can tell them apart at a glance.
8. As a user, I want text to be readable: at least 4.5:1 contrast everywhere, with gem colours used for rings, icons and glows rather than behind text, so that nothing is hard to read.
9. As a user, I want smooth, calm motion: rings that sweep, a soft glow when a card is **Done**, and one tasteful celebration when the day is complete, all respecting reduced-motion settings, so that it feels polished, not toy-like.
10. As a user, I want skeleton placeholders on first load and updates in place after that, with no replayed entrance animations, so that the app feels fast.
11. As a phone user, I want a dark home-screen icon, a dark status bar and a full-screen launch, so that it feels like an installed app.

### Today

12. As a user, I want a hero with today's date in a large display style and a multi-ring (one thin ring per due **Habit** in its gem colour) with "4 of 7", so that I see my day at a glance.
13. As a user, I want each due **Habit** as a glass card showing:
    - its icon in its gem colour
    - its name, which wraps to at most two lines and never pushes controls off screen
    - its progress text exactly as the CLI words it
    - a 🔥-style **Streak** (Lucide flame), hidden when it is 0
    - a mini progress ring for measured **Habits**

    So that cards are clear and nothing is cut off.
14. As a user, I want one obvious control on each card: a round check button for unmeasured **Habits**, and a **+** for measured ones that opens a number pad, so that completing is one tap.
15. As a user, I want a visible `⋯` button on every card (and long-press as a shortcut) opening a menu: Log entry (measured), View entries (measured), Edit, **Archive**, Delete, so that I can always find every action.
16. As a user, I want tapping a card's body to open its **Habit detail**, so that I can see more.
17. As a user, I want a calm "Not due today" section, with "not due" shown by a label rather than by fading, so that it stays readable.
18. As a new user, I want a beautiful empty state with an Add button and a one-time hint ("Tap ○ to complete · ⋯ for more"), so that I learn the app in seconds.
19. As a user, I want a floating gem **+** button on Today and Habits to add a **Habit**, so that adding is always one tap away.

### Habit detail

20. As a user, I want a **Habit detail** screen (with a back arrow, and an address like `#/habit/<id>` so the back button works) showing:
    - a header with icon, name, gem and **Schedule** line
    - current and best **Streak**
    - a done rate over the last 30 due **Days**; for a **Weekly target**, **Weeks** met out of the last 4 instead (decided in review: a **Weekly target** isn't due on particular **Days**, so a per-**Day** rate would read low by design and mean nothing)
    - a 12-week heatmap
    - today's progress, with Check in / Add entry buttons

    So that I can see how a **Habit** is going.
21. As a user, I want the detail screen to list the selected **Day**'s **Entries** with remove buttons and Undo, so that fixing mistakes is easy.
22. As a user, I want a Manage section at the bottom of the detail screen (Edit, **Archive** or Restore, and a red Delete), plus the same actions in a `⋯` menu in its header, so that management is always reachable.
23. As a user, I want Delete to open one full-screen confirmation that warns history goes for good, asks me to type the name, keeps its buttons above the phone keyboard, and offers "**Archive** instead" as the safer main button, so that I can't delete by accident.

### Habits (manage)

24. As a user, I want the Habits tab to list Active and **Archived** **Habits**. Each row shows its icon, name, **Schedule** description (worded as `habit list` words it), a chevron and a `⋯` menu. **Archived** rows have an inline Restore button. So that everything is manageable from one list.
25. As a user, I want tapping a row to open its **Habit detail**, so that the list and Today behave the same.

### Add / Edit

26. As a user, I want Add and Edit as a full-height dialog with a sticky Save/Cancel footer. It holds:
    - name
    - **Schedule** as a segmented control (*Every day* / *On these weekdays* with seven day chips / *N days a week* with a stepper)
    - a "Measure it?" toggle revealing **Unit** and **Daily goal**
    - a compact "Look" row that opens a separate icon and gem picker

    So that the form is short and Save is always visible.
27. As a user, I want errors shown under the field they belong to, worded as the domain words them, with focus moved to the first invalid field, so that I can fix them quickly.
28. As a user, I want the live **Schedule** preview to stay quiet while I'm still typing (no errors on every keystroke), so that the form doesn't nag.
29. As a user, I want "automatic" looks to pick a sensible icon and gem from the **Habit**'s name for every **Habit**, including those made in the CLI, so that Read gets a book and Run a footprint, not a random symbol.

### Insights (was History)

30. As a user, I want an Insights tab with a month calendar heatmap. Each **Day** is tinted by how much was **Done**, and status is also shown by shape (full, partial, none, nothing due), not only by colour. So that I can spot gaps.
31. As a user, I want tapping a past **Day** to open a Day view with an amber "Editing Wed 2 Dec · Back to today" banner and the same cards as Today. There I can backfill **Check-ins** and **Entries** with the CLI's rules. So that backfilling is clearly a mode.

### Messages and access

32. As a user, I want one toast at a time (the newest replaces the last), Undo available for about 10 seconds, the timer paused while I touch or focus the toast, and app wording with friendly dates. For example: "Removed 15 pages", "Gym done · today" and "Updated Stretch". No database ids or ISO dates. So that messages are clear.
33. As a keyboard or screen-reader user, I want:
    - every sheet to be a real modal dialog (focus trapped, focus returned on close, and only the top one closed by Escape)
    - visible focus rings
    - 44×44 tap targets, except the 12-week heatmap's **Day** cells (about 29px: a dense grid that still meets WCAG 2.2 AA's 24px minimum, decided in review)
    - icon buttons with proper names
    - focus kept on redraws

    So that the app is accessible.

## Implementation Decisions

- **Same stack.** Python stdlib server (`wsgiref`), vanilla HTML/CSS/JS, no build step, no npm. The page uses no `innerHTML` with data: DOM is built with `textContent`/`setAttribute` as today.
- **Assets** (approved by the user, already downloaded and checked): `C:\Users\saada\AppData\Local\Temp\claude\s\141932448146\scratchpad\premium\assets\` (README.md lists sources and licences).
  - **Font:** commit Plus Jakarta Sans variable woff2 (Latin, upright and italic) with `OFL.txt` under `static/fonts/`. Inter isn't needed.
  - **Icons:** build one `static/icons/sprite.svg` of `<symbol>`s from the Lucide SVGs, using a small stdlib script in `tools/` committed alongside. Commit the sprite and Lucide's `LICENSE`. Use the icons via `<svg><use href="/icons/sprite.svg#name">`.
- **Packaging:** use `static/**/*` package-data globs and add `.woff2` (`font/woff2`) and `.svg` content types. A test checks that every file the page references is package data and is served with the right type.
- **Static serving is a whitelist.** At start-up, walk `static/` into a map from URL path to (file path, content type). Serve only exact hits; everything else is 404. `HEAD` is treated as `GET` without a body.
- **Writes require `Content-Type: application/json`, and the `Host` must be allowed.**
  - Writes must also have a same-origin `Origin` (or no `Origin` and no cross-site `Sec-Fetch-Site`).
  - The allowed hosts are `localhost`, `127.0.0.1`, `[::1]` and the printed LAN IP, at the server's port.
  - Bodies are capped at 16 KB (413 above that). A bad `Content-Length` gives 400.
  - Bodies are parsed only for API writes, inside the error handling.
- **Security headers on every response:**
  - `X-Content-Type-Options: nosniff`
  - `Referrer-Policy: no-referrer`
  - `Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'`
- **LAN stays the default** (the user uses it from their phone), still with the printed warning; `--local` binds 127.0.0.1.
- **Habits are addressed by id** in API URLs (`/api/habits/<id>`, and so on). The report, list and detail payloads carry `id`, and check-ins, **Entries** and the error toast's Restore send it (`habit_id`). Name-based paths go away.
- **Detail stats are a new API** (`GET /api/habits/<id>/stats`): current **Streak**, best **Streak**, the done rate over the last 30 due **Days** (**Weeks** met out of the last 4 for a **Weekly target**), and a 12-week per-**Day** status grid. They are computed from the domain's existing rules (**Done**, due, **Archived**), so they agree with the report.
- **Insights** uses a month endpoint (per-**Day** done/due counts for a month) that extends or replaces `GET /api/week`.
- **Looks:**
  - A **Habit**'s look becomes a gem colour plus an icon name from the bundled Lucide set. Add an `icon` column to `habit_looks` (with a migration if it's missing); existing emoji looks still display.
  - An automatic look picks an icon and gem from keywords in the name, falling back to id. The same function serves add, edit and CLI-made **Habits**.
  - The gem palette is a fixed list of 8 named colours stored as hex.
- **App wording lives in the API** (`web/wording.py`):
  - Messages use friendly dates ("today", "yesterday", "Wed 2 Dec") and amounts.
  - They never include database ids or CLI commands.
  - The **Schedule** preview endpoint answers 200 with `{description, problem}`.
- **Front-end structure:**
  - A design-token stylesheet (colours, gems, spacing, radii, type scale, motion curves).
  - A component layer: glass card, ring, icon button, menu, dialog stack built on native `<dialog>` + `showModal()`, a single toast slot, skeletons.
  - One module per screen, plus a tiny hash router (`#/today`, `#/habits`, `#/habit/<id>`, `#/insights`, `#/day/<date>`).
  - Updates are keyed in-place patches that keep focus.
  - Auto-reload happens only when the **Day** changes or the tab becomes visible again, and never while a request is in flight or focus is inside an input.
- **Celebration:** a gem shimmer or "bloom" when the last due **Habit** becomes **Done**, played after the server confirms. Sound is off.
- **CLI and desktop window unchanged.** Domain rules and glossary unchanged. No ADR needed.

## Testing Decisions

- Server behaviour is built test-first through the WSGI app with a fixed clock and a temporary database, using the existing helper `tests/web_helpers.py`. Each security rule gets tests:
  - **Traversal:** `..%5c`, `%2e%2e`, `C:%5c`, `//`, NUL.
  - **Cross-site writes:** `text/plain` refused, a foreign `Origin` refused, a foreign `Host` refused.
  - **Bad bodies:** an oversized body, a bad `Content-Length`, a JSON body on `GET /`.
  - **Other:** `HEAD /`, and the headers present.
- Ids in URLs, stats, the month endpoint, wording and looks are each covered by API tests. For example:
  - a "/" in a name can be edited and deleted
  - the stats' current **Streak** equals the report's
  - the 30-day rate counts only due **Days**
  - toasts contain no `#` id or ISO date
- JavaScript stays logic-light and isn't unit-tested. Every UI ticket is checked by hand in a browser at 375×812 (and 430×932) against a temporary database seeded with awkward names, including a very long name, one with "/", and `<img src=x onerror=alert(1)>`. Screenshots go to `screenshots/`.
- All existing tests keep passing. A test that pinned old behaviour this spec deliberately changes (name-based URLs, ISO-dated messages, the old History week endpoint) is updated in the same ticket, and the ticket says so.

## Out of Scope

- Logins, accounts, internet hosting, HTTPS, service workers, push reminders.
- A light theme.
- Swipe gestures. Long-press plus the visible `⋯` cover the same actions.
- Changes to the CLI, the desktop window, domain rules or the glossary.

## Further Notes

- Builds on `.scratch/habit-tracker-web-app/` (v1 web app, merged into the `web-app` branch).
- `pip install -e .` puts scripts outside PATH on the author's machine; `python -m habit_tracker.web` is the reliable way to start it.
