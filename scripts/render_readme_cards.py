#!/usr/bin/env python3
"""
Render the eminWLP GitHub profile README cards as self-contained animated SVGs into cards/.

Aesthetic: Monochrome Architectural Grid & Brushed Titanium
- Deep matte obsidian (#0F1012) with 24px hairline architectural grid
- Carbon (#131418), Brushed Titanium (#1C1E24), and Stark Ivory (#EFEFF1) surfaces
- Typography: Instrument Serif, Geist, Geist Mono (subsetted WOFFs embedded as data URIs)
- Sandboxed <img> compatible: inline CSS @keyframes, SMIL <animateTransform>, no JS/external fetches
"""
import base64
import datetime
import json
import os
import re
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")
EMBLEM = os.path.join(ROOT, "assets", "emblem.jpg")

# ---- Design Tokens -----------------------------------------------------------
BG = "#0F1012"
CARD = "#131418"
TITANIUM = "#1B1D23"
GRID_LINE = "#1B1D23"
BORDER = "#282B33"
BORDER_BRIGHT = "#3B404D"
RULE = "#252830"

INK = "#F4F5F7"
INK_SOFT = "#B4B9C5"
MUTED = "#737988"

IVORY = "#EFEFF1"
IVORY_BORDER = "#D1D3DA"
CARBON_INK = "#111215"
CARBON_SOFT = "#3A3D46"

# Monochrome contribution ramp (level 0..5)
MONO_SCALE = ["#1A1C22", "#3A3F4B", "#5E6575", "#8D94A5", "#C5CAD6", "#FFFFFF"]

W = 880
GAP = 12
BOTTOM = 12

SERIF = "'Instrument Serif', Georgia, serif"
SANS = "Geist, system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "serif": ("Instrument Serif", "normal", 400, "serif-400.woff"),
    "serif-i": ("Instrument Serif", "italic", 400, "serif-italic.woff"),
    "sans": ("Geist", "normal", 400, "geist-400.woff"),
    "sans-b": ("Geist", "normal", 600, "geist-600.woff"),
    "mono": ("Geist Mono", "normal", 400, "geistmono-400.woff"),
}

BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .9s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
.live{animation:pulse 1.8s ease-in-out infinite}
.n{transform-box:fill-box;animation:nudge 1.8s ease-in-out infinite}
.nu{transform-box:fill-box;animation:nudgeup 1.8s ease-in-out infinite}
.orb{transform-box:fill-box;transform-origin:center;animation:spin 48s linear infinite}
@keyframes tilein{0%{opacity:0;transform:translateY(90px) scale(.6) rotate(-7deg)}55%{opacity:1;transform:translateY(-10px) scale(1.04) rotate(1.6deg)}75%{transform:translateY(3px) scale(.985) rotate(-.6deg)}90%{transform:translateY(-1px) scale(1.008) rotate(.15deg)}100%{opacity:1;transform:none}}
@keyframes slidein{from{opacity:0;transform:translateX(-26px)}to{opacity:1;transform:none}}
@keyframes arrowin{0%{opacity:0;transform:translateX(-30px)}60%{opacity:1;transform:translateX(6px)}100%{opacity:1;transform:none}}
@keyframes roll{from{transform:translateY(60px)}to{transform:none}}
@keyframes sheen{0%{transform:translateX(-260px) skewX(-20deg)}22%,100%{transform:translateX(460px) skewX(-20deg)}}
@keyframes ring{0%{opacity:.65;transform:scale(.2)}100%{opacity:0;transform:scale(2.4)}}
.ti{opacity:0;transform-box:fill-box;transform-origin:50% 60%;animation:tilein 1.05s cubic-bezier(.2,.8,.2,1) both}
.sl{opacity:0;transform-box:fill-box;animation:slidein .6s cubic-bezier(.2,.7,.2,1) both}
.ai{opacity:0;transform-box:fill-box;animation:arrowin .7s cubic-bezier(.2,.7,.2,1) both}
.ro{transform-box:fill-box;animation:roll .8s cubic-bezier(.15,.8,.2,1) both}
.sh{animation:sheen 5.5s ease-in-out infinite}
.rg{opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1s ease-out both}
@media (prefers-reduced-motion: reduce){.r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro,.rg,.orb{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}}
"""


def font_face(keys):
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        with open(os.path.join(FONTS, fn), "rb") as fp:
            b64 = base64.b64encode(fp.read()).decode()
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{b64}) format('woff')}}"
        )
    return "".join(out)


def svg(w, h, body, fonts, label, extra_css="", left=0, right=0, bottom=BOTTOM):
    """Wrap card body in a transparent padded canvas so rows align cleanly."""
    if left:
        body = f'<g transform="translate({left:.3f} 0)">{body}</g>'
    w, h = w + left + right, h + bottom
    css = font_face(fonts) + BASE_CSS + extra_css
    if os.environ.get("STATIC"):
        css += ".r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro,.orb{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}" height="{h}" viewBox="0 0 {w:.3f} {h}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{css}</style>{body}</svg>"
    )


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content) // 1024} KB)")


def d(s):
    return f'style="animation-delay:{s:.2f}s"'


def wrap(text, n):
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > n:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line] if line else lines


def text_lines(x, y, lines, lh, attrs):
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" {attrs}>{escape(l)}</text>' for i, l in enumerate(lines)
    )


def grid_defs(pid, w, h, line_color=GRID_LINE, bg=BG, border=BORDER):
    return (
        f'<pattern id="{pid}" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<path d="M 24 0 L 0 0 0 24" fill="none" stroke="{line_color}" stroke-width="0.8"/>'
        f"</pattern>"
        f'<clipPath id="{pid}-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>'
    )


def card_surface(pid, w, h, bg=BG, border=BORDER):
    return (
        f'<g clip-path="url(#{pid}-clip)">'
        f'<rect width="{w}" height="{h}" fill="{bg}"/>'
        f'<rect width="{w}" height="{h}" fill="url(#{pid})" opacity="0.9"/>'
        f"</g>"
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="none" stroke="{border}" stroke-width="1"/>'
    )


# ---- 1 · Hero Card -----------------------------------------------------------
def hero():
    h = 420
    with open(EMBLEM, "rb") as fp:
        emblem_b64 = base64.b64encode(fp.read()).decode()

    cx, cy, r = 682, 210, 134
    img_size = r * 2
    img_x, img_y = cx - r, cy - r

    body = f"""
<defs>
  {grid_defs("hgrid", W, h)}
  <clipPath id="medallion"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
  <radialGradient id="halo" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.14"/>
    <stop offset="65%" stop-color="#FFFFFF" stop-opacity="0.03"/>
    <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="540" y2="0">
    <stop offset="0" stop-color="#B8BECB"/>
    <stop offset=".40" stop-color="#B8BECB"/>
    <stop offset=".50" stop-color="#FFFFFF"/>
    <stop offset=".60" stop-color="#B8BECB"/>
    <stop offset="1" stop-color="#B8BECB"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-540 0;540 0;540 0"
      keyTimes="0;.45;1" dur="6.5s" begin="1.4s" repeatCount="indefinite"/>
  </linearGradient>
  <linearGradient id="med-sheen" x1="0" x2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/>
    <stop offset=".5" stop-color="#fff" stop-opacity=".18"/>
    <stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
</defs>
{card_surface("hgrid", W, h)}
<circle class="f" {d(0.15)} cx="{cx}" cy="{cy}" r="185" fill="url(#halo)"/>
<g class="f" {d(0)}>
  <rect class="live" x="48" y="48" width="8" height="8" rx="2" fill="{INK}"/>
  <text x="66" y="56" font-family="{MONO}" font-size="12" letter-spacing="1.2" fill="{MUTED}">SOFTWARE &amp; 3D WEB ARCHITECT</text>
