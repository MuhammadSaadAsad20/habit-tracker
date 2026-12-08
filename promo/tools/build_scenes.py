"""Write the promo's seven scenes into compositions/ (see SPEC.md).

usage: python tools/build_scenes.py compositions

Everything is timed in beats of the song: 130 BPM, one beat = P seconds.
"""

import sys
from pathlib import Path

OUT = Path(sys.argv[1])
P = 60 / 130


def b(n):
    """Seconds at beat n, rounded for the HTML."""
    return round(n * P, 3)


INK, GROUND, MUTED = "#F4F2FA", "#0B0B10", "#9C97AE"
AMETHYST, SAPPHIRE, EMERALD, AMBER, TEAL = "#A78BFA", "#60A5FA", "#34D399", "#FFB547", "#2DD4BF"

BASE_CSS = """
    @font-face { font-family: "Plus Jakarta Sans"; src: url("assets/fonts/PlusJakartaSans-latin.woff2") format("woff2"); font-weight: 200 800; }
    #root { position: absolute; inset: 0; background: #0B0B10; overflow: hidden; font-family: "Plus Jakarta Sans", sans-serif; }
    .glow { position: absolute; inset: -200px; opacity: 0; }
    .title { position: absolute; left: 120px; width: 840px; margin: 0; text-align: center; color: #F4F2FA;
      font: 800 84px/1.04 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.035em; }
    .title .w { display: inline-block; }
    .phone { position: absolute; width: 465px; height: 969px; border-radius: 74px; padding: 16px;
      background: linear-gradient(150deg, #3A3744 0%, #121117 22%, #0A0A0E 60%, #2A2833 100%);
      box-shadow: 0 70px 140px rgba(0, 0, 0, 0.7), 0 0 0 2px rgba(255, 255, 255, 0.10); }
    .screen { position: relative; width: 433px; height: 937px; border-radius: 58px; overflow: hidden; background: #0B0B10; }
    .src { position: absolute; left: 0; top: 0; width: 1170px; height: 2532px; transform: scale(0.37); transform-origin: 0 0; }
    .src > img, .src > video { position: absolute; left: 0; top: 0; width: 1170px; height: 2532px; display: block; }
    .island { position: absolute; left: 50%; top: 30px; width: 116px; height: 34px; margin-left: -58px; border-radius: 18px; background: #000; z-index: 5; }
    .sheen { position: absolute; inset: 16px; border-radius: 58px; pointer-events: none; z-index: 4;
      background: linear-gradient(120deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 28%); }
    .pop { position: absolute; overflow: hidden; opacity: 0; background: #0B0B10;
      border: 2px solid rgba(255, 255, 255, 0.16); box-shadow: 0 50px 100px rgba(0, 0, 0, 0.75); }
    .pop .lens { position: absolute; left: 0; top: 0; width: 1170px; height: 2532px; transform-origin: 0 0; }
    .pop .lens > video, .pop .lens > img { position: absolute; width: 1170px; height: 2532px; display: block; }
"""


def glow(gid, color, at="50% 55%", size="46%"):
    return (f'<div class="glow" id="{gid}" style="background: radial-gradient(circle at {at}, '
            f'{color}55 0%, {color}00 {size});"></div>')


def words(text, hot=None, color=None):
    out = []
    for i, w in enumerate(text.split()):
        style = f' style="color: {color}"' if i == hot else ""
        out.append(f'<span class="w"{style}>{w}</span>')
    return " ".join(out)


def page(cid, css, body, js):
    return f"""<template>
  <style>{BASE_CSS}{css}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="1080" data-height="1920">
{body}
  </div>
  <script>
    const P = 60 / 130, B = (n) => n * P;
    const tl = gsap.timeline({{ paused: true }});
{js}
    window.__timelines["{cid}"] = tl;
  </script>
</template>
"""


# Blur-in per word: 8 px to 0 and opacity 0 to 1, 0.16 s, a beat-fraction apart.
def title_in(sel, at, gap=0.115):
    return (f'    tl.fromTo("{sel} .w", {{ opacity: 0, filter: "blur(10px)", scale: 1.08 }}, '
            f'{{ opacity: 1, filter: "blur(0px)", scale: 1, duration: 0.18, ease: "power3.out", stagger: {gap} }}, {at});\n')


def title_out(sel, at):
    return (f'    tl.to("{sel} .w", {{ opacity: 0, filter: "blur(10px)", duration: 0.16, ease: "power2.in", stagger: 0.03 }}, {at});\n')


