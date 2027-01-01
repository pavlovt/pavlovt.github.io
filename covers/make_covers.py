"""Generate the geometric book covers shown on the site.

    python covers/make_covers.py            # every cover and banner
    python covers/make_covers.py kvesto     # only the named ones

Writes covers/<book>.png (300x450) for the site, and full-size 1600x2400 PNGs
into covers/full/ (not committed) for use as EPUB covers. Needs Google Chrome
for rendering and the Source Sans 3 fonts from the compiled-books repo.
"""
import math
import random
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
FONTS = Path(r"D:\my\books\compiled-books\fonts")
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
BG = "#121318"
DIM = "#3a3d48"


def head():
    f = FONTS.as_uri()
    return f"""<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: S3; src: url({f}/SourceSans3-Regular.ttf); font-weight: 400; }}
@font-face {{ font-family: S3; src: url({f}/SourceSans3-Bold.ttf); font-weight: 700; }}
html, body {{ margin: 0; height: 100%; background: {BG}; overflow: hidden; }}
svg {{ display: block; width: 100vw; height: 100vh; }}
</style>"""


def cover(art, accent, glow_at, label, line1, line2, subtitle, size1=200, size2=200, note=""):
    gx, gy = glow_at
    # the title block hangs from line 2, so a smaller second line keeps the spacing tight
    y1 = 2120 - round(size2 * 0.93)
    note_svg = f'<text x="140" y="2340" font-size="28" fill="#6c707c">{note}</text>' if note else ""
    return head() + f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 2400">
<defs>
  <radialGradient id="glow" cx="{gx}" cy="{gy}" r="1000" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{accent}" stop-opacity=".5"/>
    <stop offset=".4" stop-color="{accent}" stop-opacity=".11"/>
    <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/>
  </linearGradient>
</defs>
<rect width="1600" height="2400" fill="{BG}"/>
<rect width="1600" height="2400" fill="url(#glow)"/>
{art}
<rect y="1300" width="1600" height="500" fill="url(#fade)"/>
<rect y="1800" width="1600" height="600" fill="{BG}"/>
<g font-family="S3">
  <text x="140" y="{y1 - 190}" font-size="40" font-weight="700" letter-spacing="9" fill="{accent}">{label}</text>
  <text x="130" y="{y1}" font-size="{size1}" font-weight="700" fill="#fff" letter-spacing="-4">{line1}</text>
  <text x="130" y="2120" font-size="{size2}" font-weight="400" fill="#fff" letter-spacing="-3">{line2}</text>
  <rect x="140" y="2170" width="180" height="10" fill="{accent}"/>
  <text x="140" y="2268" font-size="52" fill="#c4c7d0">{subtitle}</text>
  {note_svg}
