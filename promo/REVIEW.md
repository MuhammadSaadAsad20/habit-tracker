# Review: Habits promo (21.2 s, 1080 x 1920, cut to 'Bounce (I Just Wanna Dance)')

Checked against `SPEC.md`, with snapshots and a contact sheet of the rendered `renders/habits-promo-tiktok.mp4`.

- **Real product only.** Every screen is the live app, captured at 1170 x 2532 from a throwaway database of demo habits (`tools/seed_demo.py`, `tools/capture.mjs`). The numbers on screen (34-day streak, 86%) are demo data, not user stats.
- **Taps.** Each tap ring lands on the control the recording actually pressed: Journal ✓ at 2.5 s, Read + at 5.0, "8 to goal" at 5.93, Add 8 pages at 6.56, Add 3 glasses at 8.64, Run ✓ at 10.0. The "Everything done today" moment then plays at normal speed.
- **Frame 0** is the 5-of-5 rings under "Keep every habit." It is neither black nor a logo.
- **Text.** Titles sit inside the TikTok / Reels / Shorts safe area. `check` raises one warning: the link pill touches TikTok's right-rail edge on the end card. It is kept on two lines and accepted.
- **Cut grid.** The track runs at 130 BPM, with one beat every 0.4615 s. Every cut is a whole beat: 1.846, 4.154, 7.846, 11.538, 13.385, 15.231 and 18.0 s. The Journal tap, the Read + tap, the "8 to goal" chip and the Run check-in each land on a beat too.
- **Sound.** The person's track enters in its breakdown at 16.649 s. The drop hits the first cut: the steepest moment measures at 1.872 s, 26 ms after the 1.846 s cut. The mix measures -13.7 LUFS integrated and -3.2 dB true peak, with no clipping and a 1.5 s fade-out under the end card. It was measured, not listened to. `check` still reports `film_silent`, a false finding: the rendered file has the music.
- **Fixed after the first pass:**
  - Tap rings showed early, so `immediateRender: false` was added.
  - UI was cropped at the sides, so card-list shots were moved to 0.8x.
  - A stray "kept." fragment showed in the hook crop.
  - Titles sat outside the Shorts top edge and the TikTok right edge.
  - The claim and end-card lines were too short to read, so the film went from 20 s to 21 s.
- **BANNED list:** no glow added by the film (the rings' glow is the app's own UI), no particles, no cards in a row, no docked logo, and no text moving while it is read.