# ---------------------------------------------------------------- 1. intro (beats 0-4)
RINGS = [(300, EMERALD, 0.55), (252, SAPPHIRE, 0.42), (204, TEAL, 0.62), (156, AMBER, 0.35), (108, AMETHYST, 0.5)]


def intro():
    circles = []
    for i, (r, color, p0) in enumerate(RINGS):
        c = 2 * 3.14159265 * r
        circles.append(f'<circle cx="400" cy="400" r="{r}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="34"/>')
        circles.append(f'<circle id="ring{i}" cx="400" cy="400" r="{r}" fill="none" stroke="{color}" stroke-width="34" '
                       f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{c * (1 - p0):.1f}" '
                       f'transform="rotate(-90 400 400)"/>')
    css = """
    #intro-title { top: 300px; }
    #rings { position: absolute; left: 140px; top: 640px; width: 800px; height: 800px; }
    #rings svg { position: absolute; inset: 0; width: 800px; height: 800px; overflow: visible; }
    #count { position: absolute; left: 0; top: 318px; width: 800px; text-align: center; color: #F4F2FA;
      font: 800 132px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.04em; }
    #count small { display: block; margin-top: 6px; font: 600 38px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: 0; color: #9C97AE; }
"""
    body = f"""    {glow("intro-glow", EMERALD, "50% 54%", "42%")}
    <h1 class="title" id="intro-title">{words("Keep every habit.", 2, EMERALD).replace('every</span> ', 'every</span><br>')}</h1>
    <div id="rings">
      <svg viewBox="0 0 800 800">{"".join(circles)}</svg>
      <div id="count"><span id="count-n">2</span><small>of 5</small></div>
    </div>"""
    js = '    tl.set("#intro-glow", { opacity: 0.6 }, 0);\n'
    js += '    const done = { n: 2 };\n'
    for i, (r, color, p0) in enumerate(RINGS):
        end = 0.5 + 0.55 * i
        js += (f'    tl.to("#ring{i}", {{ strokeDashoffset: 0, duration: {end:.2f}, ease: "power2.inOut" }}, 0);\n')
    js += ('    tl.to(done, { n: 5, duration: 2.6 * 0.4615, ease: "none", '
           'onUpdate: () => { document.querySelector("#count-n").textContent = Math.round(done.n); } }, 0.2);\n')
    js += '    tl.to("#intro-glow", { opacity: 1, duration: 0.4, ease: "power2.out" }, B(3));\n'
    # Zoom through the rings on the drop.
    js += title_out("#intro-title", "B(3.1)")
    js += ('    tl.to("#rings", { scale: 5.5, filter: "blur(18px)", opacity: 0, duration: B(1) - 0.02, ease: "power3.in" }, B(3));\n')
    return page("intro", css, body, js)


# ---------------------------------------------------------------- the phone, shared by demo and month
PHONE_LEFT, PHONE_TOP = 307.5, 596
SCREEN_LEFT, SCREEN_TOP, S = PHONE_LEFT + 16, PHONE_TOP + 16, 0.37


def on_screen(sx, sy):
    """Where source pixel (sx, sy) of a capture lands in the frame, phone square to camera."""
    return SCREEN_LEFT + sx * S, SCREEN_TOP + sy * S


def pop(pid, media, region, scale, centre, radius):
    """A card that lifts a region of the screen out of the phone, larger: same media, same clock."""
    x0, y0, w, h = region
    pw, ph = round(w * scale), round(h * scale)
    cx, cy = centre
    lens = f'<div class="lens" style="transform: scale({scale}); left: 0; top: 0;"><div style="position:absolute; left:{-x0}px; top:{-y0}px; width:1170px; height:2532px;">{media}</div></div>'
    return (f'<div class="pop" id="{pid}" style="left: {cx - pw / 2:.1f}px; top: {cy - ph / 2:.1f}px; '
            f'width: {pw}px; height: {ph}px; border-radius: {radius};">{lens}</div>')