</g>
</svg>"""


def pt(cx, cy, r, deg):
    return cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg))


def arc(cx, cy, r, a0, a1):
    x0, y0 = pt(cx, cy, r, a0)
    x1, y1 = pt(cx, cy, r, a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return f"M{x0:.1f} {y0:.1f} A{r} {r} 0 {large} 1 {x1:.1f} {y1:.1f}"


# Svelte 5: a signal rippling out through a dependency graph
def svelte_art(accent):
    rnd = random.Random(5)
    cx, cy = 1040, 820
    p = [f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffc078"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for i, r in enumerate(range(90, 1500, 70)):
        dash = "" if i % 4 else ' stroke-dasharray="4 18"'
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#ring)" stroke-width="{max(1.5, 9 - i * .35):.1f}" opacity="{max(.06, .85 - i * .045):.2f}"{dash}/>')
    for i in range(7):
        r = 220 + i * 140
        a0 = rnd.uniform(0, 360)
        p.append(f'<path d="{arc(cx, cy, r, a0, a0 + rnd.uniform(40, 110))}" fill="none" stroke="#ffd2a8" stroke-width="22" stroke-linecap="round" opacity="{.75 - i * .08:.2f}"/>')
    nodes = []
    while len(nodes) < 46:
        x, y = rnd.uniform(80, 1520), rnd.uniform(90, 1560)
        if all(math.dist((x, y), n) > 120 for n in nodes):
            nodes.append((x, y))
    for a in nodes:
        for b in sorted(nodes, key=lambda n: math.dist(a, n))[1:3]:
            hot = math.dist(a, (cx, cy)) < 620 and math.dist(b, (cx, cy)) < 620
            p.append(f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="{accent if hot else DIM}" stroke-width="{3 if hot else 2}" opacity=".85"/>')
    for x, y in nodes:
        if math.dist((x, y), (cx, cy)) < 620:
            p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="{accent}"/><circle cx="{x:.0f}" cy="{y:.0f}" r="26" fill="none" stroke="{accent}" stroke-width="2" opacity=".5"/>')
        else:
            p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="9" fill="{BG}" stroke="#5a5e6b" stroke-width="3"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="74" fill="{accent}"/><circle cx="{cx}" cy="{cy}" r="22" fill="#fff"/>')
    return "\n".join(p), (cx, cy)


# SvelteKit 3: a route tree drawn like a transit map, one request lit up
def sveltekit_art(accent):
    levels = [
        [("/", 780)],
        [("/blog", 360), ("/shop", 780), ("/api", 1220)],
        [("[slug]", 200), ("+layout", 470), ("[id]", 690), ("cart", 900), ("+server", 1110), ("auth", 1360)],
        [("+page", 140), ("+page", 300), ("load", 560), ("+page", 690), ("form", 860), ("+page", 1010), ("GET", 1160), ("POST", 1300), ("hooks", 1460)],
    ]
    xs = [180, 560, 940, 1320]
    parents = {1: [0, 0, 0], 2: [0, 0, 1, 1, 2, 2], 3: [0, 0, 1, 2, 3, 3, 4, 4, 5]}
    lit = {(0, 0), (1, 1), (2, 3), (3, 4)}
    # the tree runs top to bottom: swap roles so levels go down the page
    pos = {(li, i): (y, 180 + xs[li] * 0.98) for li, lv in enumerate(levels) for i, (_, y) in enumerate(lv)}
    p = []
    for li in range(1, 4):
        for i, par in enumerate(parents[li]):
            (x0, y0), (x1, y1) = pos[(li - 1, par)], pos[(li, i)]
            mid = (y0 + y1) / 2
            on = (li - 1, par) in lit and (li, i) in lit
            d = f"M{x0:.0f} {y0:.0f} V{mid:.0f} H{x1:.0f} V{y1:.0f}"
            if on:
                p.append(f'<path d="{d}" fill="none" stroke="{accent}" stroke-width="34" opacity=".18" stroke-linejoin="round"/>')
            p.append(f'<path d="{d}" fill="none" stroke="{accent if on else DIM}" stroke-width="{12 if on else 7}" stroke-linejoin="round" stroke-linecap="round"/>')
    for (li, i), (x, y) in pos.items():
        name = levels[li][i][0]
        on = (li, i) in lit
        if name in ("+server", "GET", "POST", "hooks"):
            p.append(f'<rect x="{x - 24}" y="{y - 24}" width="48" height="48" rx="8" fill="{accent if on else BG}" stroke="{accent if on else "#5a5e6b"}" stroke-width="5"/>')
        else:
            p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{30 if on else 22}" fill="{"#fff" if on else BG}" stroke="{accent if on else "#5a5e6b"}" stroke-width="{10 if on else 5}"/>')
        p.append(f'<text x="{x + 44:.0f}" y="{y + 12:.0f}" font-family="Consolas, monospace" font-size="34" fill="{accent if on else "#6c707c"}" transform="rotate(-35 {x + 44:.0f} {y + 12:.0f})">{name}</text>')
    # pulses travelling along the lit route
    for (li, i) in lit:
        x, y = pos[(li, i)]
        p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="70" fill="none" stroke="{accent}" stroke-width="2" opacity=".45"/><circle cx="{x:.0f}" cy="{y:.0f}" r="110" fill="none" stroke="{accent}" stroke-width="1.5" opacity=".2"/>')
    return "\n".join(p), pos[(2, 3)]


# Astro 7: a starfield with a few lit islands and their orbits
def astro_art(accent):
    rnd = random.Random(7)
    p = [f'<radialGradient id="isl" cx=".35" cy=".35" r=".75"><stop offset="0" stop-color="#ffd1f5"/><stop offset=".45" stop-color="{accent}"/><stop offset="1" stop-color="#3b1a6b"/></radialGradient>']
    for _ in range(420):
        x, y = rnd.uniform(0, 1600), rnd.uniform(0, 1750)
        p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice([1.5, 2, 2.5, 3.5])}" fill="#e9dcff" opacity="{rnd.uniform(.15, .8):.2f}"/>')
    islands = [(1060, 640, 170), (420, 380, 90), (330, 1180, 120), (1250, 1320, 70), (760, 1000, 55)]
    for (a, b) in [(0, 1), (0, 4), (4, 2), (4, 3), (0, 3)]:
        (x0, y0, _), (x1, y1, _) = islands[a], islands[b]
        p.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{accent}" stroke-width="2" stroke-dasharray="6 14" opacity=".55"/>')
    for i, (x, y, r) in enumerate(islands):
        for k in range(1, 4):
            p.append(f'<ellipse cx="{x}" cy="{y}" rx="{r * (1.5 + k * .55):.0f}" ry="{r * (0.55 + k * .2):.0f}" fill="none" stroke="{accent}" stroke-width="{3 - k * .6:.1f}" opacity="{.6 - k * .14:.2f}" transform="rotate({-18 + i * 9} {x} {y})"/>')
        p.append(f'<circle cx="{x}" cy="{y}" r="{r * 1.6:.0f}" fill="{accent}" opacity=".12"/><circle cx="{x}" cy="{y}" r="{r}" fill="url(#isl)"/>')
    return "\n".join(p), islands[0][:2]


# SvelteKit Interview Prep: nine days as nine progress rings
def prep_art(accent):
    p = []
    size, gap, x0, y0 = 380, 40, 190, 200
    for d in range(9):
        col, row = d % 3, d // 3
        x, y = x0 + col * (size + gap), y0 + row * (size + gap)
        cx, cy = x + size / 2, y + size / 2
        done = d == 8
        p.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="28" fill="{"#17223a" if done else "#181b23"}" stroke="{accent if done else "#262a35"}" stroke-width="{4 if done else 2}"/>')
        p.append(f'<circle cx="{cx}" cy="{cy}" r="120" fill="none" stroke="#2a2f3c" stroke-width="22"/>')
        frac = (d + 1) / 9
        if frac >= 1:
            p.append(f'<circle cx="{cx}" cy="{cy}" r="120" fill="none" stroke="{accent}" stroke-width="22"/>')
            p.append(f'<circle cx="{cx}" cy="{cy}" r="52" fill="{accent}"/><path d="M{cx - 24} {cy + 2} l16 16 l32 -34" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            p.append(f'<path d="{arc(cx, cy, 120, -90, -90 + 360 * frac)}" fill="none" stroke="{accent}" stroke-width="22" stroke-linecap="round" opacity="{.45 + frac * .5:.2f}"/>')
            p.append(f'<circle cx="{cx}" cy="{cy}" r="10" fill="{accent}" opacity="{.4 + frac * .5:.2f}"/>')
        p.append(f'<text x="{x + 28}" y="{y + 56}" font-family="S3" font-weight="700" font-size="36" fill="{accent if done else "#6c707c"}" letter-spacing="2">{d + 1:02d}</text>')
    last = (x0 + 2 * (size + gap) + size / 2, y0 + 2 * (size + gap) + size / 2)
    return "\n".join(p), last


# Living Well with Type 2 Diabetes: restless curves settling into calm ones
def diabetes_art(accent):
    rnd = random.Random(2)
    p = [f'<linearGradient id="calm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8a65"/><stop offset=".45" stop-color="#ffd166"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    p.append(f'<circle cx="1180" cy="430" r="230" fill="#ffd166" opacity=".14"/><circle cx="1180" cy="430" r="150" fill="none" stroke="#ffd166" stroke-width="6" opacity=".8"/>')
    for k in range(10):
        p.append(f'<path d="{arc(1180, 430, 190 + k * 28, 200 + k * 9, 260 + k * 9)}" fill="none" stroke="#ffd166" stroke-width="5" stroke-linecap="round" opacity="{.6 - k * .05:.2f}"/>')
    rows = 22
    for i in range(rows):
        base = 300 + i * 62
        calm = i / (rows - 1)
        amp = 150 * (1 - calm) ** 1.6 + 6
        freq = rnd.uniform(2.2, 3.4)
        phase = rnd.uniform(0, math.tau)
        pts = []
        for s in range(0, 81):
            x = -40 + s * 21
            y = base + amp * math.sin(phase + s / 80 * math.tau * freq) * (0.6 + 0.4 * math.sin(s / 13 + i))
            pts.append(f"{x:.0f},{y:.0f}")
        p.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="url(#calm)" stroke-width="{3 + 4 * calm:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="{.35 + .55 * calm:.2f}"/>')
    return "\n".join(p), (800, 1300)


PY_BLUE = "#4b9fe0"


# Python 3.15: indentation as structure; one block is running
def indent_art(accent):
    rows = [(0, 620, 0), (1, 520, 0), (1, 700, 0), (2, 460, 1), (2, 640, 1), (3, 380, 1),
            (2, 300, 1), (1, 560, 0), (0, 480, 0), (1, 620, 0), (2, 420, 0), (1, 340, 0)]
    p = []
    for i, (level, width, lit) in enumerate(rows):
        x, y = 190 + level * 150, 230 + i * 118
        for k in range(level):
            gx = 190 + k * 150 + 20
            p.append(f'<line x1="{gx}" y1="{y - 50}" x2="{gx}" y2="{y + 68}" stroke="{DIM}" stroke-width="4"/>')
        if lit:
            p.append(f'<rect x="{x - 14}" y="{y - 14}" width="{width + 28}" height="74" rx="37" fill="{accent}" opacity=".16"/>')
        p.append(f'<rect x="{x}" y="{y}" width="{width}" height="46" rx="23" fill="{accent if lit else "#2c3040"}"/>')
        if not lit:
            p.append(f'<rect x="{x}" y="{y}" width="{width * .3:.0f}" height="46" rx="23" fill="{PY_BLUE}" opacity=".75"/>')
    p.append(f'<text x="1180" y="520" font-family="Consolas, monospace" font-size="230" font-weight="700" fill="{accent}" opacity=".9">:</text>')
    return "\n".join(p), (760, 640)


# Python for AI and ML: gradient descent down the contours of a loss surface
def descent_art(accent):
    cx, cy = 980, 980
    p = [f'<linearGradient id="hill" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#a78bfa"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for i in range(16):
        r = 70 + i * 92
        pts = []
        for s in range(0, 181):
            t = s / 180 * math.tau
            wob = 1 + .10 * math.sin(3 * t + i * .5) + .06 * math.sin(5 * t - i * .3)
            pts.append(f"{cx + r * 1.25 * wob * math.cos(t - .5):.0f},{cy + r * .78 * wob * math.sin(t - .5):.0f}")
        p.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="url(#hill)" stroke-width="{max(2, 8 - i * .4):.1f}" opacity="{max(.12, .95 - i * .055):.2f}"/>')
    steps = [(250, 300), (520, 380), (700, 560), (810, 720), (880, 840), (930, 920), (962, 962), (cx, cy)]
    path = " ".join(f"{x},{y}" for x, y in steps)
    p.append(f'<polyline points="{path}" fill="none" stroke="#fff" stroke-width="8" stroke-linejoin="round" stroke-dasharray="2 22" stroke-linecap="round"/>')
    for i, (x, y) in enumerate(steps[:-1]):
        p.append(f'<circle cx="{x}" cy="{y}" r="{26 - i * 2}" fill="{BG}" stroke="#fff" stroke-width="7"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="90" fill="{accent}" opacity=".25"/><circle cx="{cx}" cy="{cy}" r="44" fill="{accent}"/><circle cx="{cx}" cy="{cy}" r="14" fill="#fff"/>')
    return "\n".join(p), (cx, cy)


# CCDV-F handbook: the eight exam domains as a ring, one look per volume
def ccdv_art(accent, vol):
    cx, cy = 800, 820
    p = [f'<linearGradient id="seg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b9c2ff"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for r in range(640, 1500, 90):
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{accent}" stroke-width="1.5" opacity="{max(.05, .3 - (r - 640) / 3000):.2f}"/>')
    heavy = {0, 3, 5}
    for s in range(8):
        a0 = -90 + s * 45 + 3
        a1 = a0 + 39
        if vol == 2:
            on = s in heavy
            p.append(f'<path d="{arc(cx, cy, 520, a0, a1)}" fill="none" stroke="{"url(#seg)" if on else DIM}" stroke-width="{120 if on else 40}"/>')
        else:
            p.append(f'<path d="{arc(cx, cy, 520, a0, a1)}" fill="none" stroke="url(#seg)" stroke-width="70" opacity="{.45 + s * .07:.2f}"/>')
    if vol == 1:
        for t in range(12):
            a = -90 + t * 30
            x0, y0 = pt(cx, cy, 380, a)
            x1, y1 = pt(cx, cy, 420, a)
            p.append(f'<line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" stroke="#d6dbff" stroke-width="8" stroke-linecap="round"/>')
    if vol == 3:
        for t in range(12):
            x, y = pt(cx, cy, 380, -90 + t * 30)
            p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="44" fill="{BG}" stroke="#2f3446" stroke-width="10"/>')
            p.append(f'<path d="{arc(x, y, 44, -90, -90 + 330)}" fill="none" stroke="{accent}" stroke-width="10" stroke-linecap="round" opacity="{.4 + t * .05:.2f}"/>')
    if vol == 2:
        for t in range(5):
            x0, y0 = pt(cx, cy, 300, -90 + t * 72)
            p.append(f'<circle cx="{x0:.0f}" cy="{y0:.0f}" r="18" fill="#d6dbff"/>')
    numeral = {1: "I", 2: "II", 3: "III"}[vol]
    p.append(f'<circle cx="{cx}" cy="{cy}" r="{230 if vol != 1 else 300}" fill="{accent}" opacity=".12"/>')
    p.append(f'<text x="{cx}" y="{cy + 95}" text-anchor="middle" font-family="S3" font-weight="700" font-size="270" fill="#fff" letter-spacing="-6">{numeral}</text>')
    return "\n".join(p), (cx, cy)


# Engineering with Models and Agents: a long waveform with its middle lit, and a routing fork to three model sizes
def dev_listening_art(accent, light="#ffe2a8"):
    cx, cy = 800, 860
    p = [f'<linearGradient id="seg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for r in range(700, 1500, 90):
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{accent}" stroke-width="1.5" opacity="{max(.05, .3 - (r - 700) / 3000):.2f}"/>')
    n = 27
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        h = 90 + 620 * math.exp(-3.2 * t * t) * (0.62 + 0.38 * math.cos(i * 1.9))
        x = 150 + i * 50
        lit = abs(t) < .42
        p.append(f'<rect x="{x - 13}" y="{cy - h / 2:.0f}" width="26" height="{h:.0f}" rx="13" fill="{"url(#seg)" if lit else "#4a4e5c"}" opacity="{1 if lit else .75}"/>')
    for dx, r, on in ((-330, 34, False), (0, 52, True), (330, 74, False)):
        p.append(f'<path d="M{cx} 250 C{cx} 330 {cx + dx} 300 {cx + dx} 380" fill="none" stroke="{light if on else DIM}" stroke-width="8"/>')
        p.append(f'<circle cx="{cx + dx}" cy="{400 + r}" r="{r}" fill="{BG}" stroke="{light if on else "#4a4e5c"}" stroke-width="12"/>')
    p.append(f'<circle cx="{cx}" cy="230" r="22" fill="#fff"/>')
    return "\n".join(p), (cx, cy)


# BraceML: nested braces, each pair one level of markup, over faint template code
def braceml_art(accent):
    cx, cy = 800, 820
    code = ["nav.menu > ul {", "  li > a href=/ 'Home'", "  li > a href=/shop 'Shop'", "}",
            "if users.length == 0 {", "  p.muted 'No users yet'", "} else {", "  ul {",
            "    each users as user (user.id) {", "      li > a '{user.name}'", "    }", "  }", "}"]
    p = [f'<linearGradient id="brace" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b8f5dc"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for i, line in enumerate(code * 2):
        p.append(f'<text x="90" y="{140 + i * 62}" font-family="Consolas, monospace" font-size="38" fill="#9aa0ad" opacity=".11" xml:space="preserve">{line.replace(">", "&gt;")}</text>')
    levels = 6
    for k in range(levels):
        size = 1500 - k * 210
        half = 620 - k * 95
        op = 0.18 + 0.82 * (k + 1) / levels
        fill = "url(#brace)" if k >= levels - 3 else accent
        for ch, x in (("{", cx - half), ("}", cx + half)):
            p.append(f'<text x="{x}" y="{cy}" text-anchor="middle" dominant-baseline="central" font-family="S3" font-weight="400" font-size="{size}" fill="{fill}" opacity="{op:.2f}">{ch}</text>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="120" fill="{accent}" opacity=".16"/><circle cx="{cx}" cy="{cy}" r="34" fill="{accent}"/><circle cx="{cx}" cy="{cy}" r="11" fill="#fff"/>')
    return "\n".join(p), (cx, cy)


def database(cx, cy, w, h, fill, line):
    """A database cylinder centred on (cx, cy): w wide, h tall."""
    rx, ry, top, bottom = w / 2, w * 0.17, cy - h / 2, cy + h / 2
    return (f'<path d="M{cx - rx} {top} V{bottom} A{rx} {ry} 0 0 0 {cx + rx} {bottom} V{top}" fill="{fill}"/>'
            f'<ellipse cx="{cx}" cy="{top}" rx="{rx}" ry="{ry}" fill="{line}"/>'
            f'<path d="M{cx - rx} {cy} A{rx} {ry} 0 0 0 {cx + rx} {cy}" fill="none" stroke="{line}" stroke-width="{w * 0.06:.0f}"/>')


def padlock(cx, cy, w, fill, line):
    """A closed padlock centred on (cx, cy): w wide, with a shackle above the body."""
    bh = w * 0.8
    body_top = cy - bh * 0.3
    r = w * 0.32
    sw = w * 0.14
    return (f'<path d="M{cx - r} {body_top + 2} V{body_top - r * 0.7} a{r} {r} 0 0 1 {2 * r} 0 V{body_top + 2}" fill="none" stroke="{line}" stroke-width="{sw:.0f}" stroke-linecap="round"/>'
            f'<rect x="{cx - w / 2}" y="{body_top}" width="{w}" height="{bh}" rx="{w * 0.14:.0f}" fill="{fill}"/>'
            f'<circle cx="{cx}" cy="{body_top + bh * 0.38}" r="{w * 0.09:.0f}" fill="{line}"/>'
            f'<rect x="{cx - w * 0.035:.0f}" y="{body_top + bh * 0.38}" width="{w * 0.07:.0f}" height="{bh * 0.28:.0f}" rx="{w * 0.03:.0f}" fill="{line}"/>')


# brace-cms: the BraceML braces around a database, over a faint content model
def brace_cms_art(accent):
    cx, cy = 800, 820
    code = ["export default defineConfig({", "  collections: [{", "    slug: 'posts',", "    fields: [",
            "      { name: 'title', type: 'text' },", "      { name: 'body', type: 'richText' },",
            "      { name: 'cover', type: 'upload' },", "    ],", "  }],", "});", "GET /api/posts?depth=1", "PATCH /api/posts/:id?publish=1", ""]
    p = [f'<linearGradient id="brace" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9dcff"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for i, line in enumerate(code * 2):
        p.append(f'<text x="90" y="{140 + i * 62}" font-family="Consolas, monospace" font-size="38" fill="#9aa0ad" opacity=".11" xml:space="preserve">{line.replace(">", "&gt;")}</text>')
    levels = 6
    for k in range(levels):
        size = 1500 - k * 210
        half = 620 - k * 95
        op = 0.18 + 0.82 * (k + 1) / levels
        fill = "url(#brace)" if k >= levels - 3 else accent
        for ch, x in (("{", cx - half), ("}", cx + half)):
            p.append(f'<text x="{x}" y="{cy}" text-anchor="middle" dominant-baseline="central" font-family="S3" font-weight="400" font-size="{size}" fill="{fill}" opacity="{op:.2f}">{ch}</text>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="{accent}" opacity=".16"/>')
    p.append(database(cx, cy, 150, 170, accent, "#ffffff"))
    return "\n".join(p), (cx, cy)


# brace-auth: the braces around a padlock, over a faint sign-in
def brace_auth_art(accent):
    cx, cy = 800, 820
    code = ["const auth = createAuth(db, {", "  issuer: 'My App',", "  me: (user) => ({ role: user.role }),", "  newAccount: (how) => ({ role: 'editor' }),", "});", "",
            "POST /auth/login", "POST /auth/login/code", "POST /auth/two-factor/enable", "GET  /auth/me", "POST /auth/invite/:token", ""]
    p = [f'<linearGradient id="brace" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd0dd"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for i, line in enumerate(code * 2):
        p.append(f'<text x="90" y="{140 + i * 62}" font-family="Consolas, monospace" font-size="38" fill="#9aa0ad" opacity=".11" xml:space="preserve">{line.replace(">", "&gt;")}</text>')
    levels = 6
    for k in range(levels):
        size = 1500 - k * 210
        half = 620 - k * 95
        op = 0.18 + 0.82 * (k + 1) / levels
        fill = "url(#brace)" if k >= levels - 3 else accent
        for ch, x in (("{", cx - half), ("}", cx + half)):
            p.append(f'<text x="{x}" y="{cy}" text-anchor="middle" dominant-baseline="central" font-family="S3" font-weight="400" font-size="{size}" fill="{fill}" opacity="{op:.2f}">{ch}</text>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="{accent}" opacity=".16"/>')
    p.append(padlock(cx, cy + 10, 150, accent, "#ffffff"))
    return "\n".join(p), (cx, cy)


# qa-gard: a browser window with a flow's steps ticked off, and a shield that holds the verdict
def shield(cx, cy, w, fill, line):
    """A shield centred on (cx, cy), w wide, with a check mark on it."""
    h = w * 1.18
    x0, y0 = cx - w / 2, cy - h / 2
    return (f'<path d="M{cx} {y0} L{x0 + w} {y0 + h * .16} V{y0 + h * .5} C{x0 + w} {y0 + h * .78} {cx + w * .2} {y0 + h * .93} {cx} {y0 + h} '
            f'C{cx - w * .2} {y0 + h * .93} {x0} {y0 + h * .78} {x0} {y0 + h * .5} V{y0 + h * .16} Z" fill="{fill}"/>'
            f'<path d="M{cx - w * .22} {cy} l{w * .15} {w * .16} l{w * .3} {-w * .34}" fill="none" stroke="{line}" stroke-width="{w * .1:.0f}" stroke-linecap="round" stroke-linejoin="round"/>')


def flow_window(x, y, w, h, accent, rows=("pass", "pass", "pass", "fail", "pass"), scale=1.0):
    """A browser window at (x, y) whose page is a list of steps, each with how it ended."""
    bar = 92 * scale
    p = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{28 * scale:.0f}" fill="#1b1d25" stroke="{accent}" stroke-opacity=".55" stroke-width="{5 * scale:.0f}"/>',
         f'<path d="M{x} {y + bar} H{x + w}" stroke="{accent}" stroke-opacity=".35" stroke-width="{4 * scale:.0f}"/>']
    for i in range(3):
        p.append(f'<circle cx="{x + (56 + i * 50) * scale}" cy="{y + bar / 2}" r="{13 * scale:.0f}" fill="{accent}" opacity="{0.9 - i * 0.25:.2f}"/>')
    p.append(f'<rect x="{x + 230 * scale}" y="{y + bar / 2 - 20 * scale}" width="{w - 290 * scale}" height="{40 * scale}" rx="{20 * scale}" fill="#2a2d38"/>')
    step = (h - bar - 60 * scale) / len(rows)
    for i, how in enumerate(rows):
        cy = y + bar + 30 * scale + step * (i + .5)
        cx = x + 86 * scale
        r = 30 * scale
        colour = accent if how == "pass" else "#ff5c6c"
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{colour}" opacity=".18"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{colour}" stroke-width="{5 * scale:.0f}"/>')
        if how == "pass":
            p.append(f'<path d="M{cx - r * .42} {cy} l{r * .3} {r * .32} l{r * .56} {-r * .64}" fill="none" stroke="{colour}" stroke-width="{6 * scale:.0f}" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            p.append(f'<path d="M{cx - r * .36} {cy - r * .36} l{r * .72} {r * .72} M{cx + r * .36} {cy - r * .36} l{-r * .72} {r * .72}" fill="none" stroke="{colour}" stroke-width="{6 * scale:.0f}" stroke-linecap="round"/>')
        width = (w - 300 * scale) * (0.62, 0.86, 0.5, 0.74, 0.66, 0.8)[i % 6]
        p.append(f'<rect x="{cx + 70 * scale}" y="{cy - 13 * scale}" width="{width:.0f}" height="{26 * scale}" rx="{13 * scale}" fill="#c4c7d0" opacity="{.5 if how == "pass" else .8}"/>')
    return "".join(p)


QA_FLOW = ["id: checkout", "goal: A visitor buys a book", "steps:", "  - do: Open the shop", "  - do: Put the first book in the cart",
           "  - do: Pay with the test card", "checks:", "  - expect: The order has a number", "  - expect: The cart is empty", ""]


def qa_gard_art(accent):
    cx, cy = 800, 800
    p = []
    for i, line in enumerate(QA_FLOW * 3):
        p.append(f'<text x="90" y="{140 + i * 62}" font-family="Consolas, monospace" font-size="38" fill="#9aa0ad" opacity=".11" xml:space="preserve">{line}</text>')
    p.append(flow_window(250, 330, 1100, 900, accent))
    p.append(f'<circle cx="1230" cy="1130" r="300" fill="{BG}" opacity=".55"/>')
    p.append(f'<g filter="drop-shadow(0 20px 30px rgba(0,0,0,.6))">{shield(1230, 1130, 380, accent, "#ffffff")}</g>')
    return "\n".join(p), (cx, cy)


def qa_gard_banner_art(accent):
    """What happens, left to right: a flow in plain words, a browser, a verdict."""
    p = []
    for col, x in enumerate((90, 900, 1710)):
        lines = QA_FLOW[col * 3:] + QA_FLOW[:col * 3]
        for i, line in enumerate(lines * 2):
            p.append(f'<text x="{x}" y="{80 + i * 58}" font-family="Consolas, monospace" font-size="36" fill="#9aa0ad" opacity=".1" xml:space="preserve">{line}</text>')
    xs = (1380, 1760, 2140)
    cy = 400
    for a, b in zip(xs, xs[1:]):
        p.append(f'<path d="M{a + 130} {cy} H{b - 150}" stroke="{accent}" stroke-width="8" stroke-dasharray="4 22" stroke-linecap="round" opacity=".8"/>'
                 f'<path d="M{b - 160} {cy - 22} l26 22 l-26 22" fill="none" stroke="{accent}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>')
    x = xs[0]
    sheet = f'<rect x="{x - 115}" y="{cy - 150}" width="230" height="300" rx="20" fill="#1b1d25" stroke="{accent}" stroke-opacity=".6" stroke-width="5"/>'
    for i, w in enumerate((150, 110, 160, 90, 130)):
        sheet += f'<rect x="{x - 80}" y="{cy - 106 + i * 48}" width="{w}" height="18" rx="9" fill="#c4c7d0" opacity=".55"/>'
    x = xs[1]
    window = (f'<rect x="{x - 150}" y="{cy - 120}" width="300" height="240" rx="20" fill="#1b1d25" stroke="{accent}" stroke-opacity=".6" stroke-width="5"/>'
              f'<path d="M{x - 150} {cy - 66} H{x + 150}" stroke="{accent}" stroke-opacity=".4" stroke-width="4"/>'
              + "".join(f'<circle cx="{x - 116 + i * 32}" cy="{cy - 93}" r="9" fill="{accent}" opacity="{.9 - i * .25:.2f}"/>' for i in range(3))
              + f'<rect x="{x - 90}" y="{cy - 10}" width="180" height="62" rx="31" fill="{accent}"/>'
              + f'<path d="M{x + 40} {cy + 26} l0 84 l22 -20 l16 36 l18 -8 l-16 -36 l30 -2 Z" fill="#fff" stroke="{BG}" stroke-width="5" stroke-linejoin="round"/>')
    for piece in (sheet, window, shield(xs[2], cy, 230, accent, "#ffffff")):
        p.append(f'<g filter="url(#lift)">{piece}</g>')
    return "".join(p)


# re-runes: a ring of runes around $state
# Elder Futhark letters as strokes on a 0.8 x 2 grid, so that no font is needed
FUTHARK = [
    [[(0, 0), (0, 2)], [(0, 0), (.8, .5), (0, 1), (.8, 2)]],                  # raido, the R
    [[(0, 0), (0, 2)], [(0, .7), (.8, 0)], [(0, 1.25), (.8, .55)]],           # fehu
    [[(0, 2), (0, 0), (.8, .65), (.8, 2)]],                                   # uruz
    [[(0, 0), (0, 2)], [(0, 0), (.8, .55)], [(0, .65), (.8, 1.2)]],           # ansuz
    [[(.75, .35), (.05, 1), (.75, 1.65)]],                                    # kenaz
    [[(.4, 0), (.4, 2)], [(0, .1), (.4, .8), (.8, .1)]],                      # algiz
    [[(.75, 0), (.05, .7), (.75, 1.3), (.05, 2)]],                            # sowilo
    [[(.4, 0), (.4, 2)], [(0, .6), (.4, 0), (.8, .6)]],                       # tiwaz
    [[(0, .25), (0, 1.75), (.8, .25), (.8, 1.75), (0, .25)]],                 # dagaz
    [[(0, 2), (.8, .8), (.4, .15), (0, .8), (.8, 2)]],                        # othala
    [[(0, 2), (0, 0), (.4, .65), (.8, 0), (.8, 2)]],                          # ehwaz
    [[(.4, 0), (.4, 2)], [(0, .65), (.8, 1.3)]],                              # nauthiz
]


def re_runes_art(accent):
    cx, cy = 800, 750
    p = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{accent}" stroke-width="{w}" opacity="{op}"/>'
         for r, w, op in ((640, 8, .85), (440, 5, .6), (400, 2, .35))]
    for i, strokes in enumerate(FUTHARK):
        angle = -90 + i * 360 / len(FUTHARK)
        x, y = pt(cx, cy, 540, angle)
        d = "".join("M" + " L".join(f"{x + (u - .4) * 65:.1f} {y + (v - 1) * 65:.1f}" for u, v in line)
                    for line in strokes)
        p.append(f'<path d="{d}" fill="none" stroke="{accent}" stroke-width="18" stroke-linecap="round" '
                 f'stroke-linejoin="round" transform="rotate({angle + 90:.1f} {x:.1f} {y:.1f})"/>')
        x0, y0 = pt(cx, cy, 440, angle + 15)
        x1, y1 = pt(cx, cy, 640, angle + 15)
        p.append(f'<line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" stroke="{accent}" stroke-width="3" opacity=".3"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="330" fill="{accent}" opacity=".10"/>')
    p.append(f'<text x="{cx}" y="{cy + 62}" text-anchor="middle" font-family="Consolas, monospace" '
             f'font-weight="700" font-size="210" fill="#ffffff">$state</text>')
    return "\n".join(p), (cx, cy)


def kvesto_art(accent):
    """A survey card: questions with radio buttons and checkboxes, and result bars."""
    cx, cy = 800, 800
    p = [f'<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2dd4bf"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    # the card, tilted slightly
    p.append(f'<g transform="rotate(-6 {cx} {cy})">')
    p.append(f'<rect x="300" y="250" width="1000" height="1150" rx="56" fill="#1b1e27" stroke="{accent}" stroke-opacity=".45" stroke-width="6"/>')
    p.append('<rect x="380" y="340" width="520" height="40" rx="20" fill="#c4c7d0" opacity=".85"/>')
    # a single-choice question: the second option is picked
    for i in range(3):
        y = 470 + i * 110
        p.append(f'<circle cx="420" cy="{y}" r="30" fill="none" stroke="#9aa0ad" stroke-width="7"/>')
        if i == 1:
            p.append(f'<circle cx="420" cy="{y}" r="15" fill="{accent}"/>')
        p.append(f'<rect x="480" y="{y - 14}" width="{[420, 520, 340][i]}" height="28" rx="14" fill="#6c707c" opacity=".7"/>')
    # a multiple-choice question: two boxes ticked
    p.append('<rect x="380" y="820" width="440" height="40" rx="20" fill="#c4c7d0" opacity=".85"/>')
    for i in range(2):
        y = 950 + i * 110
        p.append(f'<rect x="390" y="{y - 30}" width="60" height="60" rx="12" fill="{accent}"/>')
        p.append(f'<path d="M403 {y} l15 16 l28 -32" fill="none" stroke="#121318" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>')
        p.append(f'<rect x="480" y="{y - 14}" width="{[480, 380][i]}" height="28" rx="14" fill="#6c707c" opacity=".7"/>')
    p.append('</g>')
    # results: bars rising out of the card
    for i, h in enumerate((260, 420, 330, 560)):
        x = 980 + i * 120
        p.append(f'<rect x="{x}" y="{1240 - h}" width="84" height="{h}" rx="16" fill="url(#bar)" opacity="{0.55 + i * 0.15:.2f}"/>')
    return "\n".join(p), (cx + 300, cy - 200)


def novel_review_shelf(accent, x0=1490, base=660):
    """Books on a shelf, drawn in banner coordinates: most are passed over, three are picked."""
    dim, card = "#6c707c", "#1b1e27"
    p = []
    x = x0
    for w, h, picked in ((86, 380, 0), (70, 450, 0), (96, 340, 1), (74, 420, 0), (90, 470, 0),
                         (80, 360, 1), (100, 430, 0), (72, 395, 0), (88, 455, 1)):
        y = base - h
        if picked:
            p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{accent}" opacity=".92"/>')
            p.append(f'<rect x="{x + 14}" y="{y + 40}" width="{w - 28}" height="10" rx="5" fill="#121318" opacity=".55"/>')
            p.append(f'<rect x="{x + 14}" y="{y + 66}" width="{w - 28}" height="10" rx="5" fill="#121318" opacity=".35"/>')
            cx, cy = x + w / 2, y - 52
            p.append(f'<circle cx="{cx}" cy="{cy}" r="34" fill="{accent}"/>')
            p.append(f'<path d="M{cx - 15} {cy} l11 12 l22 -25" fill="none" stroke="#121318" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{card}" stroke="{dim}" stroke-width="4" opacity=".8"/>')
            p.append(f'<rect x="{x + 16}" y="{y + 40}" width="{w - 32}" height="9" rx="4" fill="{dim}" opacity=".6"/>')
        x += w + 12
    p.append(f'<rect x="{x0 - 20}" y="{base + 6}" width="{x - x0 + 28}" height="14" rx="7" fill="{accent}" opacity=".7"/>')
    return "\n".join(p)


def novel_review_art(accent):
    """The shelf, scaled up and centred for the cover."""
    s = 1.6
    return (f'<g transform="translate({800 - 1916 * s:.0f} {1270 - 660 * s:.0f}) scale({s})">'
            f'{novel_review_shelf(accent)}</g>'), (800, 800)


def novel_review_banner_art(accent):
    return novel_review_shelf(accent)


HINO = "#ff5e3a"


def hinode(accent, light="#ffd9a0"):
    """The sun coming up from behind a mountain: Hino is short for hinode, sunrise.

    Drawn for the banner, in a box about 1150-2400 wide and 110-800 high with the peak at (1810, 330).
    """
    peak = "M1250 1200 L1250 800 C1540 700 1690 480 1770 330 L1846 330 C1930 480 2110 690 2400 770 L2400 1200Z"
    p = [f'<linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{accent}"/></linearGradient>',
         f'<linearGradient id="rock" x1="0" y1="330" x2="0" y2="800" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#3a2226"/>'
         f'<stop offset=".7" stop-color="#1a1a21"/><stop offset="1" stop-color="{BG}"/></linearGradient>',
         f'<clipPath id="peak"><path d="{peak}"/></clipPath>']
    for r, op in ((330, .2), (280, .38)):
        p.append(f'<circle cx="2010" cy="440" r="{r}" fill="none" stroke="{accent}" stroke-width="3" opacity="{op}"/>')
    p.append('<circle cx="2010" cy="440" r="215" fill="url(#sun)"/>')
    p.append(f'<path d="{peak}" fill="url(#rock)" stroke="{accent}" stroke-width="5" stroke-linejoin="round"/>')
    # the snow cap: a block with a jagged lower edge, cut to the outline of the peak
    p.append('<path d="M1700 300 L1900 300 L1900 392 L1872 368 L1846 408 L1818 372 L1792 412 L1764 378 L1736 404 L1700 380Z" '
             f'fill="{light}" opacity=".9" clip-path="url(#peak)"/>')
    p.append('<path d="M1150 1200 L1150 800 C1300 720 1420 700 1540 740 C1660 690 1820 680 1960 745 C2100 700 2260 705 2400 760 L2400 1200Z" '
             f'fill="{BG}" stroke="{accent}" stroke-width="3" stroke-opacity=".45"/>')
    for y, x0, x1, op in ((610, 1300, 1620, .35), (648, 1420, 1700, .22), (598, 2120, 2400, .3)):
        p.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{light}" stroke-width="5" stroke-linecap="round" opacity="{op}"/>')
    return "".join(p)


def hino_art(accent):
    # the banner drawing, half as large again, with the peak in the middle of the cover
    return f'<g transform="translate(800 800) scale(1.5) translate(-1810 -440)">{hinode(accent)}</g>', (1100, 800)


def hino_banner_art(accent):
    return hinode(accent)


TORIOKI = "#e8b083"


# torioki: shelves of parcels, a gap where one was taken off, and that one in front, tied and tagged
def torioki_art(accent):
    p = []
    rows = ((250, .5, ((60, 190, 130), (270, 150, 170), (440, 230, 110), (760, 170, 150), (950, 210, 120), (1180, 140, 180), (1340, 220, 130))),
            (560, .75, ((30, 220, 150), (270, 150, 190), (1150, 180, 170), (1350, 200, 130))))
    for base, op, boxes in rows:
        for x, w, h in boxes:
            p.append(f'<g opacity="{op}"><rect x="{x}" y="{base - h}" width="{w}" height="{h}" rx="6" fill="#1d1e26" stroke="{accent}" stroke-opacity=".45" stroke-width="3"/>'
                     f'<line x1="{x + w / 2}" y1="{base - h}" x2="{x + w / 2}" y2="{base}" stroke="{accent}" stroke-opacity=".3" stroke-width="10"/></g>')
        p.append(f'<rect x="0" y="{base}" width="1600" height="14" fill="{accent}" opacity="{op * .6:.2f}"/>')
    # where the parcel stood
    p.append(f'<rect x="480" y="350" width="610" height="207" rx="10" fill="none" stroke="{accent}" stroke-width="4" stroke-dasharray="16 16" opacity=".55"/>')
    p.append(f'<linearGradient id="paper" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f6d3b3"/><stop offset="1" stop-color="{accent}"/></linearGradient>')
    x, y, w, h = 440, 760, 720, 520
    cx, cy = x + w / 2, y + h / 2
    p.append(f'<ellipse cx="{cx}" cy="{y + h + 6}" rx="430" ry="34" fill="#000" opacity=".5"/>')
    p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#paper)"/>')
    p.append(f'<path d="M{x} {y + 92} H{x + w}" stroke="#8a5a34" stroke-width="3" opacity=".45"/>')
    p.append(f'<path d="M{cx} {y} V{y + h} M{x} {cy} H{x + w}" stroke="#b8323a" stroke-width="20"/>')
    p.append(f'<path d="M{cx} {cy} C{cx - 190} {cy - 170} {cx - 230} {cy + 20} {cx} {cy} C{cx + 190} {cy - 170} {cx + 230} {cy + 20} {cx} {cy}" fill="none" stroke="#d8434c" stroke-width="20" stroke-linejoin="round"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="26" fill="#d8434c"/>')
    # the tag that says it is held
    p.append(f'<path d="M{cx + 14} {cy + 16} L{cx + 118} {cy + 62}" stroke="#d8434c" stroke-width="6"/>')
    p.append(f'<g transform="translate({cx + 118} {cy + 40}) rotate(7)"><path d="M26 0 H230 V170 H26 L0 144 V26Z" fill="#fffaf3"/><circle cx="26" cy="32" r="9" fill="#b8323a"/>'
             f'<text x="126" y="78" text-anchor="middle" font-family="Yu Gothic, Meiryo, sans-serif" font-weight="700" font-size="50" fill="#3a2a20">取り</text>'
             f'<text x="126" y="138" text-anchor="middle" font-family="Yu Gothic, Meiryo, sans-serif" font-weight="700" font-size="50" fill="#3a2a20">置き</text></g>')
    return "".join(p), (800, 960)


def torioki_banner_art(accent):
    """Four calls in an editor, each marked with what it does: a read from the network, the same read from
    the cache, a write that drops it, and the read asked again. The code is set in Cascadia Code."""
    x, y, w, h = 1290, 130, 1040, 520
    mono = "Cascadia Code, Consolas, monospace"
    grey, light, white, red, panel = "#8d92a1", "#e6e7ea", "#fff", "#d8434c", "#17181e"

    def read(name):
        return (("const ", grey), (name, light), (" = ", grey), ("await ", grey), ("api", white), ("(", light), ("'/users'", accent), (")", light))

    # the code of a row, its mark, and the colour of the mark: None is the row that the cache answers
    rows = ((read("users"), "network", accent),
            (read("again"), "cache", None),
            ((("await ", grey), ("api", white), (".", light), ("post", white), ("(", light), ("'/users'", accent), (", ada)", light)), "drops /users", red),
            (read("fresh"), "network", accent))
    p = ['<linearGradient id="held" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fffaf3"/><stop offset="1" stop-color="#f3dcc4"/></linearGradient>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{panel}" stroke="{accent}" stroke-opacity=".35" stroke-width="3" filter="url(#lift)"/>',
         f'<line x1="{x}" y1="{y + 62}" x2="{x + w}" y2="{y + 62}" stroke="{accent}" stroke-opacity=".25" stroke-width="3"/>']
    for i, op in enumerate((.55, .38, .25)):
        p.append(f'<circle cx="{x + 38 + i * 30}" cy="{y + 31}" r="9" fill="{accent}" opacity="{op}"/>')
    p.append(f'<g font-family="{mono}"><text x="{x + 140}" y="{y + 40}" font-size="24" fill="{grey}">users.ts</text>'
             f'<text x="{x + w - 30}" y="{y + 40}" text-anchor="end" font-size="24" fill="#b89a84">cache: {{ staleTime: 60_000 }}</text>')
    for i, (tokens, mark, colour) in enumerate(rows):
        by = y + 145 + i * 95
        if colour is None:
            p.append(f'<rect x="{x + 2}" y="{by - 58}" width="{w - 4}" height="94" fill="{accent}" opacity=".13"/>'
                     f'<rect x="{x + 2}" y="{by - 58}" width="7" height="94" fill="{accent}"/>')
        spans = "".join(f'<tspan fill="{fill}">{text}</tspan>' for text, fill in tokens)
        p.append(f'<text x="{x + 50}" y="{by}" font-size="32" xml:space="preserve">{spans}</text>')
        # the mark, at the right end of the row: .586 em is the advance of the font
        mw = len(mark) * 26 * .586 + 44
        mx = x + w - 40 - mw
        box = 'fill="url(#held)"' if colour is None else f'fill="{panel}" stroke="{colour}" stroke-width="3" stroke-opacity=".8"'
        ink = "#3a2a20" if colour is None else "#f08a90" if colour == red else colour
        p.append(f'<rect x="{mx:.0f}" y="{by - 37}" width="{mw:.0f}" height="52" rx="26" {box}/>'
                 f'<text x="{mx + mw / 2:.0f}" y="{by - 2}" text-anchor="middle" font-size="26" font-weight="{700 if colour is None else 400}" fill="{ink}">{mark}</text>')
    p.append('</g>')
    return "".join(p)


BANNER_CODE =["nav.menu > ul {", "  li > a href=/ 'Home'", "  li > a href=/shop 'Shop'", "}",
               "if users.length == 0 {", "  p.muted 'No users yet'", "} else {", "  ul {",
               "    each users as user (user.id) {", "      li > a '{user.name}'", "    }", "  }", "}"]


def code_backdrop():
    """Faint BraceML code across the whole banner."""
    p = []
    for col, x in enumerate((90, 900, 1710)):
        for i, line in enumerate(BANNER_CODE[col * 4:] + BANNER_CODE[:col * 4]):
            p.append(f'<text x="{x}" y="{80 + i * 58}" font-family="Consolas, monospace" font-size="36" fill="#9aa0ad" opacity=".1" xml:space="preserve">{line.replace(">", "&gt;")}</text>')
    return "".join(p)


def braces_banner_art(accent, light, centre="dot", cx=1720, cy=400):
    """Nested braces for a banner, with a dot, a shopping bag or a database at the centre."""
    p = [f'<linearGradient id="brace" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
    for k in range(6):
        size = (1500 - k * 210) * 0.58
        half = (620 - k * 95) * 0.6
        op = 0.18 + 0.82 * (k + 1) / 6
        fill = "url(#brace)" if k >= 3 else accent
        for ch, x in (("{", cx - half), ("}", cx + half)):
            p.append(f'<text x="{x:.0f}" y="{cy}" text-anchor="middle" dominant-baseline="central" font-family="S3" font-size="{size:.0f}" fill="{fill}" opacity="{op:.2f}">{ch}</text>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="80" fill="{accent}" opacity=".16"/>')
    if centre == "bag":
        p.append(f'<path d="M{cx - 30} {cy - 14} a30 30 0 0 1 60 0" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/>'
                 f'<rect x="{cx - 44}" y="{cy - 16}" width="88" height="72" rx="10" fill="{accent}"/>'
                 f'<circle cx="{cx - 18}" cy="{cy + 4}" r="6" fill="#fff"/><circle cx="{cx + 18}" cy="{cy + 4}" r="6" fill="#fff"/>')
    elif centre == "db":
        p.append(database(cx, cy, 90, 104, accent, "#ffffff"))
    elif centre == "lock":
        p.append(padlock(cx, cy + 6, 90, accent, "#ffffff"))
    else:
        p.append(f'<circle cx="{cx}" cy="{cy}" r="24" fill="{accent}"/><circle cx="{cx}" cy="{cy}" r="8" fill="#fff"/>')
    return code_backdrop() + "".join(p)


def covers_fan_art(names, height, span, cx=1760, cy=400):
    """The given covers fanned out, each overlapping the one to its left so every title shows."""
    w = height * 2 / 3
    n = len(names)
    mid = (n - 1) / 2
    items = []
    for i, name in enumerate(names):
        off = (i - mid) / mid if n > 1 else 0
        x = cx + off * span / 2
        y = cy + 26 * abs(off)
        href = (HERE / "full" / f"{name}.png").as_uri()
        items.append((abs(off), f'<g transform="translate({x:.0f} {y:.0f}) rotate({off * 9:.1f})"><image href="{href}" x="{-w / 2:.0f}" y="{-height / 2:.0f}" width="{w:.0f}" height="{height}" filter="url(#lift)"/></g>'))
    return "".join(svg for _, svg in items)


CLAUDE_PLUGINS = "#3fd0e8"


# claude-plugins: a chat with the block of the Usage plugin over it
def claude_plugins_window(accent):
    """A 1040x608 window: a conversation, the message box with the usage line under it, and the block."""
    mono = "Cascadia Code, Consolas, monospace"
    p = [f'<g filter="url(#lift)"><rect width="1040" height="608" rx="24" fill="#17181e" stroke="{accent}" stroke-opacity=".5" stroke-width="3"/></g>']
    for i, (w, op) in enumerate([(430, .34), (360, .3), (400, .26), (250, .22), (0, 0), (410, .3), (300, .26), (370, .22)]):
        if w:
            p.append(f'<rect x="50" y="{56 + i * 46}" width="{w}" height="16" rx="8" fill="#9aa0ad" opacity="{op}"/>')
    p.append(f'<rect x="40" y="466" width="960" height="76" rx="24" fill="#24262e" stroke="#4a4e5c" stroke-width="2"/>'
             f'<path d="M74 504h28M88 490v28" stroke="#c4c7d0" stroke-width="4" stroke-linecap="round"/><rect x="126" y="486" width="3" height="36" fill="{accent}"/>'
             f'<text x="996" y="580" text-anchor="end" font-family="{mono}" font-size="23" fill="#9aa0ad">Usage 5h 35% · 7d 90% · Fable 55%</text>')
    x, y, w = 530, 50, 470
    p.append(f'<g filter="url(#lift)"><rect x="{x}" y="{y}" width="{w}" height="390" rx="22" fill="{BG}" stroke="{accent}" stroke-width="4"/></g>'
             f'<path d="M{x} {y + 66}V{y + 22}a22 22 0 0 1 22-22H{x + w - 22}a22 22 0 0 1 22 22V{y + 66}z" fill="{accent}"/>')
    p += [f'<circle cx="{x + 30 + i % 2 * 14}" cy="{y + 22 + i // 2 * 13}" r="4" fill="{BG}"/>' for i in range(6)]
    p.append(f'<text x="{x + 68}" y="{y + 45}" font-family="{mono}" font-size="32" font-weight="700" fill="{BG}">Usage</text>'
             f'<path d="M{x + 372} {y + 28}l10 12 10-12zM{x + 424} {y + 26}l16 16m0-16l-16 16" stroke="{BG}" stroke-width="4" fill="{BG}" stroke-linecap="round"/>')
    for i, (name, percent, colour) in enumerate([("5-hour", 35, "#4fd06a"), ("Weekly", 90, "#ff8a86"), ("Fable", 55, "#4fd06a")]):
        ty = y + 124 + i * 96
        p.append(f'<g font-family="{mono}" font-size="29" fill="#e6e7ea"><text x="{x + 30}" y="{ty}">{name}</text><text x="{x + w - 30}" y="{ty}" text-anchor="end">{percent}%</text></g>'
                 f'<rect x="{x + 30}" y="{ty + 18}" width="{w - 60}" height="14" rx="7" fill="{DIM}"/><rect x="{x + 30}" y="{ty + 18}" width="{(w - 60) * percent / 100:.0f}" height="14" rx="7" fill="{colour}"/>')
    return "".join(p)


def claude_plugins_art(accent):
    lift = '<filter id="lift" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#000" flood-opacity=".6"/></filter>'
    return f'{lift}<g transform="translate(140 380) scale(1.27)">{claude_plugins_window(accent)}</g>', (800, 760)


def claude_plugins_banner_art(accent):
    return f'<g transform="translate(1290 96)">{claude_plugins_window(accent)}</g>'


def banner(accent, art, label, title, line2, title_size=250, note="", glow_x=1720):
    """A 2400x800 README banner in the cover style: text on the left, art on the right."""
    w, h = 2400, 800
    note_svg = f'<text x="150" y="740" font-size="30" fill="#6c707c">{note}</text>' if note else ""
    return head() + f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">
<defs>
  <radialGradient id="glow" cx="{glow_x}" cy="400" r="1100" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{accent}" stop-opacity=".45"/>
    <stop offset=".4" stop-color="{accent}" stop-opacity=".1"/>
    <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="shade" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{BG}" stop-opacity=".85"/><stop offset=".45" stop-color="{BG}" stop-opacity=".5"/><stop offset=".6" stop-color="{BG}" stop-opacity="0"/>
  </linearGradient>
  <filter id="lift" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#000" flood-opacity=".6"/></filter>
</defs>
<rect width="{w}" height="{h}" fill="{BG}"/>
<rect width="{w}" height="{h}" fill="url(#glow)"/>
{art}
<rect width="{w}" height="{h}" fill="url(#shade)" opacity="{0 if "image" in art else 1}"/>
<g font-family="S3">
  <text x="150" y="255" font-size="44" font-weight="700" letter-spacing="10" fill="{accent}">{label}</text>
  <text x="138" y="470" font-size="{title_size}" font-weight="700" fill="#fff" letter-spacing="-5">{title}</text>
  <text x="145" y="605" font-size="120" fill="#fff" letter-spacing="-2">{line2}</text>
  <rect x="150" y="650" width="200" height="11" fill="{accent}"/>
  {note_svg}
</g>
</svg>"""


