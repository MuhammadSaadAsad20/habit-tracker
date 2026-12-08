"""Write the six product scenes of the promo from one description each (SPEC.md)."""

import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1])

# Screen window inside the 1080x1920 frame, and the point the camera centres its focus on.
WIN_X, WIN_Y, WIN_W, WIN_H = 90, 620, 900, 880
SRC_W, SRC_H = 1170, 2532

# Cut on the song's beat: 130 BPM, one beat = P seconds. Scene lengths are whole beats.
P = 0.46154

SCENES = [
    dict(id="hook", dur=1.846, accent="#34D399", media=("img", "07-all-done.png"),
         title=["Keep", "every", "habit."], hot=2, entrance="static",
         cam=[(0, 0, 1.55, 940, 420), (0.0, 1.846, 1.62, 940, 420)], taps=[]),
    dict(id="tap", dur=2.308, accent="#A78BFA", media=("video", "02-checkin-journal.mp4", 0.07),
         title=["One", "tap.", "Done."], hot=2, entrance="words",
         cam=[(0, 0, 0.8, 585, 1560), (0.0, 2.308, 0.86, 585, 1600)], taps=[(0.462, 1031, 1748)]),
    dict(id="log", dur=3.692, accent="#60A5FA", media=("video", "04-read-entry.mp4", 0.11),
         title=["Log", "what", "counts."], hot=2, entrance="wipe",
         cam=[(0, 0, 0.8, 585, 1100), (0.75, 0.45, 0.85, 585, 1600), (1.5, 0.45, 0.85, 585, 2395),
              (2.3, 0.5, 0.8, 585, 1100)],
         taps=[(0.462, 1031, 993), (1.39, 585, 1362), (2.02, 585, 2395)]),
    dict(id="finish", dur=3.692, accent="#34D399", media=("video", "06-finish-day.mp4", 1.388),
         title=["Close", "the", "day."], hot=2, entrance="words",
         cam=[(0, 0, 0.85, 585, 1600), (0.05, 0.35, 0.85, 585, 2395), (1.0, 0.45, 0.8, 585, 1250),
              (2.15, 0.55, 0.6, 585, 820)],
         taps=[(0.02, 585, 1362), (0.48, 585, 2395), (1.846, 1031, 1245)]),
    dict(id="streak", dur=1.846, accent="#FFB547", media=("img", "08-detail-meditate.png"),
         title=["34", "days.", "Still", "going."], hot=0, entrance="count",
         cam=[(0, 0, 0.8, 585, 1000), (0.0, 1.846, 0.9, 585, 1000)], taps=[]),
    dict(id="month", dur=1.846, accent="#A78BFA", media=("img", "09-insights.png"),
         title=["Your", "month,", "at", "a", "glance."], hot=1, entrance="wipe",
         cam=[(0, 0, 0.78, 585, 1150), (0.6, 0.45, 0.78, 585, 1540)], taps=[]),
]


def camera(s, fx, fy):
    """The inner wrapper's x, y and scale that put source point (fx, fy) at the window's focus,
    never showing past the screen's edges."""
    x = WIN_W / 2 - fx * s
    y = WIN_H / 2 - fy * s
    x = min(0, max(WIN_W - SRC_W * s, x))
    y = min(0, max(WIN_H - SRC_H * s, y))
    return round(x, 1), round(y, 1), s


def camera_at(cam, t):
    """The camera's settled state at local time t (taps happen once it has arrived)."""
    state = cam[0]
    for key in cam:
        if key[0] + key[1] <= t + 1e-6:
            state = key
    return camera(*state[2:])