def pop_motion(pid, region, scale, centre, t_in, t_out):
    """The card starts the size and place of its region on the phone, then lifts toward the camera."""
    x0, y0, w, h = region
    fx, fy = on_screen(x0 + w / 2, y0 + h / 2)
    cx, cy = centre
    s0 = S / scale
    return (f'    tl.fromTo("#{pid}", {{ opacity: 0, x: {fx - cx:.1f}, y: {fy - cy:.1f}, scale: {s0:.3f} }}, '
            f'{{ opacity: 1, x: 0, y: 0, scale: 1, duration: 0.5, ease: "expo.out" }}, {t_in});\n'
            f'    tl.to("#{pid}", {{ opacity: 0, x: {fx - cx:.1f}, y: {fy - cy:.1f}, scale: {s0:.3f}, duration: 0.26, ease: "power3.in" }}, {t_out});\n')


def phone(pid, inner):
    return (f'<div class="phone" id="{pid}" style="left: {PHONE_LEFT}px; top: {PHONE_TOP}px;">'
            f'<div class="screen"><div class="src">{inner}</div></div><div class="island"></div><div class="sheen"></div></div>')


# ---------------------------------------------------------------- 2. demo (beats 4-28, 24 beats)
def demo():
    # Segment A, beats 0-8: Journal check-in. The tap is 0.532 s into the recording; it lands on beat 2.
    va_start = round(b(2) - 0.532, 3)
    # Segment B, beats 8-16: Read on the number pad. The + is 0.572 s in; it lands on beat 9.
    vb_start = round(b(7.75), 3)
    vb_media = round(0.572 - (b(9) - vb_start), 3)
    # Segment C, beats 16-24: water already at goal, Run checked on beat 18, then "Everything done today".
    vc_start = round(b(15.75), 3)
    vc_media = round(3.234 - (b(18) - vc_start), 3)
    end = b(24)

    def vid(vid_id, src, start, dur, media):
        return (f'<video id="{vid_id}" class="clip" data-start="{start}" data-duration="{dur}" data-media-start="{media}" '
                f'data-track-index="1" muted playsinline src="assets/screens/{src}"></video>')

    def img(img_id, src, start, dur):
        return f'<img id="{img_id}" class="clip" data-start="{start}" data-duration="{dur}" data-track-index="1" src="assets/screens/{src}" alt="">'

    inner = (img("a-still", "01-today.png", 0, va_start)
             + vid("a-vid", "02-checkin-journal.mp4", va_start, 2.4, 0)
             + img("a-after", "03-today-journal.png", round(va_start + 2.4, 3), round(vb_start - va_start - 2.4 + 0.2, 3))
             + vid("b-vid", "04-read-entry.mp4", vb_start, round(vc_start - vb_start, 3), max(vb_media, 0))
             + vid("c-vid", "06-finish-day.mp4", vc_start, round(end - vc_start, 3), vc_media))

    pop_a = dict(region=(48, 1638, 1074, 224), scale=0.62, centre=(560, 1250))
    pop_b = dict(region=(30, 890, 1110, 560), scale=0.6, centre=(560, 1030))
    pop_c = dict(region=(670, 85, 460, 460), scale=0.82, centre=(700, 740))
    pops = (pop("pop-a", vid("pa-vid", "02-checkin-journal.mp4", va_start, 2.3, 0), radius="30px", **pop_a)
            + pop("pop-b", vid("pb-vid", "04-read-entry.mp4", vb_start, round(b(12.6) + 0.3 - vb_start, 3), max(vb_media, 0)), radius="36px", **pop_b)
            + pop("pop-c", vid("pc-vid", "06-finish-day.mp4", vc_start, round(b(23.1) + 0.3 - vc_start, 3), vc_media), radius="50%", **pop_c))

    css = """
    #stage { position: absolute; inset: 0; perspective: 2400px; }
    .title { top: 330px; }
"""
    body = f"""    {glow("glow-a", AMETHYST)}
    {glow("glow-b", SAPPHIRE)}
    {glow("glow-c", EMERALD)}
    <h1 class="title" id="t-a">{words("One tap. Done.", 2, AMETHYST)}</h1>
    <h1 class="title" id="t-b">{words("Log what counts.", 2, SAPPHIRE)}</h1>
    <h1 class="title" id="t-c">{words("Close the day.", 2, EMERALD)}</h1>
    <div id="stage">{phone("demo-phone", inner)}</div>
    {pops}"""

    js = ""
    # Glows follow the segment's accent.
    js += '    tl.fromTo("#glow-a", { opacity: 0 }, { opacity: 0.7, duration: 0.6, ease: "power2.out" }, 0);\n'
    js += '    tl.to("#glow-a", { opacity: 0, duration: 0.4 }, B(7.5));\n'
    js += '    tl.to("#glow-b", { opacity: 0.7, duration: 0.5 }, B(7.75));\n'
    js += '    tl.to("#glow-b", { opacity: 0, duration: 0.4 }, B(15.5));\n'
    js += '    tl.to("#glow-c", { opacity: 0.6, duration: 0.5 }, B(15.75));\n'
    js += '    tl.to("#glow-c", { opacity: 1, scale: 1.15, duration: 0.6, ease: "power2.out" }, B(18.3));\n'
    # The phone: arrives out of the rings' zoom, turns like a turntable between segments, whips off left at the end.
    js += ('    tl.fromTo("#demo-phone", { rotationY: -22, rotationX: 10, scale: 1.55, y: 80, filter: "blur(16px)" }, '
           '{ rotationY: -11, rotationX: 4, scale: 1, y: 0, filter: "blur(0px)", duration: 0.8, ease: "expo.out" }, 0);\n')
    js += '    tl.to("#demo-phone", { rotationY: -5, rotationX: 3, duration: B(7.25) - 0.8, ease: "none" }, 0.8);\n'
    js += '    tl.to("#demo-phone", { rotationY: 90, filter: "blur(6px)", duration: B(0.5), ease: "power3.in" }, B(7.25));\n'
    js += ('    tl.fromTo("#demo-phone", { rotationY: -90, filter: "blur(6px)" }, '
           '{ rotationY: 9, filter: "blur(0px)", duration: 0.7, ease: "expo.out", immediateRender: false }, B(7.75));\n')
    js += '    tl.to("#demo-phone", { rotationY: 4, duration: B(15.25) - B(7.75) - 0.7, ease: "none" }, B(7.75) + 0.7);\n'
    js += '    tl.to("#demo-phone", { rotationY: 90, filter: "blur(6px)", duration: B(0.5), ease: "power3.in" }, B(15.25));\n'
    js += ('    tl.fromTo("#demo-phone", { rotationY: -90, filter: "blur(6px)" }, '
           '{ rotationY: -9, filter: "blur(0px)", duration: 0.7, ease: "expo.out", immediateRender: false }, B(15.75));\n')
    js += '    tl.to("#demo-phone", { rotationY: -4, duration: B(23.5) - B(15.75) - 0.7, ease: "none" }, B(15.75) + 0.7);\n'
    js += '    tl.to("#demo-phone", { scale: 1.05, duration: 0.5, ease: "expo.out" }, B(18.3));\n'
    js += '    tl.to("#demo-phone", { x: -1150, rotationY: -30, filter: "blur(18px)", duration: B(0.5), ease: "power3.in" }, B(23.5));\n'
    # Titles.
    js += title_in("#t-a", 0, gap=0.12).replace("stagger: 0.12 }", "stagger: { each: 0.12 } }")
    js += '    tl.set("#t-a .w:nth-child(3)", { opacity: 0 }, 0.01);\n'
    js += ('    tl.fromTo("#t-a .w:nth-child(3)", { opacity: 0, filter: "blur(10px)", scale: 1.25 }, '
           '{ opacity: 1, filter: "blur(0px)", scale: 1, duration: 0.2, ease: "expo.out", immediateRender: false }, B(2));\n')
    js += title_out("#t-a", "B(7.2)")
    js += title_in("#t-b", "B(8)")
    js += title_out("#t-b", "B(15.2)")
    js += title_in("#t-c", "B(16)")
    js += '    tl.to("#t-c", { x: -1150, filter: "blur(18px)", duration: B(0.5), ease: "power3.in" }, B(23.5));\n'
    # Cards lifting out of the screen.
    js += pop_motion("pop-a", pop_a["region"], pop_a["scale"], pop_a["centre"], "B(2.4)", "B(5.5)")
    js += pop_motion("pop-b", pop_b["region"], pop_b["scale"], pop_b["centre"], "B(10.4)", "B(12.6)")
    js += pop_motion("pop-c", pop_c["region"], pop_c["scale"], pop_c["centre"], "B(19.4)", "B(23.1)")
    return page("demo", css, body, js), (va_start, vb_start, vb_media, vc_start, vc_media)


