"""Cover options for the two Python books, in the style of make_covers.py.

    python covers/python_options.py <output folder>

Writes one 600x900 PNG per option and a contact sheet, options.png.
"""
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from make_covers import BG, CHROME, DIM, arc, cover, head, pt

BLUE, YELLOW = "#4b9fe0", "#ffd43b"
CYAN, PINK, VIOLET = "#22d3ee", "#f472b6", "#a78bfa"
MONO = 'font-family="Consolas, monospace"'


# Python A: indentation as structure; one block is running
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
            p.append(f'<rect x="{x}" y="{y}" width="{width * .3:.0f}" height="46" rx="23" fill="{BLUE}" opacity=".75"/>')
    p.append(f'<text x="1180" y="520" {MONO} font-size="230" font-weight="700" fill="{accent}" opacity=".9">:</text>')
    return "\n".join(p), (760, 640)


# Python B: two strands, blue and yellow, wound around each other
def strands_art(accent):
    p = []
    for k in range(9):
        for colour, phase in ((BLUE, 0), (accent, math.pi)):
            pts = []
            for s in range(0, 121):
                y = 60 + s * 14.5
                x = 800 + (300 - k * 14) * math.sin(phase + s / 120 * math.tau * 1.6) + (k - 4) * 34
                pts.append(f"{x:.0f},{y:.0f}")
            p.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{colour}" stroke-width="{9 - k * .6:.1f}" stroke-linecap="round" opacity="{.95 - k * .09:.2f}"/>')
    for x, y, colour in ((592, 300, BLUE), (1010, 1140, accent)):
        p.append(f'<circle cx="{x}" cy="{y}" r="30" fill="{BG}" stroke="{colour}" stroke-width="10"/>')
    return "\n".join(p), (800, 760)


# Python C: the event loop, with the prompt at its centre
def loop_art(accent):
    rnd = random.Random(15)
    cx, cy = 800, 800
    p = []
    for r in range(700, 1500, 110):
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{BLUE}" stroke-width="1.5" opacity="{max(.06, .3 - (r - 700) / 3200):.2f}"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="560" fill="none" stroke="{DIM}" stroke-width="56"/>')
    a = -90
    for i in range(7):
        span = rnd.uniform(24, 58)
        colour = accent if i in (1, 4) else BLUE
        p.append(f'<path d="{arc(cx, cy, 560, a, a + span)}" fill="none" stroke="{colour}" stroke-width="56" stroke-linecap="round" opacity="{.95 if colour == accent else .7}"/>')
        a += span + rnd.uniform(8, 20)
    for r, n in ((410, 3), (700, 4)):
        for i in range(n):
            a0 = rnd.uniform(0, 360)
            p.append(f'<path d="{arc(cx, cy, r, a0, a0 + rnd.uniform(30, 80))}" fill="none" stroke="{BLUE}" stroke-width="10" stroke-linecap="round" opacity=".55"/>')
    x, y = pt(cx, cy, 560, -52)
    p.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="74" fill="{accent}" opacity=".2"/><circle cx="{x:.0f}" cy="{y:.0f}" r="40" fill="#fff"/>')
    p.append(f'<text x="{cx}" y="{cy + 70}" text-anchor="middle" {MONO} font-size="230" font-weight="700" fill="{accent}">&gt;&gt;&gt;</text>')
    return "\n".join(p), (cx, cy)


# ML A: a small network with one path lit
def network_art(accent):
    sizes = [4, 7, 7, 5, 2]
    lit = [1, 4, 2, 3, 0]
    pos = {}
    for li, n in enumerate(sizes):
        y = 250 + li * 330
        for i in range(n):
            pos[(li, i)] = (800 + (i - (n - 1) / 2) * (1240 / max(sizes)) * 1.15, y)
    p = []
    for li in range(len(sizes) - 1):
        for i in range(sizes[li]):
            for j in range(sizes[li + 1]):
                (x0, y0), (x1, y1) = pos[(li, i)], pos[(li + 1, j)]
                on = lit[li] == i and lit[li + 1] == j
                if on:
                    p.append(f'<line x1="{x0:.0f}" y1="{y0}" x2="{x1:.0f}" y2="{y1}" stroke="{accent}" stroke-width="30" opacity=".18"/>')
                p.append(f'<line x1="{x0:.0f}" y1="{y0}" x2="{x1:.0f}" y2="{y1}" stroke="{accent if on else DIM}" stroke-width="{10 if on else 2}" opacity="{1 if on else .7}"/>')
    for (li, i), (x, y) in pos.items():
        on = lit[li] == i
        p.append(f'<circle cx="{x:.0f}" cy="{y}" r="{40 if on else 28}" fill="{"#fff" if on else BG}" stroke="{accent if on else "#5a5e6b"}" stroke-width="{12 if on else 5}"/>')
        if on:
            p.append(f'<circle cx="{x:.0f}" cy="{y}" r="84" fill="none" stroke="{accent}" stroke-width="2" opacity=".4"/>')
    return "\n".join(p), pos[(2, 2)]