</g>
<text class="r" {d(0.15)} x="44" y="186" font-family="{SERIF}" font-size="112" letter-spacing="-2.5" fill="{INK}">Emin</text>
<text class="r" {d(0.30)} x="44" y="284" font-family="{SERIF}" font-style="italic" font-size="108" letter-spacing="-2" fill="url(#shine)">eminWLP</text>
<g class="r" {d(0.50)}>
  {text_lines(48, 334, ["Building interactive 3D globes, simulation engines,", "and AI-native web software."], 27, f'font-family="{SANS}" font-size="17.5" fill="{INK_SOFT}"')}
</g>
<g class="f" {d(0.75)}>
  <text x="48" y="394" font-family="{MONO}" font-size="13" fill="{INK}">github.com/eminWLP</text>
  <text class="nu" x="192" y="394" font-family="{MONO}" font-size="13" fill="{INK}">&#8599;</text>
</g>
<g class="f" {d(0.25)}>
  <circle class="orb" cx="{cx}" cy="{cy}" r="{r + 16}" fill="none" stroke="{BORDER_BRIGHT}" stroke-width="1" stroke-dasharray="2 8" opacity="0.65"/>
  <g clip-path="url(#medallion)">
    <image href="data:image/jpeg;base64,{emblem_b64}" x="{img_x}" y="{img_y}" width="{img_size}" height="{img_size}" preserveAspectRatio="xMidYMid slice"/>
    <rect class="sh" style="animation-delay:2.2s" x="{img_x - 40}" y="{img_y - 20}" width="84" height="{img_size + 40}" fill="url(#med-sheen)" transform="translate(-260 0)"/>
  </g>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{BORDER_BRIGHT}" stroke-width="1.5"/>
</g>
"""
    write(
        "hero.svg",
        svg(
            W,
            h,
            body,
            ["serif", "serif-i", "sans", "mono"],
            "Emin (eminWLP). Software & 3D Web Architect. Building interactive 3D globes, simulation engines, and AI-native web software.",
        ),
    )


# ---- 2 · Monochrome Contribution Heatmap -------------------------------------
def level_for(c, reported_level=0):
    if c == 0:
        return 0
    if reported_level in (1, 2, 3, 4):
        return reported_level if c <= 12 else 5
    return 1 if c <= 2 else 2 if c <= 4 else 3 if c <= 7 else 4 if c <= 12 else 5


def heatmap(data):
    days = data["days"]
    first = datetime.date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7
    cell, step, gx, gy = 12, 15, 44, 96
    cells, months, seen = [], [], set()
    for i, day in enumerate(days):
        k = i + lead
        col, row = divmod(k, 7)
        date = datetime.date.fromisoformat(day["date"])
        if date.day <= 7 and (date.year, date.month) not in seen and row == 0:
            seen.add((date.year, date.month))
            months.append((col, date.strftime("%b")))
        c = day["count"]
        lvl = level_for(c, day.get("level", 0))
        delay = 0.95 + col * 0.028 + row * 0.018
        cells.append(
            f'<rect class="p" style="animation-delay:{delay:.2f}s" x="{gx + col * step}" y="{gy + row * step}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{MONO_SCALE[lvl]}">'
            f'<title>{day["date"]}: {c} contribution{"s" if c != 1 else ""}</title></rect>'
        )
    ncols = (len(days) + lead + 6) // 7
    right = gx + ncols * step - 3
    legend_x = right - len(MONO_SCALE) * 14
    labels = "".join(
        f'<text x="{gx + col * step}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">{m}</text>'
        for col, m in months
        if gx + col * step + 28 < legend_x - 36
    )
    legend = "".join(
        f'<rect x="{legend_x + i * 14}" y="{gy + 7 * step + 6}" width="11" height="11" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(MONO_SCALE)
    )
    h = gy + 7 * step + 44
    body = f"""