# ---------------------------------------------------------------- 3. carousel (beats 28-36)
def carousel():
    shots = [("07-all-done.png", -30), ("08-detail-meditate.png", 0), ("01-today.png", 30),
             ("09-insights.png", 60), ("10-habits.png", 90)]
    phones = []
    for i, (src, angle) in enumerate(shots):
        phones.append(f'<div class="cphone" style="transform: rotateY({angle}deg) translateZ(900px);">'
                      f'<div class="cscreen"><img src="assets/screens/{src}" alt=""></div>'
                      f'<div class="island"></div><div class="dim" id="dim{i}"></div></div>')
    css = """
    #c-stage { position: absolute; inset: 0; perspective: 2400px; }
    #c-ring { position: absolute; left: 540px; top: 1090px; width: 0; height: 0; transform-style: preserve-3d; }
    .cphone { position: absolute; left: -213px; top: -444px; width: 426px; height: 888px; border-radius: 68px; padding: 15px;
      background: linear-gradient(150deg, #3A3744 0%, #121117 22%, #0A0A0E 60%, #2A2833 100%);
      box-shadow: 0 60px 120px rgba(0, 0, 0, 0.7), 0 0 0 2px rgba(255, 255, 255, 0.10); backface-visibility: hidden; }
    .cscreen { position: relative; width: 396px; height: 858px; border-radius: 54px; overflow: hidden; }
    .cscreen img { position: absolute; left: 0; top: 0; width: 1170px; height: 2532px; transform: scale(0.3385); transform-origin: 0 0; }
    .dim { position: absolute; inset: 0; border-radius: 68px; background: #0B0B10; opacity: 0.6; }
    #c-word { position: absolute; left: 90px; top: 345px; width: 900px; height: 150px; }
    #c-word .title { top: 0; left: 0; width: 900px; font-size: 112px; }
"""
    body = f"""    {glow("c-glow", AMETHYST, "50% 58%", "48%")}
    <div id="c-word">
      <h1 class="title" id="cw0" style="color: {AMBER}">Streaks.</h1>
      <h1 class="title" id="cw1" style="color: {SAPPHIRE}">Goals.</h1>
      <h1 class="title" id="cw2" style="color: {AMETHYST}">Insights.</h1>
    </div>
    <div id="c-stage"><div id="c-ring">{"".join(phones)}</div></div>"""
    js = '    tl.set("#c-glow", { opacity: 0.55 }, 0);\n'
    # No filter on the ring itself: a filter flattens preserve-3d. Blur the phones instead.
    js += ('    tl.fromTo("#c-ring", { z: -900, rotationY: 34 }, '
           '{ z: -900, rotationY: 0, duration: 0.8, ease: "expo.out" }, 0);\n')
    js += '    tl.fromTo(".cphone", { filter: "blur(16px)" }, { filter: "blur(0px)", duration: 0.6, ease: "expo.out" }, 0);\n'
    js += '    tl.to("#dim1", { opacity: 0, duration: 0.4 }, 0.1);\n'
    for k, beat in ((1, 2.6), (2, 4.6)):
        js += f'    tl.to("#c-ring", {{ rotationY: {-30 * k}, duration: B(0.4), ease: "power3.inOut" }}, B({beat}));\n'
        js += f'    tl.to("#dim{k}", {{ opacity: 0.6, duration: B(0.4) }}, B({beat}));\n'
        js += f'    tl.to("#dim{k + 1}", {{ opacity: 0, duration: B(0.4) }}, B({beat}));\n'
    # The word rolls like a slot machine on each turn.
    js += '    tl.set(["#cw1", "#cw2"], { opacity: 0 }, 0);\n'
    js += ('    tl.fromTo("#cw0", { opacity: 0, y: 90, filter: "blur(12px)" }, '
           '{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.4, ease: "expo.out" }, 0.05);\n')
    for k, beat in ((1, 2.6), (2, 4.6)):
        js += f'    tl.to("#cw{k - 1}", {{ opacity: 0, y: -90, filter: "blur(12px)", duration: B(0.4), ease: "power3.in" }}, B({beat}));\n'
        js += (f'    tl.fromTo("#cw{k}", {{ opacity: 0, y: 90, filter: "blur(12px)" }}, '
               f'{{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.4, ease: "expo.out", immediateRender: false }}, B({beat + 0.4}));\n')
    js += '    tl.to(["#c-ring", "#c-word"], { y: -700, duration: B(0.5), ease: "power3.in" }, B(7.5));\n'
    js += '    tl.to([".cphone", "#c-word"], { filter: "blur(18px)", duration: B(0.5), ease: "power3.in" }, B(7.5));\n'
    return page("carousel", css, body, js)


