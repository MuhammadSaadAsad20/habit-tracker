# SPEC: Habits promo, 20 s vertical

GOAL:    a viewer scrolling TikTok sees a gorgeous habit app finish a real day in four taps, remembers "free, private, no sign-up", and opens the link.
OUTPUT:  HyperFrames, 1080 x 1920, 30 fps
TIME:    21.23 s x 30 = 637 frames = 46 beats of the person's track, 'Bounce (I Just Wanna Dance)' (frozy, joyful), 130 BPM = 0.4615 s a beat.
         The track enters at 16.649 s, in its breakdown; its drop (18.495 s in the track) lands on the first cut at 1.846 s. Every cut is a whole beat:
         4 | 5 | 8 | 8 | 4 | 4 | 6 | 7 beats. Mix: -13.6 LUFS integrated, -3.1 dB peak, 1.5 s fade-out under the end card.
LOOK:    the app's own Dark luxe: ground #0B0B10 flat (the brand's ground, not a void: the product fills 50% of the frame),
         ink #F4F2FA, one gem accent per shot on one word (Amethyst #A78BFA, Sapphire #60A5FA, Emerald #34D399, Amber #FFB547);
         display Plus Jakarta Sans 800, 104 px, tracking -3%, line-height 1.0, max 6 words; body 40 px 600.
         The medium is the real product UI, captured at 1170 x 2532 from the live app with demo data, inside one screen window:
         x 90-990, y 540-1500, radius 56 px, 2 px border rgba(255,255,255,0.10), shadow 0 40 px 90 px rgba(0,0,0,0.55).
OBJECTS: the app's Today screen, number pad, Habit detail, Insights calendar, the app icon (assets/icon.svg). Nothing drawn that the app doesn't have.
MOTION:  camera on the inner wrapper only: power3.inOut, 0.40-0.50 s, arrives before the tap and holds while the UI acts.
         titles: a hard cut-in on the beat (scale 1.06 -> 1, 0.18 s, power4.out), never drifting after they land; each scene enters differently
         (static, word-by-word on half beats, left-to-right wipe, count-up, stacked lines).
         tap marker: 110 px white ring, scale 0.5 -> 1.25, opacity 0.85 -> 0, 0.45 s, on the frame of the real tap.
SHOTS:
  0.0-2.0   hook      all-done rings (5 of 5) at 1.4x, slow push to 1.5x; "Keep every habit." on screen at frame 0.
  2.0-4.5   tap       Journal check-in, tap on 2.5; "One tap. Done." word by word.
  4.5-8.0   log       Read: + on 5.0, number pad, "8 to goal" chip 5.93, Add 6.56; camera follows the finger; "Log what counts." wipes in.
  8.0-11.5  finish    water to goal, Run check-in on 10.0, "Everything done today" plays at normal speed, pull back to 0.6x. "Close the day."
  11.5-13.5 streak    Meditate detail, push into the 34-day streak; "34 days. Still going." with 34 counting up.
  13.5-15.5 month     Insights calendar, pan to the month summary; "Your month, at a glance."
  15.5-17.5 claim     Amethyst field, ink type: "Free." "Private." "No sign-up." one a beat; "Your habits stay on your phone."
  17.5-20.0 end card  icon carried in, "Habits" wipes in, the link and "Link in bio" land and hold 1.5 s.
BANNED:  glow, particles, mesh gradients, glass cards, three cards in a row, docked logo, everything fading and sliding up,
         text moving while read, invented UI, any claim the README doesn't make.
QA:      frames 0, 2.5, 5.0, 6.6, 10.2, 11.0, 12.8, 15.0, 16.8, 19.5: legible titles inside the safe zone, the tapped control under the marker.