<defs>{grid_defs("hmgrid", W, h)}</defs>
{card_surface("hmgrid", W, h)}
<text class="r" {d(0.75)} x="42" y="62" font-family="{SERIF}" font-size="34" fill="{INK}">Every day, <tspan font-style="italic" fill="{INK_SOFT}">in monochrome</tspan></text>
<text class="f" {d(0.75)} x="{right}" y="60" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">REFRESHED DAILY</text>
{''.join(cells)}
<g class="f" {d(2.3)}>{labels}
<text x="{legend_x - 8}" y="{gy + 7 * step + 16}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{MUTED}">less</text>
{legend}
<text x="{legend_x + len(MONO_SCALE) * 14 + 2}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">more</text></g>
"""
    write(
        "heatmap.svg",
        svg(
            W,
            h,
            body,
            ["serif", "serif-i", "mono"],
            f'Contribution graph: {data["total_contributions"]:,} contributions in the last year',
        ),
    )


# ---- 3 · Monthly Activity Card -----------------------------------------------
def activity(data):
    h = 340
    monthly = data["monthly"][-12:]
    best = max(monthly, key=lambda m: m["total"])
    top = max(1, best["total"])
    x0, x1, base, maxh, gap = 40, 600, 292, 138, 10
    bw = (x1 - x0 - gap * (len(monthly) - 1)) / len(monthly)
    bars = []
    for i, m in enumerate(monthly):
        partial = i == len(monthly) - 1
        is_best = m is best and m["total"] > 0
        bh = 4 if m["total"] == 0 else max(8, round(m["total"] / top * maxh))
        x = x0 + i * (bw + gap)
        if m["total"] == 0:
            fill = "#22252D"
        elif is_best:
            fill = INK
        elif partial:
            fill = "#7E8596"
        else:
            fill = "#5A606E"
        label = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
        bars.append(
            f'<rect class="g" style="animation-delay:{2.1 + i * 0.065:.2f}s" x="{x:.1f}" y="{base - bh}" '
            f'width="{bw:.1f}" height="{bh}" rx="4" fill="{fill}"><title>{label}: {m["total"]:,}</title></rect>'
            f'<text class="f" style="animation-delay:{2.1 + i * 0.065:.2f}s" x="{x + bw / 2:.1f}" y="{base + 22}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}">{label}</text>'
        )
        if is_best:
            bars.append(
                f'<text class="p" style="animation-delay:3.0s" x="{x + bw / 2:.1f}" y="{base - bh - 10}" '
                f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{INK}">{m["total"]:,}</text>'
            )
    cs = data["current_streak"]["length"]
    ls = data["longest_streak"]["length"]
    streak_note = "current streak, and the longest" if cs >= ls else f"current streak, longest {ls}"
    total_days = len(data["days"])
    stats = [
        (f'{cs} <tspan font-style="italic">days</tspan>', streak_note),
        (f'{data["active_days"]}<tspan fill="{MUTED}"> / {total_days}</tspan>', "days with a commit"),
        (f'{data["best_day"]["count"]}', "on the busiest day"),
    ]
    side = []
    for i, (big, small) in enumerate(stats):
        y = 104 + i * 92
        side.append(
            f'<g class="r" {d(2.5 + i * 0.15)}>'
            f'<text x="650" y="{y}" font-family="{SERIF}" font-size="40" fill="{INK}">{big}</text>'
            f'<text x="650" y="{y + 24}" font-family="{SANS}" font-size="13" fill="{MUTED}">{small}</text></g>'
        )
        if i < 2:
            side.append(f'<rect class="f" {d(2.5)} x="650" y="{y + 44}" width="190" height="1" fill="{RULE}"/>')
    body = f"""
