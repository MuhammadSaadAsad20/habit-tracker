# SPEC: Habits promo, 30 s vertical (v2)

GOAL:    a viewer scrolling TikTok sees a premium habit app finish a real day, then its streaks, goals and month,
         and remembers "free, private, no sign-up".
OUTPUT:  HyperFrames, 1080 x 1920, 30 fps, 30.46 s = 66 beats of 'Bounce (I Just Wanna Dance)' at 130 BPM (0.4615 s a beat).
         The track enters at 16.649 s; its drop lands on beat 4, the first cut. Mix -14 LUFS, 2.25 s fade-out.
LOOK:    the app's Dark luxe: ground #0B0B10, ink #F4F2FA, gem accents (Amethyst #A78BFA, Sapphire #60A5FA,
         Emerald #34D399, Amber #FFB547), Plus Jakarta Sans 800. A soft radial light in each scene's accent behind the subject.
         The real app, whole, inside a drawn phone (465 x 969, screen at 0.37x), turned in 3D (perspective 2400 px).
SCENES (beats):
  0-4    intro     five rings in the app's colours close one by one under "Keep every habit."; zoom through them on the drop.
  4-28   demo      one phone, three segments joined by turntable flips:
                   Journal check-in ("One tap. Done."), Read on the number pad ("Log what counts."),
                   Run, then "Everything done today" ("Close the day."). Each key moment lifts out of the screen as a larger card.
                   The phone whips off left.
  28-36  carousel  five screens on a 3D ring; it turns on beats 2.6 and 4.6: "Streaks." "Goals." "Insights." roll like a slot.
  36-44  streak    34 counts up in amber; the Meditate habit's 12-week grid fills in a wave; "Still going."
  44-50  month     Insights screen on the phone, an 86% ring card draws beside it, then an iris from the ring floods amethyst.
  50-58  claim     "Free." "Private." "No sign-up." one each half-beat-and-a-half, the ground flooding amethyst, sapphire, emerald;
                   "Your habits stay on your phone."
  58-66  end card  the icon's ring draws and its gem drops in, "Habits" letter by letter, "Keep every habit." Centred, no link.
MOTION:  arrivals expo.out with blur 10-18 px to 0; exits power3.in; titles land and hold still.
SOURCE:  tools/build_scenes.py writes every scene; root index.html mounts them and the music.