# ---------------------------------------------------------------- 4. streak (beats 36-44)
# The Meditate habit's last 12 weeks, as its own screen draws them: rows Mon-Sun, columns weeks.
MISSED = {(0, 0), (1, 2), (2, 6), (3, 1), (3, 4), (3, 5), (4, 5), (5, 4), (6, 3)}
FUTURE = {(r, 11) for r in range(2, 7)}
TODAY = (1, 11)


def streak():
    cells = []
    for r in range(7):
        for c in range(12):
            if (r, c) in FUTURE:
                kind = "future"
            elif (r, c) in MISSED:
                kind = "missed"
            elif (r, c) == TODAY:
                kind = "done today"
            else:
                kind = "done"
            cells.append(f'<i class="cell {kind}"></i>')
    css = """
    #s-group { position: absolute; inset: 0; }
    #s-num { position: absolute; left: 0; top: 330px; width: 1080px; text-align: center; color: #FFB547;
      font: 800 240px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.05em; }
    #s-label { position: absolute; left: 0; top: 588px; width: 1080px; text-align: center; color: #F4F2FA;
      font: 700 52px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.02em; }
    #s-grid { position: absolute; left: 161px; top: 684px; width: 758px; display: grid;
      grid-template-columns: repeat(12, 54px); grid-auto-rows: 54px; gap: 10px; }
    .cell { display: block; border-radius: 14px; }
    .cell.done { background: linear-gradient(160deg, #5BE3AE, #2FBF86); box-shadow: 0 0 22px rgba(52, 211, 153, 0.35); }
    .cell.missed { border: 3px solid rgba(255, 255, 255, 0.16); }
    .cell.future { background: rgba(255, 255, 255, 0.035); }
    .cell.today { outline: 5px solid #F4F2FA; outline-offset: 3px; }
    #s-still { top: 1160px; font-size: 72px; }
"""
    body = f"""    {glow("s-glow", AMBER, "50% 26%", "40%")}
    <div id="s-group">
      <div id="s-num">0</div>
      <div id="s-label">day streak on Meditate</div>
      <div id="s-grid">{"".join(cells)}</div>
      <h2 class="title" id="s-still">{words("Still going.", 1, AMBER)}</h2>
    </div>"""
    js = '    tl.fromTo("#s-glow", { opacity: 0 }, { opacity: 0.6, duration: 0.6 }, 0);\n'
    js += ('    tl.fromTo("#s-group", { y: 600, filter: "blur(18px)" }, '
           '{ y: 0, filter: "blur(0px)", duration: 0.7, ease: "expo.out" }, 0);\n')
    js += ('    const n = { v: 0 };\n    tl.to(n, { v: 34, duration: B(4), ease: "power3.out", '
           'onUpdate: () => { document.querySelector("#s-num").textContent = Math.round(n.v); } }, 0.1);\n')
    js += ('    tl.fromTo("#s-label", { opacity: 0, filter: "blur(10px)" }, '
           '{ opacity: 1, filter: "blur(0px)", duration: 0.25 }, B(1));\n')
    js += ('    tl.fromTo("#s-grid .cell", { opacity: 0, scale: 0.2 }, { opacity: 1, scale: 1, duration: 0.35, ease: "expo.out", '
           'stagger: { grid: [7, 12], from: "start", axis: null, amount: B(3) } }, B(1));\n')
    js += title_in("#s-still", "B(4.5)", gap=0.14)
    js += '    tl.to("#s-group", { x: -1150, filter: "blur(18px)", duration: B(0.5), ease: "power3.in" }, B(7.5));\n'
    return page("streak", css, body, js)