def banners():
    """README banners for the repos on the site; each is copied into its repo by hand."""
    books = ["svelte-5-in-depth", "sveltekit-3-in-depth", "astro-7-in-depth", "python-in-depth", "python-ai-ml-in-depth", "sveltekit-interview-prep", "living-well-with-type-2-diabetes"]
    return {
        "braceml-banner": banner("#3ddc97", braces_banner_art("#3ddc97", "#b8f5dc"),
                                 "A BRACE-BASED TEMPLATE LANGUAGE", "BraceML", "No closing tags"),
        "brace-cms-banner": banner(BRACE_CMS, braces_banner_art(BRACE_CMS, "#c9dcff", centre="db", cx=1880),
                                   "A SMALL HEADLESS CMS", "brace-cms", "One process, one file", title_size=220, glow_x=1880),
        "brace-auth-banner": banner(BRACE_AUTH, braces_banner_art(BRACE_AUTH, "#ffd0dd", centre="lock", cx=1880),
                                    "SIGN-IN FOR HONO APPS", "brace-auth", "Sign-in, kept small", title_size=220, glow_x=1880),
        "brace-store-banner": banner("#f5b942", braces_banner_art("#f5b942", "#ffe7b0", centre="bag", cx=1880),
                                     "A SVELTEKIT STORE · BRACEML VS HTML", "brace-store", "One store, two templates", title_size=220, glow_x=1880),
        "novel-review-banner": banner(NOVEL_REVIEW, novel_review_banner_art(NOVEL_REVIEW),
                                      "WEB NOVELS · AI REVIEW · EPUB", "novel-review", "Read the good ones", title_size=220, glow_x=1880),
        "qa-gard-banner": banner(QA_GARD, qa_gard_banner_art(QA_GARD),
                                 "AGENTIC QA FOR WEB APPS", "qa-gard", "Describe it, run it", title_size=220, glow_x=1880),
        "hino-banner": banner(HINO, hino_banner_art(HINO),
                              "CONTROLLERS · DI · JOBS", "Hino", "Structure for Hono", glow_x=2010),
        "torioki-banner": banner(TORIOKI, torioki_banner_art(TORIOKI),
                                 "FETCH WITH A CACHE INSIDE", "torioki", "Taken once, then held", glow_x=1810),
        "claude-plugins-banner": banner(CLAUDE_PLUGINS, claude_plugins_banner_art(CLAUDE_PLUGINS),
                                        "PLUGINS FOR CLAUDE CODE", "claude-plugins", "Small, where you work", title_size=168, glow_x=1810),
        "compiled-books-banner": banner("#ff6a3d", covers_fan_art(books, 400, 940, cx=1870),
                                        "TECHNICAL BOOKS · EPUB", "Compiled Books", "Svelte, Astro, Python", title_size=165, glow_x=1860),
        "ccdv-f-handbook-banner": banner(CCDV, covers_fan_art(["ccdv-f-vol1", "ccdv-f-vol2", "ccdv-f-vol3"], 600, 640),
                                         "THREE VOLUMES · 1,007 QUESTIONS", "CCDV-F", "Study Handbook", note=NOTE, glow_x=1760),
    }

