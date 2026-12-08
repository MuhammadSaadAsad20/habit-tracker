# Review: Habits promo v2 (30.5 s, 1080 x 1920, cut to 'Bounce (I Just Wanna Dance)')

Checked against `SPEC.md` with snapshots across every scene and a frame sheet of `renders/habits-promo-tiktok.mp4`.

- **Changes from v1, as asked.** The video went from 21 s to 30.5 s. The phone is now shown whole, not cropped. Motion graphics were added: rings, a 3D carousel, the streak grid, the 86% ring, colour floods and an iris. The end card is centred and has no link, no "Free, in your browser" and no "Link in bio".
- **Check.** No errors. All text is inside the TikTok / Reels / Shorts safe area. The remaining notices are expected:
  - Sub-composition media timing is local.
  - One contrast notice is on text mid-blur.
- **Fixed during review:**
  - The carousel rendered flat because a blur on its ring flattened the 3D. The blur now sits on each phone.
  - The rings' "of 5 done" label collided with the inner ring.
  - The claim and the end card's tagline were outside the safe area.
- **Sound.** -14.0 LUFS integrated and a -3.1 dBFS peak, with a 2.25 s fade under the end card. It was measured, not listened to.
- **Real product only.** Every screen is the live app with demo data (34-day streak, 86%). The streak grid redraws that habit's own 12 weeks.