# ---------------------------------------------------------------- 5. month (beats 44-50)
def month():
    r = 96
    c = 2 * 3.14159265 * r
    css = f"""
    #m-stage {{ position: absolute; inset: 0; perspective: 2400px; }}
    #m-title {{ top: 300px; font-size: 88px; }}
    #m-card {{ position: absolute; left: 150px; top: 916px; width: 320px; height: 320px; border-radius: 48px;
      background: rgba(22, 20, 30, 0.92); border: 2px solid rgba(255, 255, 255, 0.14); box-shadow: 0 50px 100px rgba(0, 0, 0, 0.7); }}
    #m-card svg {{ position: absolute; left: 40px; top: 40px; width: 240px; height: 240px; }}
    #m-pct {{ position: absolute; left: 0; top: 122px; width: 320px; text-align: center; color: #F4F2FA;
      font: 800 72px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.04em; }}
    #m-pct small {{ font-size: 40px; }}
    #m-iris {{ position: absolute; inset: 0; background: {AMETHYST}; clip-path: circle(0px at 310px 1076px); }}
"""
    body = f"""    {glow("m-glow", AMETHYST, "50% 60%", "46%")}
    <h1 class="title" id="m-title">{words("Your month, at a glance.", 1, AMETHYST).replace('month,</span> ', 'month,</span><br>')}</h1>
    <div id="m-stage">{phone("m-phone", '<img src="assets/screens/09-insights.png" alt="">')}</div>
    <div id="m-card">
      <svg viewBox="0 0 240 240">
        <circle cx="120" cy="120" r="{r}" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="22"/>
        <circle id="m-arc" cx="120" cy="120" r="{r}" fill="none" stroke="{AMETHYST}" stroke-width="22" stroke-linecap="round"
          stroke-dasharray="{c:.1f}" stroke-dashoffset="{c:.1f}" transform="rotate(-90 120 120)"/>
      </svg>
      <div id="m-pct"><span id="m-n">0</span><small>%</small></div>
    </div>
    <div id="m-iris"></div>"""
    js = '    tl.fromTo("#m-glow", { opacity: 0 }, { opacity: 0.6, duration: 0.6 }, 0);\n'
    js += ('    tl.fromTo("#m-phone", { x: 1150, rotationY: 40, filter: "blur(18px)" }, '
           '{ x: 0, rotationY: 10, filter: "blur(0px)", duration: 0.75, ease: "expo.out" }, 0);\n')
    js += '    tl.to("#m-phone", { rotationY: 5, duration: B(5.4) - 0.75, ease: "none" }, 0.75);\n'
    js += title_in("#m-title", "B(0.5)", gap=0.1)
    js += ('    tl.fromTo("#m-card", { opacity: 0, scale: 0.5, y: 60, filter: "blur(10px)" }, '
           '{ opacity: 1, scale: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: "expo.out" }, B(2));\n')
    js += f'    tl.to("#m-arc", {{ strokeDashoffset: {c * 0.14:.1f}, duration: B(2.4), ease: "power3.out" }}, B(2.2));\n'
    js += ('    const m = { v: 0 };\n    tl.to(m, { v: 86, duration: B(2.4), ease: "power3.out", '
           'onUpdate: () => { document.querySelector("#m-n").textContent = Math.round(m.v); } }, B(2.2));\n')
    # Iris out of the ring into the claim's amethyst field.
    js += ('    tl.to("#m-iris", { clipPath: "circle(2300px at 310px 1076px)", duration: B(0.6), ease: "power3.in" }, B(5.4));\n')
    return page("month", css, body, js)