<defs>{grid_defs("actgrid", W, h)}</defs>
{card_surface("actgrid", W, h)}
<text class="f" {d(1.85)} x="40" y="58" font-family="{MONO}" font-size="12" letter-spacing="1.2" fill="{MUTED}">THE LAST 12 MONTHS ON GITHUB</text>
<text class="r" {d(1.95)} x="38" y="114" font-family="{SERIF}" font-size="52" fill="{INK}">{data["total_contributions"]:,} <tspan font-style="italic" fill="{INK_SOFT}">contributions</tspan></text>
{''.join(bars)}
{''.join(side)}
"""
    write(
        "activity.svg",
        svg(
            W,
            h,
            body,
            ["serif", "serif-i", "sans", "mono"],
            f'{data["total_contributions"]:,} contributions in the last year, {cs}-day streak',
        ),
    )


# ---- 4 · Three Focus Tiles (Carbon / Titanium / Stark Ivory) -----------------
TILE_W, TILE_H = 880 / 3 - 8, 210


def focus_tile(name, eyebrow, bg, border, fg, sub_fg, head_main, head_italic, blurb, delay, pos, sheen_opacity=0.22):
    lines = wrap(blurb, 33)
    blurb_svg = "".join(
        f'<text class="r" {d(delay + 0.7 + i * 0.1)} x="24" y="{148 + i * 20}" font-family="{SANS}" '
        f'font-size="13.5" fill="{sub_fg}">{escape(l)}</text>'
        for i, l in enumerate(lines)
    )
    pid = f"tg-{pos}"
    grid_col = "#1D2028" if bg != IVORY else "#E3E4E8"
    body = f"""
<defs>
  <pattern id="{pid}" width="24" height="24" patternUnits="userSpaceOnUse">
    <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{grid_col}" stroke-width="0.8"/>
  </pattern>
  <clipPath id="card"><rect width="{TILE_W}" height="{TILE_H}" rx="14"/></clipPath>
  <clipPath id="slot"><rect x="0" y="60" width="{TILE_W}" height="64"/></clipPath>
  <linearGradient id="gl" x1="0" x2="1">
    <stop offset="0" stop-color="{fg}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{fg}" stop-opacity="{sheen_opacity}"/>
    <stop offset="1" stop-color="{fg}" stop-opacity="0"/>
  </linearGradient>
</defs>
<g class="ti" {d(delay)}>
  <g clip-path="url(#card)">
    <rect width="{TILE_W}" height="{TILE_H}" fill="{bg}"/>
    <rect width="{TILE_W}" height="{TILE_H}" fill="url(#{pid})" opacity="0.85"/>
    <circle class="rg" {d(delay + 0.45)} cx="{TILE_W - 40}" cy="{TILE_H - 40}" r="58" fill="none" stroke="{fg}" stroke-opacity=".35" stroke-width="1.5"/>
    <rect class="sh" style="animation-delay:{delay + 1.3:.2f}s" x="0" y="-20" width="90" height="{TILE_H + 40}" fill="url(#gl)" transform="translate(-260 0)"/>
  </g>
  <rect x="0.5" y="0.5" width="{TILE_W - 1}" height="{TILE_H - 1}" rx="13.5" fill="none" stroke="{border}" stroke-width="1"/>
  <text class="sl" {d(delay + 0.3)} x="24" y="38" font-family="{MONO}" font-size="11.5" letter-spacing="1.2" fill="{sub_fg}">{escape(eyebrow)}</text>
  <g class="ai" {d(delay + 0.45)}><text class="n" style="animation-delay:{delay + 1.2:.2f}s" x="248" y="38" font-family="{MONO}" font-size="14" fill="{fg}">&#8594;</text></g>
  <g clip-path="url(#slot)"><g class="ro" {d(delay + 0.4)}>
    <text x="22" y="110" font-family="{SERIF}" font-size="44" fill="{fg}">{escape(head_main)} <tspan font-style="italic">{escape(head_italic)}</tspan></text>
  </g></g>
  {blurb_svg}
</g>
"""
    write(
        f"{name}.svg",
        svg(
            TILE_W,
            TILE_H,
            body,
            ["serif", "serif-i", "sans", "mono"],
            f"{eyebrow}: {head_main} {head_italic}. {blurb}",
            left=4 * pos,
            right=8 - 4 * pos,
        ),
    )


# ---- 5 · Section Title & Featured Repo Cards ---------------------------------
REPO_W, REPO_H = 880 / 3 - 8, 178
REPOS = [
    (
        "ChronosEarth",
        "3D globe situational awareness app fusing free public data feeds in real time.",
        "TypeScript",
        "#FFFFFF",
        "public",
    ),
    (
        "metropolis-web",
        "Co-op browser city-builder with custom sim core, Three.js renderer & WebSockets.",
        "TypeScript",
        "#9CA3B2",
        "private",
    ),
    (
        "eminWLP",
        "Monochrome animated SVG profile engine refreshed daily via GitHub Actions.",
        "Python",
        "#D4D8E2",
        "auto-synced",
    ),
]


def repo_card(i, name, desc, lang, dot_color, visibility, stars):
    delay = 4.4 + i * 0.12
    meta = f"{lang}  ·  ★ {stars}" if stars else f"{lang}  ·  {visibility}"
    pid = f"rp-{i}"
    body = f"""
