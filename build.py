#!/usr/bin/env python3
"""Builds README.md and the artwork in assets/ for the github.com/viny4 profile page.

Every image comes in a day version (GitHub's light theme) and a night version (dark
theme), and the README picks one with <picture>. Text inside the images is drawn as
glyph outlines, so it looks the same in every browser without web fonts.

To change the profile, edit CONTENT and run:

    pip install fonttools brotli   # once
    python3 build.py

Fonts (Inter, JetBrains Mono) and logos (Simple Icons) are
downloaded once into .cache/.
"""
from __future__ import annotations

import hashlib
import math
import random
import re
import subprocess
from html import escape
from pathlib import Path
from types import SimpleNamespace

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
CACHE = ROOT / ".cache"

CONTENT = {
    "name": "Vinayagam",
    "role": "Backend Engineer",
    "fields": "Distributed Systems · Physics · Astronomy",
    "username": "viny4",
    "station": "Trames",
    "site": ("orbica.space", "https://orbica.space"),
    "linkedin": ("LinkedIn", "https://linkedin.com/in/vinjr"),
    "links": [
        ("LinkedIn", "https://linkedin.com/in/vinjr"),
        ("Orbica", "https://orbica.space"),
        ("Engineering Shelf", "https://engineering-shelf.pages.dev"),
    ],
    # The banner and footer stress the half that matches the viewer's theme.
    "day": ("Building ", "backend systems", " by day."),
    "night": ("Exploring ", "the universe", " by night."),
    "about": [
        ("Now", "Backend engineer at **[Trames](https://trames.io)**, working mainly with "
                "TypeScript, Node.js, PostgreSQL and AWS."),
        ("Building", "**[Orbica](https://orbica.space)**, an open space encyclopedia covering rockets, "
                     "satellites and launches since 1957, with live 3D orbital tracking, and "
                     "**SkyLens**, an AR sky instrument for Android."),
        ("Before", "Built and shipped backend systems serving **~200K users** at Thaagam Foundation, "
                   "using Django, PostgreSQL, Redis and the WhatsApp Business API."),
        ("Education", "Completed an **MCA** (Master of Computer Applications) at the **University of Madras**, alongside full-time engineering work."),
    ],
    "stack": [
        ("Languages", ["TypeScript", "Go", "Python", "Kotlin", "JavaScript", "C#"]),
        ("Backend", ["Node.js", "NestJS", "Express", "Django", "FastAPI", "Next.js"]),
        ("Data", ["PostgreSQL", "Redis", "Neo4j", "Prisma"]),
        ("Infrastructure", ["AWS", "Docker", "Cloudflare", "GitHub Actions", "Grafana"]),
        ("AI", ["Claude", "Claude Code", "Gemini", "MCP"]),
    ],
    "featured": {
        "name": "Orbica",
        "url": "https://orbica.space",
        "label": "Live · orbica.space",
        "tagline": "Space encyclopedia + real-time orbital tracking",
        "description": "Rockets, satellites and launches since 1957, with live 3D orbital tracking "
                       "and real-time SGP4 propagation over WebSockets.",
        "stack": ["Next.js", "React Three Fiber", "Go", "PostgreSQL"],
    },
    "projects": [
        {
            "name": "SkyLens",
            "url": "https://github.com/viny4/skylens",
            "label": "Android · AR",
            "icon": "sky",
            "tagline": "Real-time AR sky instrument for Android",
            "description": "Point the phone at the sky: stars, planets and ~16k satellites "
                           "over the camera, with satellite orbits computed on the phone.",
            "stack": ["Kotlin", "Compose", "C++ / JNI", "OpenGL ES"],
        },
        {
            "name": "Strata",
            "url": "https://github.com/viny4/strata",
            "label": "Mobile · Fitness",
            "icon": "layers",
            "tagline": "A personal fitness app that reads the whole day",
            "description": "Gym, cycling GPS, steps, food, sleep and body treated as layers "
                           "of one day, with a coach that explains today's call.",
            "stack": ["Expo", "React Native", "Node.js", "PostgreSQL"],
        },
        {
            "name": "Backend Labs",
            "url": "https://github.com/viny4/backend-labs",
            "label": "Patterns · Tested",
            "icon": "ring",
            "tagline": "Backend infrastructure patterns, built from scratch",
            "description": "Rate limiting, idempotency keys, consistent hashing, circuit breaking, "
                           "version vectors and the transactional outbox. 88 tests, no dependencies.",
            "stack": ["Python", "SQLite", "pytest"],
        },
        {
            "name": "Velai",
            "url": "https://velai-app.vercel.app",
            "label": "Live · Marketplace",
            "icon": "pin",
            "tagline": "Tamil-first daily-wage job marketplace",
            "description": "Workers and employers in Tamil Nadu villages post and find nearby "
                           "short-term jobs and connect directly, with no middlemen.",
            "stack": ["Bun", "Express", "PostgreSQL", "React"],
        },
        {
            "name": "Nexora",
            "url": "https://github.com/viny4/nexora-saas-platform",
            "label": "SaaS · Billing",
            "icon": "db",
            "tagline": "Multi-tenant SaaS billing platform",
            "description": "Tenant isolation with PostgreSQL Row Level Security, SERIALIZABLE "
                           "transactions with advisory locks, and streaming replication.",
            "stack": ["NestJS", "Prisma", "PostgreSQL", "Redis"],
        },
        {
            "name": "Daily Backend Labs",
            "url": "https://github.com/viny4/daily-backend-labs",
            "label": "Automation · Daily",
            "icon": "calendar",
            "tagline": "One backend challenge every morning",
            "description": "Gemini writes a new engineering challenge each day and opens it "
                           "as a pull request. The bot writes the question; I write the answer.",
            "stack": ["Python", "Gemini", "GitHub Actions"],
        },
        {
            "name": "Engineering Shelf",
            "url": "https://engineering-shelf.pages.dev",
            "label": "Library · Reader",
            "icon": "books",
            "tagline": "Open library of engineering books",
            "description": "Searchable shelves with an in-browser PDF reader, catalogued "
                           "automatically from Git by GitHub Actions.",
            "stack": ["React", "Vite", "PDF.js", "Cloudflare"],
        },
        {
            "name": "Panebox",
            "url": "https://github.com/viny4/panebox",
            "label": "Desktop · Private",
            "icon": "panes",
            "tagline": "Every web app you keep open, in one window",
            "description": "ChatGPT, Claude, Gemini, WhatsApp and 50 more, each in its own "
                           "isolated session, in a small private desktop app.",
            "stack": ["Electron", "JavaScript"],
        },
    ],
    # A compact list under the cards.
    "more": [
        ("Git Sync Notifier", "https://github.com/viny4/git-sync-notifier",
         "VS Code extension that tells you when your branch is behind upstream"),
        ("Bloom Filter Demo", "https://github.com/viny4/bloom-filter-demo",
         "'Is this username taken?' over 10M usernames without touching the database"),
        ("Two-Phase Locking", "https://github.com/viny4/2-phase-locking",
         "interactive visualisations of the lost-update anomaly and how 2PL prevents it"),
        ("Movie Knowledge Graph", "https://github.com/viny4/movie-knowledge-graph",
         "graph API over films, actors and directors, with traversal instead of joins"),
        ("Backend Masterclass", "https://github.com/viny4/Backend-Masterclass",
         "Django REST + FastAPI: JWT multi-role auth, Celery, WebSockets, HTTP Range streaming"),
        ("MyLife OS", "https://zen-dev-six.vercel.app",
         "Flutter app for habits, goals, DSA practice, health and journaling"),
        ("Inside Computer", "https://vinayjr.itch.io/inside-computer",
         "a C++ game, published on itch.io"),
    ],
    "learning": [
        "Distributed systems", "Database internals", "PostgreSQL internals", "AWS architecture",
        "TypeScript / Node.js", "Data structures & algorithms", "Astrophysics & orbital mechanics",
    ],
}

SECTIONS = [
    ("Crew", "about"), ("Subsystems", "stack"), ("Missions", "selected work"),
    ("Telemetry", "activity"), ("Training", "currently learning"), ("Comms", "connect"),
]