# ---------------------------------------------------------------- 6. claim (beats 50-57)
def claim():
    css = """
    #root { background: #A78BFA; }
    #k-lines { position: absolute; left: 120px; top: 470px; width: 840px; margin: 0; text-align: center; color: #0B0B10;
      font: 800 108px/1.04 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.05em; }
    #k-lines .line { display: block; }
    #k-sub { position: absolute; left: 120px; top: 880px; width: 840px; margin: 0; text-align: center; color: #0B0B10;
      font: 700 46px/1.25 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.01em; }
    #k-sub .w { display: inline-block; }
"""
    body = f"""    <h2 id="k-lines">
      <span class="line" id="k1">Free.</span>
      <span class="line" id="k2">Private.</span>
      <span class="line" id="k3">No sign-up.</span>
    </h2>
    <p id="k-sub">{words("Your habits stay on your phone.").replace("stay</span> ", "stay</span><br>")}</p>"""
    js = ""
    floods = [(0, None), (0.75, SAPPHIRE), (1.5, EMERALD)]
    for i, (beat, color) in enumerate(floods):
        if color:
            js += f'    tl.to("#root", {{ backgroundColor: "{color}", duration: 0.3, ease: "power2.inOut" }}, B({beat}) - 0.15);\n'
        js += (f'    tl.fromTo("#k{i + 1}", {{ opacity: 0, scale: 1.35, filter: "blur(14px)" }}, '
               f'{{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.24, ease: "expo.out" }}, B({beat}));\n')
    js += ('    tl.fromTo("#k-sub .w", { opacity: 0, filter: "blur(8px)" }, '
           '{ opacity: 1, filter: "blur(0px)", duration: 0.16, stagger: 0.07 }, B(2.25));\n')
    js += '    tl.to(["#k-lines", "#k-sub"], { opacity: 0, filter: "blur(14px)", scale: 0.96, duration: 0.2, ease: "power2.in" }, B(7.35));\n'
    js += '    tl.to("#root", { backgroundColor: "#0B0B10", duration: 0.3, ease: "power2.inOut" }, B(7.55));\n'
    return page("claim", css, body, js)


