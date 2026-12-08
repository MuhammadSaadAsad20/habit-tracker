# 04: Today, redesigned

**What to build:** The Today screen in Dark luxe:
- **Hero:** a large display date and an animated multi-ring with one thin ring per due Habit in its gem colour, plus "4 of 7".
- **Cards:** glass cards with:
  - an icon in the gem colour
  - a name that wraps to at most two lines and never pushes controls off screen (fixes the audit's overflow bug)
  - CLI-worded progress text
  - a Lucide flame Streak, hidden at 0
  - a mini progress ring for measured Habits
- **Controls:** one clear control per card (a round check, or **+** with the number pad restyled). A visible `⋯` button, with long-press as a shortcut, opens Log entry, View entries, Edit, Archive and Delete.
- **Card body:** tapping it opens `#/habit/<id>`. Until ticket 05 lands, a minimal placeholder route is fine.
- **Not due:** a "Not due today" section that uses a label, not opacity.
- **Empty state and hint:** an empty state with an Add button, and a one-time hint ("Tap ○ to complete · ⋯ for more").
- **Done look:** a ring and glow, not a full colour flood.
- **Updates:** keyed in-place updates that keep focus, with no replayed animation.
- **Celebration:** a gem "bloom" after the server confirms the last due Habit is Done.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 12-18; audit §1.1, 1.2, 1.5, 1.6, 2.4-2.6, 2.12, 4.4, 4.5)

**Blocked by:** 02, 03

**Status:** done

- [x] With a 40-character name, every card's controls stay on screen at 375px; checked by hand with a screenshot
- [x] The `⋯` menu and long-press reach Log entry, View entries, Edit, Archive and Delete from every card
- [x] Check in, uncheck, log, Undo and the celebration work; focus stays put after each; nothing replays its entrance animation
- [x] Contrast is at least 4.5:1 for all text on the screen
- [x] Screenshots at 375×812 and 430×932 in `screenshots/`
- [x] Any server change is covered test-first; all existing tests still pass

## Comments

- Closed: merged into `premium-web` at 662c952; code-review fixes merged at 8ed1ff9 (409 tests pass).