NOTE = "Not affiliated with or endorsed by Anthropic."
BRACE_CMS = "#5b9dff"
BRACE_AUTH = "#ff5c8a"
NOVEL_REVIEW = "#facc15"
CCDV = "#7c8cff"
QA_GARD = "#a78bfa"


def build(only=()):
    specs = [
        ("svelte-5-in-depth", svelte_art, "#ff3e00", "A SENIOR ENGINEER'S GUIDE", "Svelte 5", "in Depth", "Runes, the compiler and reactivity internals", {}),
        ("sveltekit-3-in-depth", sveltekit_art, "#ff9a1f", "A SENIOR ENGINEER'S GUIDE", "SvelteKit 3", "in Depth", "Routing, data, remote functions and deployment", {}),
        ("astro-7-in-depth", astro_art, "#b45cff", "A SENIOR ENGINEER'S GUIDE", "Astro 7", "in Depth", "Islands, content and the server with Svelte 5", {}),
        ("python-in-depth", indent_art, "#ffd43b", "A SENIOR ENGINEER'S GUIDE", "Python 3.15", "in Depth", "Scripting, automation and web backends", {}),
        ("python-ai-ml-in-depth", descent_art, "#f472b6", "NUMPY TO AGENTS", "Python for", "AI and ML in Depth", "scikit-learn, PyTorch and the Claude API", {"size2": 150}),
        ("sveltekit-interview-prep", prep_art, "#3d9bff", "NINE DAYS · TWO HOURS A DAY", "SvelteKit", "Interview Prep", "Svelte 5, SvelteKit 3 and testing", {}),
        ("living-well-with-type-2-diabetes", diabetes_art, "#2bc4a6", "A PRACTICAL GUIDE", "Living Well", "with Type 2 Diabetes", "The things that matter most", {"size2": 140}),
        ("ccdv-f-vol1", lambda a: ccdv_art(a, 1), CCDV, "STUDY HANDBOOK · VOLUME I", "CCDV-F", "A Study Handbook", "Claude Certified Developer – Foundations", {"note": NOTE, "size2": 130}),
        ("ccdv-f-vol2", lambda a: ccdv_art(a, 2), CCDV, "STUDY HANDBOOK · VOLUME II", "CCDV-F", "Depth in the Heavy Domains", "Claude Certified Developer – Foundations", {"note": NOTE, "size2": 112}),
        ("ccdv-f-vol3", lambda a: ccdv_art(a, 3), CCDV, "STUDY HANDBOOK · VOLUME III", "CCDV-F", "Twelve Advanced Mock Exams", "Claude Certified Developer – Foundations", {"note": NOTE, "size2": 112}),
        ("engineering-with-models-and-agents", dev_listening_art, "#f5a524", "DEVELOPER HANDBOOK · FOR LISTENING", "Models &amp; Agents", "A Developer's Listening Handbook", "Engineering with models, agents and tools", {"note": "Independent handbook. Not affiliated with any AI provider.", "size1": 176, "size2": 96}),
        ("braceml", braceml_art, "#3ddc97", "A BRACE-BASED TEMPLATE LANGUAGE", "BraceML", "No closing tags", "Compiles to HTML, Svelte 5 and React", {"size2": 150}),
        ("brace-cms", brace_cms_art, BRACE_CMS, "A SMALL HEADLESS CMS", "brace-cms", "One process, one file", "A TypeScript model, a REST API and an admin", {"size2": 150}),
        ("brace-auth", brace_auth_art, BRACE_AUTH, "SIGN-IN FOR HONO APPS", "brace-auth", "Sign-in, kept small", "Passwords, two-factor, passkeys and providers", {"size2": 150}),
        ("qa-gard", qa_gard_art, QA_GARD, "AGENTIC QA FOR WEB APPS", "qa-gard", "Flows in plain words", "Steps a model does, checks that decide", {"size2": 150}),
        ("kvesto", kvesto_art, "#38bdf8", "OPEN SOURCE SURVEYS", "Kvesto", "Surveys from JSON", "Render anywhere. Editor and dashboard included.", {"size2": 150}),
        ("novel-review", novel_review_art, NOVEL_REVIEW, "FIND, REVIEW, DOWNLOAD", "novel-review", "Reviewed before it is read", "Web novels as EPUB, checked by AI first", {"size1": 168, "size2": 130}),
        ("hino", hino_art, HINO, "AN APPLICATION LAYER FOR HONO", "Hino", "Structure for Hono", "Controllers, dependency injection and jobs", {"size2": 150}),
        ("torioki", torioki_art, TORIOKI, "FETCH WITH A CACHE INSIDE", "torioki", "Taken once, then held", "Parsed answers, no keys, reactive in Svelte", {"size2": 150}),
        ("claude-plugins", claude_plugins_art, CLAUDE_PLUGINS, "PLUGINS FOR CLAUDE CODE", "claude-plugins", "Small, where you work", "Plan usage above the message box", {"size1": 190, "size2": 130}),
        ("re-runes", re_runes_art, "#a3e635", "SVELTE 5 RUNES FOR REACT", "re-runes", "State is a variable", "$state, $derived and $effect in React", {"size2": 150}),
    ]
    full = HERE / "full"
    full.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, art_fn, accent, label, l1, l2, sub, extra in specs:
            if only and name not in only:
                continue
            art, glow = art_fn(accent)
            page = Path(tmp) / f"{name}.html"
            page.write_text(cover(art, accent, glow, label, l1, l2, sub, **extra), encoding="utf-8")
            # Headless Chrome has a minimum window width, so a 300px window would crop the
            # cover; the small one is rendered at 600x900 and scaled down by half instead.
            for out, size, scale in ((HERE / f"{name}.png", "600,900", "0.5"), (full / f"{name}.png", "1600,2400", "1")):
                subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                                "--allow-file-access-from-files", f"--force-device-scale-factor={scale}",
                                f"--window-size={size}", "--virtual-time-budget=3000",
                                f"--screenshot={out}", page.as_uri()],
                               check=True, capture_output=True)
            print(name)
        # README banners for the repos on the site: copy each to its repo
        for name, html in banners().items():
            if only and name not in only:
                continue
            page = Path(tmp) / f"{name}.html"
            page.write_text(html, encoding="utf-8")
            subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--allow-file-access-from-files", "--force-device-scale-factor=1",
                            "--window-size=2400,800", "--virtual-time-budget=3000",
                            f"--screenshot={full / f'{name}.png'}", page.as_uri()],
                           check=True, capture_output=True)
            print(name)


if __name__ == "__main__":
    import sys
    build(sys.argv[1:])