# Day matches GitHub's light theme (#ffffff page), night its dark theme (#0d1117 page).
THEMES = {
    "day": dict(
        canvas="#f6f7f4", panel="#fbfbf9", well="#ffffff", chip="#ffffff", line="#dde1db",
        ink="#0b0f14", ink2="#2c333a", muted="#5f6770", faint="#9aa1a8",
        accent="#0e7c46", stroke="#1f9d5f", satellite="#0b0f14",
    ),
    "night": dict(
        canvas="#04070a", panel="#0a0f14", well="#070b0f", chip="#0f161d", line="#1d2731",
        ink="#e6edf3", ink2="#c2ccd6", muted="#7f8c98", faint="#4f5b67",
        accent="#5adc8c", stroke="#5adc8c", satellite="#e9fff1",
    ),
}

CDN = "https://cdn.jsdelivr.net/npm/"
FONT_FILES = {
    "sans": "@fontsource/inter@5.3.0/files/inter-latin-400-normal.woff2",
    "sans-medium": "@fontsource/inter@5.3.0/files/inter-latin-500-normal.woff2",
    "sans-semibold": "@fontsource/inter@5.3.0/files/inter-latin-600-normal.woff2",
    "mono": "@fontsource/jetbrains-mono@5.3.0/files/jetbrains-mono-latin-400-normal.woff2",
    "mono-medium": "@fontsource/jetbrains-mono@5.3.0/files/jetbrains-mono-latin-500-normal.woff2",
    "mono-bold": "@fontsource/jetbrains-mono@5.3.0/files/jetbrains-mono-latin-700-normal.woff2",
}
ICONS = "simple-icons@16.34.0/icons/"
# Simple Icons slugs; names in DRAWN are drawn here because Simple Icons doesn't carry them.
LOGOS = {
    "TypeScript": "typescript", "Go": "go", "Python": "python", "JavaScript": "javascript",
    "Node.js": "nodedotjs", "NestJS": "nestjs", "Express": "express", "Django": "django",
    "FastAPI": "fastapi", "Next.js": "nextdotjs", "PostgreSQL": "postgresql", "Redis": "redis",
    "Neo4j": "neo4j", "Prisma": "prisma", "Kotlin": "kotlin", "Claude": "claude", "Claude Code": "claude", "Gemini": "googlegemini", "MCP": "modelcontextprotocol", "Docker": "docker", "Cloudflare": "cloudflare",
    "GitHub Actions": "githubactions", "Grafana": "grafana", "C#": "csharp", "AWS": "aws",
}
DRAWN = {"csharp", "aws", "linkedin", "globe"}

MOTION_CSS = (
    ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.6s ease-out infinite}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.6}100%{transform:scale(3.4);opacity:0}}"
    ".tw{animation:tw 5s ease-in-out infinite}"
    "@keyframes tw{0%,100%{opacity:1}50%{opacity:.15}}"
    ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    "@media (prefers-reduced-motion:reduce){.pulse,.tw,.blink{animation:none}.pulse{opacity:0}}"
)


def fetch(path: str) -> Path:
    file = CACHE / re.sub(r"[^A-Za-z0-9._-]", "_", path)
    if not file.exists():
        CACHE.mkdir(exist_ok=True)
        # curl uses the system's certificates; python.org builds of Python often have none set up.
        subprocess.run(["curl", "-fsSL", "--max-time", "60", "-o", str(file), CDN + path], check=True)
    return file


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


# ── Fonts ────────────────────────────────────────────────────────────────────

class Font:
    def __init__(self, key: str, path: Path):
        self.key = key
        self.tt = TTFont(path)
        self.upm = self.tt["head"].unitsPerEm
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.glyphset = self.tt.getGlyphSet()
        self.cap_height = getattr(self.tt["OS/2"], "sCapHeight", 0) or self.upm * 0.7
        self.kern_lookups = kern_lookups(self.tt)
        self._paths: dict[str, str] = {}
        self._kern: dict[tuple[str, str], int] = {}

    def glyph(self, ch: str) -> str:
        name = self.cmap.get(ord(ch))
        if name is None:
            raise SystemExit(f"{self.key} has no glyph for {ch!r}")
        return name

    def kern(self, left: str, right: str) -> int:
        key = (left, right)
        if key not in self._kern:
            self._kern[key] = sum(pair_adjustment(subtables, left, right) for subtables in self.kern_lookups)
        return self._kern[key]

    def layout(self, text: str, size: float, tracking: float = 0.0):
        """Glyph names with their x offsets, and the run's width, in px."""
        scale = size / self.upm
        x, placed, prev = 0.0, [], None
        for ch in text:
            name = self.glyph(ch)
            if prev is not None:
                x += self.kern(prev, name) * scale
            placed.append((name, x))
            x += self.hmtx[name][0] * scale + tracking * size
            prev = name
        return placed, (x - tracking * size if text else 0.0)

    def width(self, text: str, size: float, tracking: float = 0.0) -> float:
        return self.layout(text, size, tracking)[1]

    def cap(self, size: float) -> float:
        return self.cap_height * size / self.upm

    def lsb(self, text: str, size: float) -> float:
        return self.hmtx[self.glyph(text[0])][1] * size / self.upm

    def path(self, name: str) -> str:
        if name not in self._paths:
            pen = SVGPathPen(self.glyphset, ntos=lambda v: str(round(v)))
            self.glyphset[name].draw(pen)
            self._paths[name] = pen.getCommands()
        return self._paths[name]


def kern_lookups(tt: TTFont):
    """The pair-positioning subtables behind the 'kern' feature for Latin."""
    if "GPOS" not in tt:
        return []
    gpos = tt["GPOS"].table
    if not gpos.ScriptList or not gpos.FeatureList:
        return []
    scripts = {r.ScriptTag: r.Script for r in gpos.ScriptList.ScriptRecord}
    script = scripts.get("latn") or scripts.get("DFLT") or next(iter(scripts.values()))
    features = script.DefaultLangSys.FeatureIndex if script.DefaultLangSys else []
    records = gpos.FeatureList.FeatureRecord
    lookup_ids = sorted({i for f in features if records[f].FeatureTag == "kern"
                         for i in records[f].Feature.LookupListIndex})
    lookups = []
    for i in lookup_ids:
        lookup = gpos.LookupList.Lookup[i]
        subtables = []
        for st in lookup.SubTable:
            if lookup.LookupType == 9:
                if st.ExtensionLookupType != 2:
                    continue
                st = st.ExtSubTable
            elif lookup.LookupType != 2:
                continue
            subtables.append((st, {g: n for n, g in enumerate(st.Coverage.glyphs)}))
        lookups.append(subtables)
    return lookups


def pair_adjustment(subtables, left: str, right: str) -> int:
    for st, coverage in subtables:
        if left not in coverage:
            continue
        if st.Format == 1:
            for record in st.PairSet[coverage[left]].PairValueRecord:
                if record.SecondGlyph == right:
                    return x_advance(record.Value1)
            continue
        c1 = st.ClassDef1.classDefs.get(left, 0) if st.ClassDef1 else 0
        c2 = st.ClassDef2.classDefs.get(right, 0) if st.ClassDef2 else 0
        return x_advance(st.Class1Record[c1].Class2Record[c2].Value1)
    return 0


def x_advance(value) -> int:
    return (getattr(value, "XAdvance", 0) or 0) if value is not None else 0


def wrap(font: Font, text: str, size: float, max_width: float) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and font.width(trial, size) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


F: dict[str, Font] = {}


# ── SVG document ─────────────────────────────────────────────────────────────