# ML B: gradient descent down the contours of a loss surface
def descent_art(accent):
    cx, cy = 980, 980
    p = [f'<linearGradient id="hill" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{accent}"/></linearGradient>']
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


# ML C: an attention map over a row of tokens
def attention_art(accent):
    rnd = random.Random(20)
    n, cell, gap = 9, 118, 18
    x0, y0 = 330, 420
    p = []
    widths = [rnd.choice((70, 96, 118)) for _ in range(n)]
    for i in range(n):
        c = x0 + i * (cell + gap)
        p.append(f'<rect x="{c + (cell - widths[i]) / 2:.0f}" y="{y0 - 110}" width="{widths[i]}" height="40" rx="20" fill="#c4c7d0" opacity=".8"/>')
        r = y0 + i * (cell + gap)
        p.append(f'<rect x="{x0 - 60 - widths[i]}" y="{r + 39}" width="{widths[i]}" height="40" rx="20" fill="#c4c7d0" opacity=".8"/>')
    for row in range(n):
        for col in range(n):
            w = math.exp(-((row - col) ** 2) / 2.2) * .8 + rnd.uniform(0, .25)
            if (row, col) in ((6, 1), (7, 1), (2, 7)):
                w = .95
            w = min(1, w)
            x, y = x0 + col * (cell + gap), y0 + row * (cell + gap)
            p.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="22" fill="#1b1e27"/>')
            p.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="22" fill="{accent}" opacity="{w:.2f}"/>')
    x, y = x0 + 1 * (cell + gap), y0 + 6 * (cell + gap)
    p.append(f'<rect x="{x - 12}" y="{y - 12}" width="{cell + 24}" height="{2 * cell + gap + 24}" rx="30" fill="none" stroke="#fff" stroke-width="6"/>')
    return "\n".join(p), (x0 + 4.5 * (cell + gap), y0 + 4.5 * (cell + gap))


PY = ("A SENIOR ENGINEER'S GUIDE", "Python 3.15", "in Depth", "Scripting, automation and web backends")
ML = ("NUMPY TO AGENTS", "Python for", "AI and ML in Depth", "scikit-learn, PyTorch and the Claude API")
OPTIONS = [
    ("python-a-indentation", indent_art, YELLOW, PY, {}),
    ("python-b-strands", strands_art, YELLOW, PY, {}),
    ("python-c-event-loop", loop_art, YELLOW, PY, {}),
    ("ml-a-network", network_art, CYAN, ML, {"size2": 150}),
    ("ml-b-descent", descent_art, PINK, ML, {"size2": 150}),
    ("ml-c-attention", attention_art, VIOLET, ML, {"size2": 150}),
]


def shot(page, out, size, scale="0.5"):
    subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--allow-file-access-from-files", f"--force-device-scale-factor={scale}",
                    f"--window-size={size}", "--virtual-time-budget=3000",
                    f"--screenshot={out}", page.as_uri()], check=True, capture_output=True)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cells = []
        for name, art_fn, accent, (label, l1, l2, sub), extra in OPTIONS:
            art, glow = art_fn(accent)
            page = Path(tmp) / f"{name}.html"
            page.write_text(cover(art, accent, glow, label, l1, l2, sub, **extra), encoding="utf-8")
            shot(page, out / f"{name}.png", "1200,1800")
            cells.append(f'<figure><img src="{(out / f"{name}.png").as_uri()}"><figcaption>{name}</figcaption></figure>')
            print(name)
        sheet = Path(tmp) / "sheet.html"
        sheet.write_text(head() + """<style>
body { display: grid; grid-template-columns: repeat(3, 1fr); gap: 40px; padding: 40px; box-sizing: border-box; height: auto; }
figure { margin: 0; } img { width: 100%; display: block; border: 2px solid #2a2f3c; }
figcaption { font: 700 34px S3; color: #c4c7d0; padding: 16px 0 0; }
</style>""" + "".join(cells), encoding="utf-8")
        shot(sheet, out / "options.png", "2000,2200", "1")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