<defs>{grid_defs(pid, REPO_W, REPO_H)}</defs>
{card_surface(pid, REPO_W, REPO_H, bg=CARD)}
<g class="r" {d(delay)}>
  <rect x="24" y="30" width="8" height="8" rx="2" fill="{dot_color}"/>
  <text x="41" y="39" font-family="{SANS}" font-weight="600" font-size="17.5" fill="{INK}">{escape(name)}</text>
  {text_lines(24, 72, wrap(desc, 33), 21, f'font-family="{SANS}" font-size="13.5" fill="{INK_SOFT}"')}
  <text x="24" y="{REPO_H - 24}" font-family="{MONO}" font-size="11.5" fill="{MUTED}">{escape(meta)}</text>
</g>
"""
    write(
        f"repo-{name}.svg",
        svg(
            REPO_W,
            REPO_H,
            body,
            ["sans", "sans-b", "mono"],
            f"{name}: {desc}",
            left=4 * i,
            right=8 - 4 * i,
        ),
    )


def section_title(text, italic, theme):
    fg = "#F4F5F7" if theme == "dark" else "#111215"
    sub = "#A1A6B3" if theme == "dark" else "#575B66"
    body = (
        f'<text class="r" {d(4.2)} x="2" y="46" font-family="{SERIF}" font-size="34" fill="{fg}">{escape(text)} '
        f'<tspan font-style="italic" fill="{sub}">{escape(italic)}</tspan></text>'
    )
    write(f"title-coding-{theme}.svg", svg(W, 62, body, ["serif", "serif-i"], f"{text} {italic}", bottom=0))


def repo_stars():
    stars = {}
    try:
        import requests

        for name, *_ in REPOS:
            r = requests.get(f"https://api.github.com/repos/eminWLP/{name}", timeout=8)
            if r.ok:
                stars[name] = r.json().get("stargazers_count", 0)
    except Exception as e:
        print(f"stars unavailable: {e}")
    return stars


if __name__ == "__main__":
    with open(DATA, encoding="utf-8") as fp:
        data = json.load(fp)
    hero()
    heatmap(data)
    activity(data)
    focus_tile(
        "focus-3d",
        "01 · SPATIAL & 3D",
        CARD,
        BORDER,
        INK,
        INK_SOFT,
        "3D",
        "Globes",
        "Real-time geospatial feeds and WebGL/Three.js scenes.",
        3.0,
        0,
        sheen_opacity=0.14,
    )
    focus_tile(
        "focus-sim",
        "02 · SIMULATION",
        TITANIUM,
        BORDER_BRIGHT,
        INK,
        INK_SOFT,
        "City",
        "Engine",
        "Co-op browser simulation with TypeScript, Preact & WebSockets.",
        3.25,
        1,
        sheen_opacity=0.18,
    )
    focus_tile(
        "focus-ai",
        "03 · AI WORKFLOWS",
        IVORY,
        IVORY_BORDER,
        CARBON_INK,
        CARBON_SOFT,
        "Agent",
        "Native",
        "Human-directed architecture built with Antigravity & Codex.",
        3.5,
        2,
        sheen_opacity=0.45,
    )
    stars = repo_stars()
    for i, (name, desc, lang, dot_color, vis) in enumerate(REPOS):
        repo_card(i, name, desc, lang, dot_color, vis, stars.get(name, 0) if vis == "public" else 0)
    section_title("Selected", "projects", "dark")
    section_title("Selected", "projects", "light")