def scene(d):
    sid, dur = d["id"], d["dur"]
    kind = d["media"][0]
    src = f"assets/screens/{d['media'][1]}"
    if kind == "video":
        media = (f'<video id="{sid}-vid" class="clip" data-start="0" data-duration="{dur}" '
                 f'data-media-start="{d["media"][2]}" data-track-index="1" muted playsinline src="{src}"></video>')
    else:
        media = f'<img id="{sid}-img" src="{src}" alt="">'
    words = []
    for i, w in enumerate(d["title"]):
        cls = "w hot" if i == d["hot"] else "w"
        text = '<span id="%s-count">0</span>' % sid if d["entrance"] == "count" and i == 0 else w
        words.append(f'<span class="{cls}">{text}</span>')
    taps = "".join(f'<div class="tap" id="{sid}-tap{i}"></div>' for i in range(len(d["taps"])))

    js = []
    x, y, s = camera(*d["cam"][0][2:])
    js.append(f'tl.set("#{sid}-cam", {{x: {x}, y: {y}, scale: {s}}}, 0);')
    for t, length, s2, fx, fy in d["cam"][1:]:
        x, y, s = camera(s2, fx, fy)
        ease = "none" if length >= 1.5 else "power3.inOut"
        js.append(f'tl.to("#{sid}-cam", {{x: {x}, y: {y}, scale: {s}, duration: {length}, ease: "{ease}"}}, {t});')
    for i, (t, fx, fy) in enumerate(d["taps"]):
        cx, cy, cs = camera_at(d["cam"], t)
        px, py = round(cx + fx * cs - 55, 1), round(cy + fy * cs - 55, 1)
        js.append(f'tl.set("#{sid}-tap{i}", {{x: {px}, y: {py}}}, 0);')
        js.append(f'tl.fromTo("#{sid}-tap{i}", {{scale: 0.5, opacity: 0.9}}, '
                  f'{{scale: 1.25, opacity: 0, duration: 0.45, ease: "power2.out", immediateRender: false}}, {round(max(0, t - 0.03), 2)});')
    e = d["entrance"]
    if e == "static":
        js.append(f'tl.set("#{sid}-title .w", {{opacity: 1}}, 0);')
    elif e == "words":
        js.append(f'tl.fromTo("#{sid}-title .w", {{opacity: 0, scale: 1.12}}, '
                  f'{{opacity: 1, scale: 1, duration: 0.16, ease: "power4.out", stagger: {round(P / 2, 3)}}}, 0);')
    elif e == "wipe":
        js.append(f'tl.fromTo("#{sid}-title", {{clipPath: "inset(0 100% 0 0)"}}, '
                  f'{{clipPath: "inset(0 0% 0 0)", duration: 0.35, ease: "power3.out"}}, 0);')
    elif e == "count":
        js.append(f'const n = {{v: 0}};')
        js.append(f'tl.fromTo(n, {{v: 0}}, {{v: 34, duration: 0.6, ease: "power2.out", '
                  f'onUpdate: () => {{ document.querySelector("#{sid}-count").textContent = Math.round(n.v); }}}}, 0);')
        js.append(f'tl.fromTo("#{sid}-title .w:not(:first-child)", {{opacity: 0}}, '
                  f'{{opacity: 1, duration: 0.12, stagger: {round(P / 2, 3)}}}, {round(P, 3)});')

    return f"""<template>
  <style>
    @font-face {{ font-family: "Plus Jakarta Sans"; src: url("assets/fonts/PlusJakartaSans-latin.woff2") format("woff2"); font-weight: 200 800; }}
    #root {{ position: absolute; inset: 0; background: #0B0B10; overflow: hidden; }}
    #{sid}-title {{ position: absolute; left: 130px; top: 340px; width: 740px; margin: 0;
      font: 800 88px/1.02 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.03em; color: #F4F2FA; }}
    #{sid}-title .w {{ display: inline-block; transform-origin: 0 80%; }}
    #{sid}-title .hot {{ color: {d['accent']}; }}
    #{sid}-win {{ position: absolute; left: {WIN_X}px; top: {WIN_Y}px; width: {WIN_W}px; height: {WIN_H}px;
      border-radius: 56px; overflow: hidden; background: #0B0B10;
      border: 2px solid rgba(255, 255, 255, 0.10); box-shadow: 0 40px 90px rgba(0, 0, 0, 0.55); }}
    #{sid}-cam {{ position: absolute; left: 0; top: 0; width: {SRC_W}px; height: {SRC_H}px; transform-origin: 0 0; }}
    #{sid}-cam video, #{sid}-cam img {{ position: absolute; left: 0; top: 0; width: {SRC_W}px; height: {SRC_H}px; display: block; }}
    #{sid}-win .tap {{ position: absolute; left: 0; top: 0; width: 110px; height: 110px; border-radius: 50%;
      border: 6px solid rgba(255, 255, 255, 0.95); background: rgba(255, 255, 255, 0.18); opacity: 0; }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <h1 id="{sid}-title" data-layout-allow-overflow>{" ".join(words)}</h1>
    <div id="{sid}-win" data-layout-allow-overflow>
      <div id="{sid}-cam">{media}</div>
      {taps}
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join('    ' + line for line in js).strip()}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


for d in SCENES:
    (OUT / f"{d['id']}.html").write_text(scene(d), encoding="utf-8")
    print("wrote", d["id"])
print(json.dumps([(d["id"], d["dur"]) for d in SCENES]))