# ---------------------------------------------------------------- 7. end card (beats 57-64)
def endcard():
    ring_len = 1000  # long enough for the icon's arc
    letters = "".join(f'<span class="l">{ch}</span>' for ch in "Habits")
    css = """
    #e-icon { position: absolute; left: 390px; top: 640px; width: 300px; height: 300px; }
    #e-icon svg { width: 300px; height: 300px; overflow: visible; }
    #e-name { position: absolute; left: 0; top: 986px; width: 1080px; margin: 0; text-align: center; color: #F4F2FA;
      font: 800 150px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.045em; }
    #e-name .l { display: inline-block; }
    #e-tag { position: absolute; left: 0; top: 1170px; width: 1080px; margin: 0; text-align: center; color: #B0ABC0;
      font: 600 48px/1 "Plus Jakarta Sans", sans-serif; letter-spacing: -0.01em; }
    #e-tag .w { display: inline-block; }
"""
    body = f"""    {glow("e-glow", AMETHYST, "50% 40%", "38%")}
    <div id="e-icon">
      <svg viewBox="0 0 512 512">
        <defs>
          <linearGradient id="e-ringg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="#A78BFA"/><stop offset="0.5" stop-color="#60A5FA"/><stop offset="1" stop-color="#2DD4BF"/>
          </linearGradient>
        </defs>
        <rect id="e-tile" width="512" height="512" rx="112" fill="#14121C" stroke="rgba(255,255,255,0.10)" stroke-width="3"/>
        <circle cx="256" cy="256" r="168" fill="none" stroke="#FFFFFF" stroke-opacity="0.07" stroke-width="22"/>
        <path id="e-arc" d="M256.0 88.0 A168 168 0 1 1 98.1 198.5" fill="none" stroke="url(#e-ringg)" stroke-width="22"
          stroke-linecap="round" stroke-dasharray="{ring_len}" stroke-dashoffset="{ring_len}"/>
        <g id="e-gem">
          <polygon points="190,200 230,244 146,244" fill="#C4B5FD"/>
          <polygon points="190,200 322,200 282,244 230,244" fill="#EDE9FE"/>
          <polygon points="322,200 366,244 282,244" fill="#A78BFA"/>
          <polygon points="146,244 230,244 256,362" fill="#8B5CF6"/>
          <polygon points="230,244 282,244 256,362" fill="#A78BFA"/>
          <polygon points="282,244 366,244 256,362" fill="#6D28D9"/>
        </g>
      </svg>
    </div>
    <h2 id="e-name">{letters}</h2>
    <p id="e-tag">{words("Keep every habit.")}</p>"""
    js = '    tl.fromTo("#e-glow", { opacity: 0 }, { opacity: 0.75, duration: 0.8 }, 0);\n'
    js += ('    tl.fromTo("#e-icon", { opacity: 0, scale: 0.55, filter: "blur(14px)" }, '
           '{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.6, ease: "expo.out" }, 0);\n')
    js += f'    tl.to("#e-arc", {{ strokeDashoffset: 0, duration: B(2), ease: "power3.inOut" }}, B(0.4));\n'
    js += ('    tl.fromTo("#e-gem", { opacity: 0, y: -60, transformOrigin: "50% 50%" }, '
           '{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, B(1));\n')
    js += ('    tl.fromTo("#e-name .l", { opacity: 0, y: 40, filter: "blur(10px)" }, '
           '{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.35, ease: "expo.out", stagger: 0.06 }, B(1.5));\n')
    js += ('    tl.fromTo("#e-tag .w", { opacity: 0, filter: "blur(8px)" }, '
           '{ opacity: 1, filter: "blur(0px)", duration: 0.2, stagger: 0.09 }, B(2.5));\n')
    return page("endcard", css, body, js)


OUT.mkdir(exist_ok=True)
demo_html, timing = demo()
for name, html in [("intro", intro()), ("demo", demo_html), ("carousel", carousel()), ("streak", streak()),
                   ("month", month()), ("claim", claim()), ("endcard", endcard())]:
    (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    print("wrote", name)
print("demo video starts / media starts:", timing)