class Svg:
    def __init__(self, w: float, h: float, title: str):
        self.w, self.h, self.title = w, h, title
        self.defs: dict[str, str] = {}
        self.css: list[str] = []
        self.parts: list[str] = []

    def add(self, markup: str):
        self.parts.append(markup)

    def define(self, id_: str, markup: str):
        self.defs.setdefault(id_, markup)

    def animate(self):
        if MOTION_CSS not in self.css:
            self.css.append(MOTION_CSS)

    def text(self, font: Font, s: str, x: float, y: float, size: float, fill: str,
             anchor: str = "start", tracking: float = 0.0, opacity: float | None = None) -> float:
        placed, width = font.layout(s, size, tracking)
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        k = size / font.upm
        uses = []
        for name, gx in placed:
            d = font.path(name)
            if not d:
                continue
            gid = f"{font.key}-{re.sub(r'[^A-Za-z0-9]', '_', name)}"
            self.defs.setdefault(gid, f'<path id="{gid}" d="{d}"/>')
            ux = round(gx / k)
            uses.append(f'<use href="#{gid}"' + (f' x="{ux}"' if ux else "") + "/>")
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        self.add(f'<g fill="{fill}"{op} transform="translate({fmt(x)} {fmt(y)}) '
                 f'scale({k:.5f} {-k:.5f})">{"".join(uses)}</g>')
        return width

    def runs(self, font: Font, parts, x: float, y: float, size: float) -> float:
        """Draws [(text, color)] one after another; returns the end x."""
        for s, color in parts:
            x += self.text(font, s, x, y, size, color)
        return x

    def render(self) -> str:
        title = escape(self.title)
        css = f"<style>{''.join(self.css)}</style>" if self.css else ""
        defs = f"<defs>{''.join(self.defs.values())}</defs>" if self.defs else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(self.w)}" height="{fmt(self.h)}" '
                f'viewBox="0 0 {fmt(self.w)} {fmt(self.h)}" role="img" aria-label="{title}">'
                f'<title>{title}</title>{css}{defs}{"".join(self.parts)}</svg>\n')


# ── Shared pieces ────────────────────────────────────────────────────────────

def dots(svg: Svg, t):
    svg.define("dots", f'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
                       f'<circle cx="1" cy="1" r=".7" fill="{t.ink}" fill-opacity=".09"/></pattern>')


def brackets(svg: Svg, x: float, y: float, w: float, h: float, s: float, color: str, op: float = 1.0):
    """HUD corner marks around a box."""
    x1, y1 = x + w, y + h
    d = (f"M{fmt(x)} {fmt(y + s)}V{fmt(y)}H{fmt(x + s)}M{fmt(x1 - s)} {fmt(y)}H{fmt(x1)}V{fmt(y + s)}"
         f"M{fmt(x1)} {fmt(y1 - s)}V{fmt(y1)}H{fmt(x1 - s)}M{fmt(x + s)} {fmt(y1)}H{fmt(x)}V{fmt(y1 - s)}")
    svg.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{op}" stroke-width="1.5"/>')


def panel(svg: Svg, t, x: float, y: float, w: float, h: float, r: float = 4, fill: str | None = None,
          grid: bool = True, corners: bool = True):
    svg.add(f'<rect x="{fmt(x + .5)}" y="{fmt(y + .5)}" width="{fmt(w - 1)}" height="{fmt(h - 1)}" '
            f'rx="{fmt(r)}" fill="{fill or t.panel}" stroke="{t.line}"/>')
    if grid:
        dots(svg, t)
        svg.add(f'<rect x="{fmt(x + 1)}" y="{fmt(y + 1)}" width="{fmt(w - 2)}" height="{fmt(h - 2)}" '
                f'rx="{fmt(r)}" fill="url(#dots)"/>')
    if corners:
        brackets(svg, x + .75, y + .75, w - 1.5, h - 1.5, 10, t.accent, .75)


def status_dot(svg: Svg, x: float, y: float, color: str):
    svg.animate()
    svg.add(f'<circle class="pulse" cx="{fmt(x)}" cy="{fmt(y)}" r="3" fill="{color}"/>'
            f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3" fill="{color}"/>')


def eyebrow(svg: Svg, text: str, x: float, cy: float, size: float, color: str, anchor: str = "start",
            font: str = "mono-medium", tracking: float = .16) -> float:
    f = F[font]
    return svg.text(f, text.upper(), x, cy + f.cap(size) / 2, size, color, anchor=anchor, tracking=tracking)


def eyebrow_width(text: str, size: float, font: str = "mono-medium", tracking: float = .16) -> float:
    return F[font].width(text.upper(), size, tracking)


def arrow(svg: Svg, x: float, y: float, s: float, color: str, width: float = 1.4):
    svg.add(f'<path d="M{fmt(x)} {fmt(y + s)}L{fmt(x + s)} {fmt(y)}M{fmt(x + s * .3)} {fmt(y)}H{fmt(x + s)}'
            f'V{fmt(y + s * .7)}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def icon_path(slug: str) -> str:
    return re.search(r' d="([^"]+)"', fetch(f"{ICONS}{slug}.svg").read_text()).group(1)


def logo(svg: Svg, slug: str, x: float, y: float, size: float, color: str, bg: str):
    """A 24-unit logo scaled to size px with its top-left corner at x, y."""
    k = size / 24
    g = f'<g transform="translate({fmt(x)} {fmt(y)}) scale({k:.4f})">'
    if slug == "csharp":
        svg.add(g + f'<path d="M12 1.5 21.1 6.75v10.5L12 22.5 2.9 17.25V6.75Z" fill="{color}"/>'
                f'<path d="M10.3 7.8 9.3 16.2M14.7 7.8 13.7 16.2M7.6 10.5h9M7.3 13.5h9" stroke="{bg}" '
                f'stroke-width="1.7" stroke-linecap="round"/></g>')
    elif slug == "aws":
        svg.add(g + f'<path d="M3 16c5.3 3.7 12.7 3.7 18 0M17.5 14.4l3.6 1.6-1 3.6" fill="none" '
                f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>')
        svg.text(F["sans-semibold"], "aws", x + size / 2, y + size * .52, size * .52, color, anchor="middle")
    elif slug == "linkedin":
        svg.add(g + f'<rect width="24" height="24" rx="4.5" fill="{color}"/></g>')
        svg.text(F["sans-semibold"], "in", x + size * .53, y + size * .79, size * .74, bg, anchor="middle")
    elif slug == "globe":
        svg.add(g + f'<g fill="none" stroke="{color}" stroke-width="1.8"><circle cx="12" cy="12" r="9.5"/>'
                f'<ellipse cx="12" cy="12" rx="4.2" ry="9.5"/><path d="M2.5 12h19M4 7.2h16M4 16.8h16"/></g></g>')
    else:
        svg.add(g + f'<path d="{icon_path(slug)}" fill="{color}"/></g>')


def chip(svg: Svg, t, x: float, cy: float, label: str, font: Font, size: float, h: float, pad: float,
         slug: str | None = None, logo_size: float = 0, gap: float = 0, r: float = 3) -> float:
    lw = logo_size + gap if slug else 0
    w = pad * 2 + lw + font.width(label, size)
    svg.add(f'<rect x="{fmt(x + .5)}" y="{fmt(cy - h / 2 + .5)}" width="{fmt(w - 1)}" height="{fmt(h - 1)}" '
            f'rx="{fmt(r)}" fill="{t.chip}" stroke="{t.line}"/>')
    if slug:
        logo(svg, slug, x + pad, cy - logo_size / 2, logo_size, t.ink2, t.chip)
    svg.text(font, label, x + pad + lw, cy + font.cap(size) / 2, size, t.ink2)
    return w


def chip_row(svg: Svg, t, x: float, cy: float, labels, font: Font, size: float, h: float, pad: float,
             gap: float = 6) -> float:
    for label in labels:
        x += chip(svg, t, x, cy, label, font, size, h, pad) + gap
    return x - gap


def ellipse_d(rx: float, ry: float) -> str:
    return f"M{rx} 0A{rx} {ry} 0 1 0 {-rx} 0A{rx} {ry} 0 1 0 {rx} 0"


def glow_filter(svg: Svg):
    svg.define("glow", '<filter id="glow" x="-300%" y="-300%" width="700%" height="700%">'
                       '<feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/>'
                       '<feMergeNode in="SourceGraphic"/></feMerge></filter>')


def pt(r: float, deg: float):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


# ── Banner: the mission header ───────────────────────────────────────────────

def telemetry_cells():
    c = CONTENT
    return [("Station", c["station"]), ("Primary", c["featured"]["name"]),
            ("Modules", f"{len(c['projects']):02d} tracked"), ("Status", "Nominal")]


def banner(t, mode: str) -> str:
    c = CONTENT
    night = mode == "night"
    W, H = 840, 340
    svg = Svg(W, H, f"{c['name']}: {c['role']}. {c['fields']}.")
    svg.define("frame", f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="10"/></clipPath>')
    svg.add('<g clip-path="url(#frame)">')
    if night:
        svg.define("sky", '<linearGradient id="sky" x1="0" y1="0" x2="1" y2="1">'
                          '<stop offset="0" stop-color="#0a1118"/><stop offset="1" stop-color="#020406"/>'
                          '</linearGradient>')
        svg.define("halo", f'<radialGradient id="halo" gradientUnits="userSpaceOnUse" cx="680" cy="190" r="260">'
                           f'<stop offset="0" stop-color="{t.accent}" stop-opacity=".12"/>'
                           f'<stop offset="1" stop-color="{t.accent}" stop-opacity="0"/></radialGradient>')
        svg.add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/><rect width="{W}" height="{H}" fill="url(#halo)"/>')
    else:
        svg.add(f'<rect width="{W}" height="{H}" fill="{t.canvas}"/>')
    dots(svg, t)
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#dots)"/>')

    # Top bar
    svg.add(f'<rect width="{W}" height="40" fill="{t.panel}" fill-opacity=".7"/>'
            f'<path d="M0 40.5H{W}" stroke="{t.line}"/>')
    status_dot(svg, 26, 20, t.accent)
    x = 38 + eyebrow(svg, "Mission control", 38, 20, 10, t.ink2) + 12
    eyebrow(svg, f"// {c['username']}", x, 20, 10, t.faint)
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    right = W - 26
    w = eyebrow(svg, "All systems nominal", right, 20, 10, t.accent, anchor="end")
    eyebrow(svg, f"UTC {stamp}  ·", right - w - 10, 20, 10, t.faint, anchor="end")

    topology(svg, t, night, 548, 58, 264, 262)

    # Words
    x0 = 32
    eyebrow(svg, f"Callsign · {c['username']}", x0, 80, 9.5, t.faint)
    bold = F["mono-bold"]
    svg.text(bold, c["name"].upper(), x0 - bold.lsb(c["name"].upper(), 54), 140, 54, t.ink, tracking=-.01)
    mm = F["mono-medium"]
    px = x0 + svg.text(mm, "> ", x0, 176, 16, t.accent)
    px += svg.text(mm, c["role"].upper(), px, 176, 16, t.ink, tracking=.04)
    svg.animate()
    svg.add(f'<rect class="blink" x="{fmt(px + 6)}" y="{fmt(176 - mm.cap(16) - 1)}" width="9" '
            f'height="{fmt(mm.cap(16) + 3)}" fill="{t.accent}"/>')
    lead, stress, tail = c[mode]
    x = x0
    for s, font, color in ((lead, "sans", t.muted), (stress, "sans-semibold", t.ink), (tail, "sans", t.muted)):
        x += svg.text(F[font], s, x, 210, 15.5, color)
    svg.text(F["mono"], c["fields"].upper(), x0, 236, 10, t.muted, tracking=.14)

    # Telemetry strip
    cells = telemetry_cells()
    sx, sy, sw, sh = x0, 264, 472, 48
    svg.add(f'<rect x="{sx + .5}" y="{sy + .5}" width="{sw - 1}" height="{sh - 1}" rx="3" fill="{t.panel}" '
            f'stroke="{t.line}"/>')
    brackets(svg, sx + .75, sy + .75, sw - 1.5, sh - 1.5, 7, t.accent, .75)
    cw = sw / len(cells)
    for i, (label, value) in enumerate(cells):
        cx = sx + cw * i
        if i:
            svg.add(f'<path d="M{fmt(cx)} {sy + 10}V{sy + sh - 10}" stroke="{t.line}"/>')
        eyebrow(svg, label, cx + 14, sy + 16, 8, t.faint)
        svg.text(F["mono-medium"], value.upper(), cx + 14, sy + 36, 11.5,
                 t.accent if label == "Status" else t.ink, tracking=.04)

    svg.add("</g>")
    svg.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="9.5" fill="none" stroke="{t.line}"/>')
    return svg.render()


# The banner's system diagram: name, logo, centre (relative to the box), and the edges between them.
NODES = {
    "client": ("Client", "globe", 132, 42),
    "gateway": ("Gateway", "cloudflare", 132, 98),
    "auth": ("Auth", "lock", 46, 154),
    "api": ("API", "nodedotjs", 132, 154),
    "worker": ("Worker", "go", 218, 154),
    "redis": ("Redis", "redis", 46, 210),
    "postgres": ("Postgres", "postgresql", 132, 210),
    "queue": ("Queue", "queue", 218, 210),
}
EDGES = [("client", "gateway"), ("gateway", "auth"), ("gateway", "api"), ("auth", "redis"),
         ("api", "postgres"), ("api", "redis"), ("api", "queue"), ("queue", "worker")]
NODE_W, NODE_H = 80, 24


def node_icon(svg: Svg, kind: str, x: float, y: float, size: float, t):
    if kind == "lock":
        k = size / 24
        svg.add(f'<g transform="translate({fmt(x)} {fmt(y)}) scale({k:.4f})" fill="none" stroke="{t.ink2}" '
                f'stroke-width="2.4" stroke-linejoin="round"><rect x="4" y="10.5" width="16" height="11" rx="2"/>'
                f'<path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/></g>')
    elif kind == "queue":
        k = size / 24
        svg.add(f'<g transform="translate({fmt(x)} {fmt(y)}) scale({k:.4f})" fill="{t.ink2}">'
                f'<rect x="2" y="7" width="5" height="10" rx="1.2"/><rect x="9.5" y="7" width="5" height="10" rx="1.2" '
                f'fill-opacity=".6"/><rect x="17" y="7" width="5" height="10" rx="1.2" fill-opacity=".3"/></g>')
    else:
        logo(svg, kind, x, y, size, t.ink2, t.panel)


def edge_path(a, b) -> str:
    """An orthogonal route from the bottom of node a to node b."""
    (_, _, ax, ay), (_, _, bx, by) = NODES[a], NODES[b]
    if ax == bx:
        y1, y2 = (ay + NODE_H / 2, by - NODE_H / 2) if by > ay else (ay - NODE_H / 2, by + NODE_H / 2)
        return f"M{ax} {y1}V{y2}"
    if ay == by:  # side by side
        x1, x2 = (ax + NODE_W / 2, bx - NODE_W / 2) if bx > ax else (ax - NODE_W / 2, bx + NODE_W / 2)
        return f"M{x1} {ay}H{x2}"
    if by < ay:  # going up, from the side of a
        x1 = ax - NODE_W / 2 if bx < ax else ax + NODE_W / 2
        return f"M{x1} {ay}H{bx}V{by + NODE_H / 2}"
    mid = (ay + NODE_H / 2 + by - NODE_H / 2) / 2
    return f"M{ax} {ay + NODE_H / 2}V{mid}H{bx}V{by - NODE_H / 2}"


def topology(svg: Svg, t, night: bool, x: float, y: float, w: float, h: float):
    """A small backend with requests travelling through it."""
    svg.add(f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" rx="3" fill="{t.well}" '
            f'fill-opacity="{.75 if night else .9}" stroke="{t.line}"/>')
    brackets(svg, x - 4, y - 4, w + 8, h + 8, 10, t.accent, .85)
    eyebrow(svg, "Sys · topology", x + 12, y + 14, 7.5, t.muted, font="mono")
    lw = eyebrow(svg, "Live", x + w - 12, y + 14, 7.5, t.accent, anchor="end")
    status_dot(svg, x + w - 12 - lw - 9, y + 14, t.accent)
    svg.add(f'<g transform="translate({fmt(x)} {fmt(y)})">')
    # Edges, then packets on them: requests go down in green, a few replies come back up.
    paths = {e: edge_path(*e) for e in EDGES}
    svg.add(f'<path d="{"".join(paths.values())}" fill="none" stroke="{t.ink}" stroke-opacity=".22" '
            f'stroke-dasharray="2 3"/>')
    if night:
        glow_filter(svg)
    rng = random.Random(7)
    for i, (edge, d) in enumerate(paths.items()):
        dur = rng.uniform(1.8, 3.2)
        for j in range(2):
            begin = -dur * (j / 2 + rng.uniform(0, .3))
            dot = (f'<circle r="2.2" fill="{t.accent}"' + (' filter="url(#glow)"' if night else "") + "/>")
            svg.add(f'<g>{dot}<animateMotion dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite" '
                    f'path="{d}"/></g>')
        if i % 2 == 0:  # a reply travelling back
            svg.add(f'<g><circle r="1.7" fill="{t.ink2}" fill-opacity=".8"/><animateMotion dur="{dur * 1.3:.2f}s" '
                    f'begin="-{rng.uniform(0, dur):.2f}s" repeatCount="indefinite" path="{d}" keyPoints="1;0" '
                    f'keyTimes="0;1" calcMode="linear"/></g>')
    # Nodes
    mm = F["mono-medium"]
    for key, (label, icon, cx, cy) in NODES.items():
        nx, ny = cx - NODE_W / 2, cy - NODE_H / 2
        svg.add(f'<rect x="{fmt(nx + .5)}" y="{fmt(ny + .5)}" width="{NODE_W - 1}" height="{NODE_H - 1}" rx="3" '
                f'fill="{t.panel}" stroke="{t.line}"/>')
        node_icon(svg, icon, nx + 7, cy - 5.5, 11, t)
        svg.text(mm, label.upper(), nx + 23, cy + mm.cap(8) / 2, 8, t.ink, tracking=.06)
        svg.add(f'<circle cx="{fmt(nx + NODE_W - 8)}" cy="{fmt(cy)}" r="2" fill="{t.accent}"/>')
    svg.add("</g>")
    # Request log, one line at a time
    log = [("GET", "/v1/launches", "200"), ("POST", "/v1/jobs", "201"), ("GET", "/v1/satellites/25544", "200"),
           ("PUT", "/v1/users/me", "204")]
    mono = F["mono"]
    period = 2.4 * len(log)
    for i, (verb, route, code) in enumerate(log):
        start, end = i / len(log), (i + 1) / len(log)
        svg.add(f'<g opacity="0"><animate attributeName="opacity" values="0;1;1;0;0" '
                f'keyTimes="0;{start + .01:.3f};{end - .02:.3f};{end:.3f};1" dur="{period}s" '
                f'repeatCount="indefinite"/>' if i else
                f'<g opacity="0"><animate attributeName="opacity" values="1;1;0;0" '
                f'keyTimes="0;{end - .02:.3f};{end:.3f};1" dur="{period}s" repeatCount="indefinite"/>')
        bx = x + 12
        bx += svg.text(mono, "> ", bx, y + h - 12, 8, t.faint)
        bx += svg.text(F["mono-medium"], verb, bx, y + h - 12, 8, t.accent, tracking=.04) + 6
        svg.text(mono, route, bx, y + h - 12, 8, t.ink2)
        svg.text(F["mono-medium"], code, x + w - 12, y + h - 12, 8, t.accent, anchor="end")
        svg.add("</g>")


# ── Section headers ──────────────────────────────────────────────────────────

def section_header(n: int, label: str, sub: str, t) -> str:
    W, H, mid = 840, 40, 22
    svg = Svg(W, H, f"{label} ({sub})")
    mm, bold = F["mono-medium"], F["mono-bold"]
    x = svg.text(mm, f"[{n:02d}]", 0, mid + mm.cap(12) / 2, 12, t.accent, tracking=.04) + 12
    x += svg.text(bold, label.upper(), x, mid + bold.cap(18) / 2, 18, t.ink, tracking=.06) + 16
    sw = eyebrow(svg, f"// {sub}", W, mid, 9.5, t.faint, anchor="end", font="mono")
    end = W - sw - 16
    ticks = "".join(f"M{fmt(tx)} {mid - 3}V{mid + 3}" for tx in range(int(x) + 40, int(end) - 4, 24))
    svg.add(f'<path d="M{fmt(x)} {mid + .5}H{fmt(end)}" stroke="{t.line}"/>'
            f'<path d="{ticks}" stroke="{t.line}"/>'
            f'<path d="M{fmt(x)} {mid + .5}h24" stroke="{t.accent}" stroke-width="1.5"/>')
    return svg.render()


# ── About: crew manifest ─────────────────────────────────────────────────────

def rich_words(text: str):
    """Markdown with **bold** and [links](url) as words, each a list of (text, bold) runs."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    words: list[list[tuple[str, bool]]] = []
    glue = False  # whether the next token continues the previous word, e.g. "Orbica" + ","
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if not part:
            continue
        bold = part.startswith("**")
        body = part[2:-2] if bold else part
        for j, tok in enumerate(body.split(" ")):
            if tok:
                if j == 0 and glue and words:
                    words[-1].append((tok, bold))
                else:
                    words.append([(tok, bold)])
        glue = not body.endswith(" ")
    return words


def plain(text: str) -> str:
    return re.sub(r"\*\*|\[|\]\([^)]+\)", "", text)


def rich_font(bold: bool) -> Font:
    return F["sans-semibold"] if bold else F["sans"]


def rich_wrap(words, size: float, max_width: float):
    space = F["sans"].width(" ", size)
    lines, line, w = [], [], 0.0
    for word in words:
        ww = sum(rich_font(b).width(s, size) for s, b in word)
        if line and w + space + ww > max_width:
            lines.append(line)
            line, w = [], 0.0
        w += (space if line else 0) + ww
        line.append(word)
    return lines + [line] if line else lines


ABOUT_SIZE, ABOUT_LEAD, ABOUT_COL = 13.5, 21, 168


def about(t) -> str:
    rows = CONTENT["about"]
    W = 840
    text_w = W - ABOUT_COL - 32
    wrapped = [rich_wrap(rich_words(text), ABOUT_SIZE, text_w) for _, text in rows]
    heights = [46 + ABOUT_LEAD * (len(lines) - 1) for lines in wrapped]
    H = sum(heights) + 12
    svg = Svg(W, H, "Crew manifest. " + " ".join(
        f"{label}: {plain(text)}" for label, text in rows))
    panel(svg, t, 0, 0, W, H)
    space = F["sans"].width(" ", ABOUT_SIZE)
    y = 6
    for i, ((label, _), lines, h) in enumerate(zip(rows, wrapped, heights)):
        if i:
            svg.add(f'<path d="M24 {y}H{W - 24}" stroke="{t.line}" stroke-dasharray="2 3"/>')
        base = y + 28
        mm = F["mono-medium"]
        svg.text(mm, f"{i + 1:02d}", 28, base, 10, t.accent, tracking=.1)
        svg.text(mm, label.upper(), 56, base, 10, t.ink2, tracking=.16)
        for j, line in enumerate(lines):
            x = ABOUT_COL
            for word in line:
                for s, b in word:
                    x += svg.text(rich_font(b), s, x, base + ABOUT_LEAD * j, ABOUT_SIZE, t.ink if b else t.ink2)
                x += space
        y += h
    return svg.render()


# ── Stack: subsystems ────────────────────────────────────────────────────────

def stack(t) -> str:
    rows = CONTENT["stack"]
    W, top, pitch, h = 840, 22, 46, 30
    H = top * 2 + pitch * (len(rows) - 1) + h
    svg = Svg(W, H, "Stack. " + " ".join(f"{group}: {', '.join(items)}." for group, items in rows))
    panel(svg, t, 0, 0, W, H)
    font, size = F["sans-medium"], 12.5
    for i, (group, items) in enumerate(rows):
        cy = top + h / 2 + pitch * i
        if i:
            svg.add(f'<path d="M24 {fmt(cy - pitch / 2)}H{W - 24}" stroke="{t.line}" stroke-dasharray="2 3"/>')
        svg.add(f'<rect x="28" y="{fmt(cy - 3)}" width="6" height="6" rx="1" fill="{t.accent}"/>')
        eyebrow(svg, group, 44, cy, 9.5, t.muted)
        x = 172
        for item in items:
            x += chip(svg, t, x, cy, item, font, size, h, 11, LOGOS.get(item), 14, 7) + 8
    return svg.render()


# ── Featured project: primary mission ────────────────────────────────────────

def featured(t, mode: str) -> str:
    p = CONTENT["featured"]
    night = mode == "night"
    W = 840
    mx, my, mw, mh = 436.0, 64.0, 376.0, 188.0
    x0, col = 28, 380
    bold = F["mono-bold"]
    taglines = wrap(F["sans-medium"], p["tagline"], 15, col)
    descriptions = wrap(F["sans"], p["description"], 13, col)
    y_name = my + 46
    y_tag = y_name + 36
    y_desc = y_tag + 21 * (len(taglines) - 1) + 26
    chips_cy = max(y_desc + 20 * (len(descriptions) - 1) + 30, my + mh - 12)
    H = max(my + mh, chips_cy + 12) + 28
    svg = Svg(W, H, alt_for(p))
    panel(svg, t, 0, 0, W, H)

    # Header bar
    svg.add(f'<path d="M1 40.5H{W - 1}" stroke="{t.line}"/>')
    x = 28 + eyebrow(svg, "Primary mission", 28, 20, 9.5, t.ink2) + 10
    eyebrow(svg, "· M-01", x, 20, 9.5, t.faint)
    w = eyebrow(svg, p["label"], W - 28, 20, 9.5, t.accent, anchor="end")
    status_dot(svg, W - 28 - w - 12, 20, t.accent)

    def at(lon: float, lat: float):
        return mx + (lon + 180) / 360 * mw, my + (90 - lat) / 180 * mh

    svg.define("map", f'<clipPath id="map"><rect x="{fmt(mx)}" y="{fmt(my)}" width="{fmt(mw)}" '
                      f'height="{fmt(mh)}" rx="3"/></clipPath>')
    svg.add(f'<rect x="{fmt(mx)}" y="{fmt(my)}" width="{fmt(mw)}" height="{fmt(mh)}" rx="3" fill="{t.well}"/>')
    svg.add('<g clip-path="url(#map)">')
    decl, sun_lon = math.radians(14), 30
    term = [at(lon, math.degrees(math.atan(-math.cos(math.radians(lon - sun_lon)) / math.tan(decl))))
            for lon in range(-180, 181, 5)]
    svg.add(f'<path d="{polyline(term + [at(180, -90), at(-180, -90)])}Z" fill="{"#000" if night else t.ink}" '
            f'fill-opacity="{.32 if night else .045}"/>')
    grid = t.accent if night else t.ink
    lines = "".join(f"M{fmt(at(lon, 0)[0])} {fmt(my)}V{fmt(my + mh)}" for lon in range(-150, 180, 30))
    lines += "".join(f"M{fmt(mx)} {fmt(at(0, lat)[1])}H{fmt(mx + mw)}" for lat in (-60, -30, 30, 60))
    svg.add(f'<path d="{lines}" fill="none" stroke="{grid}" stroke-opacity="{.1 if night else .08}"/>')
    svg.add(f'<path d="M{fmt(mx)} {fmt(at(0, 0)[1])}H{fmt(mx + mw)}" stroke="{grid}" '
            f'stroke-opacity="{.24 if night else .2}"/>')
    shift = 360 / 1436.07 * 92.68
    previous = [at(*q) for q in ground_track(-168 + shift)]
    svg.add(f'<path d="{polyline(previous)}" fill="none" stroke="{t.stroke}" stroke-opacity=".38" '
            f'stroke-dasharray="2 3"/>')
    current = [at(*q) for q in ground_track(-168)]
    svg.add(f'<path id="track" d="{polyline(current)}" fill="none" stroke="{t.stroke}" stroke-width="1.5" '
            f'stroke-opacity=".9"/>')
    if night:
        glow_filter(svg)
        dot = f'<circle r="3" fill="{t.satellite}" filter="url(#glow)"/>'
    else:
        dot = f'<circle r="3.2" fill="{t.well}" stroke="{t.satellite}" stroke-width="1.3"/>'
    reticle = (f'<circle r="14" fill="none" stroke="{t.accent}" stroke-opacity=".6" stroke-width=".8" '
               f'stroke-dasharray="3 3"/><path d="M-20 0h5M15 0h5M0-20v5M0 15v5" stroke="{t.accent}" '
               f'stroke-opacity=".8"/>')
    svg.add(f'<g>{reticle}{dot}<animateMotion dur="16s" begin="-5s" repeatCount="indefinite">'
            f'<mpath href="#track"/></animateMotion></g>')
    svg.add("</g>")
    svg.add(f'<rect x="{fmt(mx + .5)}" y="{fmt(my + .5)}" width="{fmt(mw - 1)}" height="{fmt(mh - 1)}" rx="2.5" '
            f'fill="none" stroke="{t.line}"/>')
    brackets(svg, mx - 4, my - 4, mw + 8, mh + 8, 9, t.accent, .8)
    cap, caption = F["mono"], "ISS GROUND TRACK · I 51.6° · T 92.7 MIN"
    cw = cap.width(caption, 8.5, .06)
    svg.add(f'<rect x="{fmt(mx + mw - cw - 22)}" y="{fmt(my + mh - 26)}" width="{fmt(cw + 14)}" height="16" rx="2" '
            f'fill="{t.well}" fill-opacity=".9" stroke="{t.line}"/>')
    svg.text(cap, caption, mx + mw - 15, my + mh - 18 + cap.cap(8.5) / 2, 8.5, t.muted, anchor="end", tracking=.06)

    # Words
    svg.text(bold, p["name"].upper(), x0 - bold.lsb(p["name"].upper(), 42), y_name, 42, t.ink, tracking=.02)
    for i, line in enumerate(taglines):
        svg.text(F["sans-medium"], line, x0, y_tag + 21 * i, 15, t.ink)
    for i, line in enumerate(descriptions):
        svg.text(F["sans"], line, x0, y_desc + 20 * i, 13, t.muted)
    chip_row(svg, t, x0, chips_cy, p["stack"], F["mono"], 10, 24, 10)
    return svg.render()


def ground_track(lon0: float, inclination: float = 51.6, period: float = 92.68, n: int = 180):
    """(lon, lat) of one circular orbit's ground track, with the Earth turning underneath."""
    i = math.radians(inclination)
    spin = 360 / 1436.07  # degrees per minute (sidereal day)
    points, prev, turns = [], None, 0
    for k in range(n + 1):
        u = 2 * math.pi * k / n
        lon = math.degrees(math.atan2(math.cos(i) * math.sin(u), math.cos(u)))
        if prev is not None and lon < prev - 180:
            turns += 360
        prev = lon
        lat = math.degrees(math.asin(math.sin(i) * math.sin(u)))
        points.append((lon0 + lon + turns - spin * period * k / n, lat))
    return points


def polyline(points) -> str:
    return "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in points)


# ── Project cards: modules ───────────────────────────────────────────────────

CARD_W, CARD_GAP, CARD_PAD = 420, 20, 22


def card_text(p):
    inner = CARD_W - CARD_GAP / 2 - CARD_PAD * 2
    taglines = wrap(F["sans-medium"], p["tagline"], 13.5, inner)
    descriptions = wrap(F["sans"], p["description"], 12.5, inner)
    y_tag = 132
    y_desc = y_tag + 19 * (len(taglines) - 1) + 23
    bottom = y_desc + 18 * (len(descriptions) - 1)
    return taglines, y_tag, descriptions, y_desc, bottom


def card_height() -> float:
    return max(card_text(p)[4] for p in CONTENT["projects"]) + 24 + 22 + CARD_PAD


def card_icon(svg: Svg, kind: str, x: float, y: float, t):
    line = f'fill="none" stroke="{t.ink2}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"'
    lit = f'fill="{t.accent}" fill-opacity=".16" stroke="{t.accent}" stroke-width="1.5" stroke-linejoin="round"'
    if kind == "books":  # spines on a shelf, one leaning
        body = (f'<rect x="5" y="7" width="5.5" height="19" rx="1.2" {line}/>'
                f'<rect x="12" y="10" width="5.5" height="16" rx="1.2" {lit}/>'
                f'<rect x="20.5" y="8" width="5.5" height="18.5" rx="1.2" {line} '
                f'transform="rotate(14 26 26)"/>'
                f'<path d="M3 27.5H29" {line}/>')
    elif kind == "terminal":
        body = (f'<rect x="3" y="6" width="26" height="20" rx="4" {line}/>'
                f'<path d="M8.5 12.5 12 16l-3.5 3.5M14.5 19.5H20" fill="none" stroke="{t.accent}" '
                f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == "graph":
        nodes = [(7, 8), (25, 6), (7, 26), (26, 25)]
        body = (f'<path d="M7 8 16 16.5M25 6 16 16.5M7 26 16 16.5M26 25 16 16.5M25 6 26 25" {line} '
                f'stroke-opacity=".7"/>'
                + "".join(f'<circle cx="{a}" cy="{b}" r="2.8" fill="{t.panel}" stroke="{t.ink2}" '
                          f'stroke-width="1.5"/>' for a, b in nodes)
                + f'<circle cx="16" cy="16.5" r="3.8" fill="{t.accent}"/>')
    elif kind == "sky":  # a viewfinder over a star and a passing satellite
        body = (f'<path d="M3 9V5.5A2.5 2.5 0 0 1 5.5 3H9M23 3h3.5A2.5 2.5 0 0 1 29 5.5V9M29 23v3.5'
                f'a2.5 2.5 0 0 1-2.5 2.5H23M9 29H5.5A2.5 2.5 0 0 1 3 26.5V23" {line}/>'
                f'<path d="M8 22.5Q16 13 25 10.5" fill="none" stroke="{t.ink2}" stroke-width="1.2" '
                f'stroke-dasharray="1.6 2.4" stroke-linecap="round"/>'
                f'<circle cx="21" cy="12" r="2.4" fill="{t.accent}"/>'
                f'<path d="M12 9.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9Z" fill="{t.ink2}"/>')
    elif kind == "layers":  # stacked layers of one day
        body = (f'<path d="M16 19.5 29 13 16 6.5 3 13Z" {lit}/>'
                f'<path d="M3 18.5 16 25 29 18.5" {line}/>'
                f'<path d="M3 23.5 16 30 29 23.5" {line} stroke-opacity=".6"/>')
    elif kind == "ring":  # a consistent-hashing ring with nodes on it
        pts = [(16 + 11 * math.cos(math.radians(a)), 16 + 11 * math.sin(math.radians(a)))
               for a in (-90, -20, 50, 140, 205)]
        body = (f'<circle cx="16" cy="16" r="11" {line}/>'
                + "".join(f'<circle cx="{fmt(a)}" cy="{fmt(b)}" r="2.6" fill="{t.panel}" stroke="{t.ink2}" '
                          f'stroke-width="1.5"/>' for a, b in pts[1:])
                + f'<circle cx="{fmt(pts[0][0])}" cy="{fmt(pts[0][1])}" r="3.2" fill="{t.accent}"/>')
    elif kind == "pin":  # a map pin over a village road
        body = (f'<path d="M4 27.5Q11 24 16 26t12-1.5" {line} stroke-opacity=".6"/>'
                f'<path d="M16 23s-7-6.4-7-12a7 7 0 0 1 14 0c0 5.6-7 12-7 12Z" {lit}/>'
                f'<circle cx="16" cy="11" r="2.6" fill="{t.panel}" stroke="{t.accent}" stroke-width="1.5"/>')
    elif kind == "calendar":
        body = (f'<rect x="4" y="6" width="24" height="22" rx="4" {line}/>'
                f'<path d="M4 12.5H28M10.5 3.5V8.5M21.5 3.5V8.5" {line}/>'
                f'<rect x="17.5" y="17" width="6" height="6" rx="1.4" fill="{t.accent}"/>')
    elif kind == "db":  # a database split into tenants
        body = (f'<ellipse cx="16" cy="7.5" rx="10" ry="3.5" {lit}/>'
                f'<path d="M6 7.5V24.5c0 1.9 4.5 3.5 10 3.5s10-1.6 10-3.5V7.5M6 13.2c0 1.9 4.5 3.5 10 3.5s10-1.6 10-3.5'
                f'M6 18.9c0 1.9 4.5 3.5 10 3.5s10-1.6 10-3.5" {line}/>')
    else:  # panes
        body = (f'<rect x="3" y="10.5" width="11" height="16.5" {lit}/>'
                f'<rect x="3" y="5" width="26" height="22" rx="4" {line}/>'
                f'<path d="M3 10.5H29M14 10.5V27M14 18.75H29" {line}/>')
    svg.add(f'<g transform="translate({fmt(x)} {fmt(y)})">{body}</g>')


def is_live(p) -> bool:
    return "github.com" not in p["url"]


def card(p, n: int, t, side: str, H: float) -> str:
    svg = Svg(CARD_W, H, alt_for(p))
    x0 = 0 if side == "left" else CARD_GAP / 2
    w = CARD_W - CARD_GAP / 2
    panel(svg, t, x0, 0, w, H)
    left, right = x0 + CARD_PAD, x0 + w - CARD_PAD
    card_icon(svg, p["icon"], left, 20, t)
    eyebrow(svg, f"Module M-{n:02d}", left + 46, 29, 9.5, t.accent)
    eyebrow(svg, p["label"], left + 46, 45, 9, t.muted)
    # Status tag and link arrow
    arrow(svg, right - 10, 31, 10, t.faint)
    status = "Live" if is_live(p) else "Source"
    tw = eyebrow_width(status, 8.5) + 16
    tx = right - 22 - tw
    color = t.accent if is_live(p) else t.muted
    svg.add(f'<rect x="{fmt(tx + .5)}" y="27.5" width="{fmt(tw - 1)}" height="17" rx="2" fill="none" '
            f'stroke="{color}" stroke-opacity=".6"/>')
    eyebrow(svg, status, tx + 8, 36, 8.5, color)
    svg.add(f'<path d="M{fmt(x0 + 1)} 70.5H{fmt(x0 + w - 1)}" stroke="{t.line}" stroke-dasharray="2 3"/>')
    bold = F["mono-bold"]
    svg.text(bold, p["name"].upper(), left - bold.lsb(p["name"].upper(), 21), 106, 21, t.ink, tracking=.02)
    taglines, y_tag, descriptions, y_desc, _ = card_text(p)
    for i, line in enumerate(taglines):
        svg.text(F["sans-medium"], line, left, y_tag + 19 * i, 13.5, t.ink)
    for i, line in enumerate(descriptions):
        svg.text(F["sans"], line, left, y_desc + 18 * i, 12.5, t.muted)
    chip_row(svg, t, left, H - CARD_PAD - 11, p["stack"], F["mono"], 10, 22, 9)
    return svg.render()


# ── Currently learning: training queue ───────────────────────────────────────

def learning(t) -> str:
    topics = CONTENT["learning"]
    W, cols, pad, row_h = 840, 2, 8, 42
    rows = math.ceil(len(topics) / cols)
    H = pad * 2 + row_h * rows
    svg = Svg(W, H, "Currently learning: " + ", ".join(topics) + ".")
    panel(svg, t, 0, 0, W, H)
    for r in range(1, rows):
        svg.add(f'<path d="M24 {pad + row_h * r}H{W - 24}" stroke="{t.line}" stroke-dasharray="2 3"/>')
    svg.add(f'<path d="M420.5 {pad + 10}V{H - pad - 10}" stroke="{t.line}"/>')
    font, size, col_w = F["sans-medium"], 13.5, (W - 56) / cols
    mm = F["mono-medium"]
    for i, topic in enumerate(topics):
        x, cy = 28 + (i // rows) * (col_w + 12), pad + row_h * (i % rows + .5)
        svg.text(mm, f"T-{i + 1:02d}", x, cy + mm.cap(10) / 2, 10, t.accent, tracking=.08)
        svg.text(F["mono"], ">", x + 44, cy + mm.cap(12) / 2, 12, t.faint)
        svg.text(font, topic, x + 60, cy + font.cap(size) / 2, size, t.ink2)
    return svg.render()


# ── Connect: comms ───────────────────────────────────────────────────────────

def button(label: str, slug: str, t, mode: str, primary: bool) -> str:
    font, size, h, pad, icon, gap = F["mono-medium"], 13, 42, 18, 16, 10
    w = math.ceil(pad * 2 + icon + gap + font.width(label, size, .02) + 12 + 9)
    svg = Svg(w, h, label)
    if primary:
        fill = t.ink if mode == "day" else t.accent
        color = "#ffffff" if mode == "day" else "#04140b"
        svg.add(f'<rect width="{w}" height="{h}" rx="4" fill="{fill}"/>')
    else:
        fill, color = t.panel, t.ink
        svg.add(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="3.5" fill="{fill}" stroke="{t.line}"/>')
        brackets(svg, .75, .75, w - 1.5, h - 1.5, 6, t.accent, .8)
    logo(svg, slug, pad, (h - icon) / 2, icon, color, fill)
    end = svg.text(font, label, pad + icon + gap, h / 2 + font.cap(size) / 2, size, color, tracking=.02)
    arrow(svg, pad + icon + gap + end + 12, h / 2 - 4.5, 9, color, 1.5)
    return svg.render()


def footer(t, mode: str) -> str:
    c = CONTENT
    W, H, cx, wy = 840, 120, 420, 34
    svg = Svg(W, H, f"End of transmission. {''.join(c['day'])} {''.join(c['night'])}")
    # A signal: a carrier that swells in the middle, travelling right.
    pts = []
    for i in range(0, 401):
        x = 220 + i
        env = math.exp(-((x - cx) / 70) ** 2)
        pts.append((x, wy - 14 * env * math.sin((x - 220) / 5.2)))
    svg.add(f'<path d="M0 {wy}H220M620 {wy}H{W}" stroke="{t.line}"/>')
    svg.add(f'<path d="{polyline(pts)}" fill="none" stroke="{t.line}" stroke-width="1.2"/>')
    svg.add(f'<path d="{polyline(pts)}" pathLength="1000" fill="none" stroke="{t.stroke}" stroke-width="1.4" '
            f'stroke-dasharray="220 780"><animate attributeName="stroke-dashoffset" values="1000;0" dur="4s" '
            f'repeatCount="indefinite"/></path>')
    eyebrow(svg, "— End of transmission —", cx, 70, 9.5, t.muted, anchor="middle", tracking=.3)
    mono = F["mono"]
    day, night = "".join(c["day"]).upper(), "".join(c["night"]).upper()
    parts = [(day, t.ink if mode == "day" else t.faint), ("  ·  ", t.faint),
             (night, t.ink if mode == "night" else t.faint)]
    total = sum(mono.width(s, 10.5, .1) for s, _ in parts)
    x = cx - total / 2
    for s, color in parts:
        x += svg.text(mono, s, x, 100, 10.5, color, tracking=.1) + 10.5 * .1
    return svg.render()


# ── README ───────────────────────────────────────────────────────────────────

def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def alt_for(p) -> str:
    return f"{p['name']}: {p['tagline']}. {p['description']} Built with {', '.join(p['stack'])}."


# Image name -> file name. Each file name carries a hash of its bytes, so a changed image gets a
# new URL: GitHub's image CDN ignores query strings, so ?v= alone can keep serving an old copy.
FILES: dict[str, str] = {}


def asset_url(name: str) -> str:
    user = CONTENT["username"]
    return f"https://raw.githubusercontent.com/{user}/{user}/main/assets/{FILES[name]}"


def picture(name: str, alt: str, width: str | None = None, href: str | None = None) -> str:
    w = f' width="{width}"' if width else ""
    pic = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{asset_url(name + "-night")}">'
           f'<img alt="{escape(alt)}" src="{asset_url(name + "-day")}"{w}></picture>')
    return f'<a href="{href}">{pic}</a>' if href else pic


def themed_url(kind: str, t) -> str:
    def h(color: str) -> str:
        return color.lstrip("#")
    user = CONTENT["username"]
    if kind == "streak":
        return (f"https://streak-stats.demolab.com/?user={user}&card_width=1010&background={h(t.panel)}"
                f"&border={h(t.line)}&stroke={h(t.line)}&ring={h(t.accent)}&fire={h(t.accent)}"
                f"&currStreakNum={h(t.ink)}&sideNums={h(t.ink)}&currStreakLabel={h(t.accent)}"
                f"&sideLabels={h(t.muted)}&dates={h(t.faint)}&border_radius=4")
    colors = (f"&bg_color={h(t.panel)}&border_color={h(t.line)}&title_color={h(t.ink)}"
              f"&text_color={h(t.muted)}&icon_color={h(t.accent)}&ring_color={h(t.accent)}&border_radius=4")
    if kind == "langs":
        return (f"https://github-readme-stats.vercel.app/api/top-langs/?username={user}&layout=compact"
                f"&langs_count=8&card_width=495&custom_title=Language%20telemetry{colors}")
    return (f"https://github-readme-stats.vercel.app/api?username={user}&show_icons=true&card_width=495"
            f"&line_height=24&custom_title=GitHub%20telemetry{colors}")


def live_picture(kind: str, alt: str, width: str) -> str:
    day, night = (themed_url(kind, SimpleNamespace(**THEMES[m])) for m in ("day", "night"))
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{escape(night)}">'
            f'<img alt="{alt}" src="{escape(day)}" width="{width}"></picture>')


def readme() -> str:
    c = CONTENT
    out = ["<!-- Generated by build.py: edit CONTENT there, then run `python3 build.py`. -->", ""]

    def section(n: int):
        label, sub = SECTIONS[n - 1]
        out.extend(["<br>", "", picture(f"section-{n}", f"{label} ({sub})", "100%"), ""])

    out += [picture("banner", f"{c['name']}: {c['role']}. {c['fields']}.", "100%"), ""]
    links = " &nbsp; ".join(f'<a href="{url}"><code>{name.upper()}</code></a>' for name, url in c["links"])
    out += [f'<p align="center">{links}</p>', ""]

    section(1)
    out += [picture("about", "Crew manifest. " + " ".join(
        f"{label}: {plain(text)}" for label, text in c["about"]), "100%"), ""]

    section(2)
    out += [picture("stack", "Stack. " + " ".join(f"{g}: {', '.join(items)}." for g, items in c["stack"]),
                    "100%"), ""]

    section(3)
    f = c["featured"]
    out += [picture("featured", alt_for(f), "100%", f["url"]), ""]
    cards = [picture(f"project-{slug(p['name'])}", alt_for(p), "50%", p["url"]) for p in c["projects"]]
    for i in range(0, len(cards), 2):
        out += ["".join(cards[i:i + 2]), ""]  # no whitespace: the gap is drawn inside the cards
    if c.get("more"):
        out += ["<details>", "<summary><code>MORE MODULES</code></summary>", ""]
        out += [f"- **[{name}]({url})**: {text}" for name, url, text in c["more"]]
        out += ["", "</details>", ""]

    section(4)
    out += [f'<p align="center">{live_picture("stats", "GitHub stats", "49%")} '
            f'{live_picture("langs", "Most used languages", "49%")}</p>', "",
            f'<p align="center">{live_picture("streak", "Contribution streak", "98.5%")}</p>', ""]

    section(5)
    out += [picture("learning", "Currently learning: " + ", ".join(c["learning"]) + ".", "100%"), ""]

    section(6)
    site, linkedin = c["site"], c["linkedin"]
    out += [f'<p align="center"><a href="{site[1]}">{picture("button-site", site[0])}</a>'
            f'&nbsp;&nbsp;<a href="{linkedin[1]}">{picture("button-linkedin", linkedin[0])}</a></p>', "",
            picture("footer", f"End of transmission. {''.join(c['day'])} {''.join(c['night'])}", "100%"), ""]
    return "\n".join(out)


# ── Build ────────────────────────────────────────────────────────────────────

def main():
    for key, path in FONT_FILES.items():
        F[key] = Font(key, fetch(path))
    ASSETS.mkdir(exist_ok=True)
    c = CONTENT
    H = card_height()
    keep = set()
    for mode, values in THEMES.items():
        t = SimpleNamespace(**values)
        files = {
            "banner": banner(t, mode),
            "about": about(t),
            "stack": stack(t),
            "featured": featured(t, mode),
            "learning": learning(t),
            "button-site": button(c["site"][0], "globe", t, mode, primary=True),
            "button-linkedin": button(c["linkedin"][0], "linkedin", t, mode, primary=False),
            "footer": footer(t, mode),
        }
        for n, (label, sub) in enumerate(SECTIONS, 1):
            files[f"section-{n}"] = section_header(n, label, sub, t)
        for i, p in enumerate(c["projects"]):
            files[f"project-{slug(p['name'])}"] = card(p, i + 2, t, "left" if i % 2 == 0 else "right", H)
        for name, svg in files.items():
            version = hashlib.sha1(svg.encode()).hexdigest()[:8]
            path = ASSETS / f"{name}-{mode}.{version}.svg"
            path.write_text(svg, encoding="utf-8")
            FILES[f"{name}-{mode}"] = path.name
            keep.add(path.name)
    # Drop images left over from projects or sections that no longer exist.
    for old in ASSETS.glob("*.svg"):
        if old.name not in keep:
            old.unlink()
    (ROOT / "README.md").write_text(readme(), encoding="utf-8")
    size = sum((ASSETS / n).stat().st_size for n in keep)
    print(f"Wrote README.md and {len(keep)} images to assets/ ({size // 1024} KB).")


if __name__ == "__main__":
    main()
