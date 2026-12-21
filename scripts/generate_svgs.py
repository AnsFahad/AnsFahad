#!/usr/bin/env python3
"""Generate the profile SVGs and a local preview (stdlib only, deterministic).

    python scripts/generate_svgs.py

Writes assets/*.svg and _preview.html. Numbers on the project cards come from
the READMEs of the linked repositories: change them there first, then here.

GitHub shows these files through <img>, so there are no scripts, hover states or
web fonts. The markup is always the finished frame and keyframes only describe
where an element comes from, so nothing depends on an animation having run.

Every panel also has a "-sm" version with larger type. The README picks it with
<picture> on narrow screens, where the wide one would be too small to read.
"""
from contextlib import contextmanager
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

CARD, PANEL, BORDER, HAIRLINE = "#090B0E", "#0D1117", "#1F242D", "#1B222C"
TEXT, BODY, MUTED = "#F8FAFC", "#94A3B8", "#64748B"
SKY, LIVE = "#38BDF8", "#10B981"

# Isometric materials: top face, left face, right face.
SLAB = ("#151C25", "#0B1016", "#10161E")
STEEL = ("#475569", "#1E293B", "#2B384A")
DEEP = ("#0EA5E9", "#0C4A6E", "#0369A1")
GLOW = ("#BAE6FD", "#0284C7", "#38BDF8")
SNOW = ("#F8FAFC", "#94A3B8", "#CBD5E1")

EDGE = 24                       # minimum clear space at the right of a card
BUDGET = {SANS: 0.60, MONO: 0.64}  # worst-case advance in em, for overflow checks
MONO_ADVANCE = 0.6              # advance that textLength pins monospace text to

MOTION = {
    "voxel": """.voxel { animation: voxel 4.8s ease-in-out infinite both; }
    @keyframes voxel { 0%, 32%, 100% { transform: translate(0, 0); } 14% { transform: translate(-3px, 3px); } }""",
    "enter": """.enter { animation: enter 0.6s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
    @keyframes enter { from { opacity: 0; transform: translateY(16px); } }""",
    "live": """.live { animation: pulse 1.8s ease-in-out infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }""",
    "float": """.float { animation: float 1.6s ease-in-out infinite alternate; }
    @keyframes float { from { transform: translateY(2px); } to { transform: translateY(-4px); } }""",
    "beam": """.beam { animation: beam 2.6s ease-in-out infinite alternate; }
    @keyframes beam { from { opacity: 0.12; } to { opacity: 0.42; } }""",
    "led": """.led { animation: led 1.6s steps(1, end) infinite both; }
    @keyframes led { 0% { opacity: 1; } 45% { opacity: 0.15; } }""",
    "arm": """.arm { animation: arm 3.2s ease-in-out infinite alternate; }
    @keyframes arm { from { transform: rotate(-9deg); } to { transform: rotate(12deg); } }""",
    "press": """.press { animation: press 2.4s ease-in-out infinite; }
    @keyframes press { 0%, 70%, 100% { transform: translateY(0); } 80% { transform: translateY(3px); } }""",
}


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


class Svg:
    """A rounded card on a transparent canvas."""

    def __init__(self, width, height, label, rx=10, edge=EDGE):
        self.width, self.height, self.label, self.rx = width, height, label, rx
        self.limit = width - edge
        self.parts, self.defs, self.css = [], [], []

    def add(self, markup):
        self.parts.append(markup)

    @contextmanager
    def enter(self, delay):
        self.add(f'<g class="enter" style="animation-delay:{num(delay)}s">')
        yield
        self.add("</g>")

    def text(self, x, y, runs, size, fill=BODY, font=SANS, bold=False, anchor="start",
             limit=None, spacing=0, pin=None):
        """One line of text. `runs` is a string or [(text, fill, bold), ...].

        `pin` fixes the rendered width with textLength. Otherwise this raises if
        the line could pass `limit` in the widest fallback font.
        """
        if isinstance(runs, str):
            runs = [(runs, fill, bold)]
        length = sum(len(t) for t, _, _ in runs)
        budget = pin or length * (BUDGET[font] * size + spacing)
        left = {"start": x, "middle": x - budget / 2, "end": x - budget}[anchor]
        limit = self.limit if limit is None else limit
        if left + budget > limit + 0.01 or left < 0:
            raise ValueError(f"{self.label}: {runs} needs {left:.0f}-{left + budget:.0f}, limit {limit}")
        attrs = [f'x="{num(x)}" y="{num(y)}" font-size="{num(size)}"']
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if font == MONO:
            attrs.append('class="mono"')
            pin = pin or length * (MONO_ADVANCE * size + spacing)
        if pin:
            attrs.append(f'textLength="{num(pin)}"')
        spans = "".join(
            f'<tspan fill="{f}"{" font-weight=" + chr(34) + "700" + chr(34) if b else ""}>{escape(t)}</tspan>'
            for t, f, b in runs
        )
        self.add(f'<text {" ".join(attrs)}>{spans}</text>')

    def label_text(self, x, y, text, fill=MUTED, size=10, **kw):
        self.text(x, y, text, size, fill, MONO, bold=True, spacing=1, **kw)

    def panel(self, x, y, w, h, rx=6):
        self.add(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{rx}" '
                 f'fill="{PANEL}" stroke="{HAIRLINE}"/>')

    def dot(self, x, y, r=3):
        self.add(f'<circle class="live" cx="{num(x)}" cy="{num(y)}" r="{r}" fill="{LIVE}"/>')

    def arrow(self, x, y, size=8, color=SKY, width=1.6):
        """North-east arrow, drawn: the character turns into an emoji on some phones."""
        self.add(f'<path d="M{num(x)} {num(y)}l{size}-{size}m-{num(size * 0.75)} 0h{num(size * 0.75)}'
                 f'v{num(size * 0.75)}" fill="none" stroke="{color}" stroke-width="{width}" '
                 f'stroke-linecap="round" stroke-linejoin="round"/>')

    def key(self, right, y, label, size=10):
        """A keycap that presses down now and then. Its right edge is at `right`."""
        w, h = len(label) * size * BUDGET[MONO] + 24, size + 16
        box = f'x="{num(right - w)}" width="{num(w)}" height="{h}" rx="6"'
        self.add(f'<rect {box} y="{num(y + 4)}" fill="{GLOW[1]}"/>')
        self.add(f'<g class="press"><rect {box} y="{num(y)}" fill="{SKY}"/>')
        self.text(right - w / 2, y + h / 2 + size * 0.36, label, size, CARD, MONO, bold=True,
                  anchor="middle", limit=right - 6)
        self.add("</g>")

    def pills(self, x, y, names):
        for name in names:
            w = len(name) * 10 * BUDGET[MONO] + 18
            self.panel(x, y, w, 22, rx=5)
            self.text(x + w / 2, y + 14.5, name, 10, BODY, MONO, anchor="middle", limit=x + w - 6)
            x += w + 8

    def render(self):
        w, h = self.width, self.height
        body = "\n  ".join(self.parts)
        css = [f"text {{ font-family: {SANS}; }}", f".mono {{ font-family: {MONO}; }}"]
        css += [rule for name, rule in MOTION.items() if f'class="{name}"' in body] + self.css
        frame = f'x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{self.rx}"'
        defs = "\n  <defs>" + "".join(self.defs) + "</defs>" if self.defs else ""
        rules = "\n    ".join(css)
        label = escape(self.label, {'"': "&quot;"})
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">
  <style><![CDATA[
    {rules}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  ]]></style>{defs}
  <rect {frame} fill="{CARD}" stroke="{BORDER}" stroke-width="1"/>
  {body}
</svg>
"""


# --- isometric world --------------------------------------------------------

class Iso:
    """Draws boxes on a 2:1 isometric grid. x runs down-right, y down-left, z up."""

    def __init__(self, svg, ox, oy, unit):
        self.svg, self.ox, self.oy, self.u = svg, ox, oy, unit

    def at(self, x, y, z=0):
        return self.ox + (x - y) * self.u, self.oy + (x + y) * self.u / 2 - z * self.u

    def path(self, *points):
        return "M" + "L".join(f"{num(px)} {num(py)}" for px, py in (self.at(*p) for p in points))

    def face(self, points, fill, extra=""):
        self.svg.add(f'<path d="{self.path(*points)}z" fill="{fill}"{extra}/>')

    def box(self, x, y, z, w, d, h, tone):
        t, x1, y1 = z + h, x + w, y + d
        self.face([(x, y, t), (x1, y, t), (x1, y1, t), (x, y1, t)], tone[0])
        self.face([(x, y1, t), (x1, y1, t), (x1, y1, z), (x, y1, z)], tone[1])
        self.face([(x1, y1, t), (x1, y, t), (x1, y, z), (x1, y1, z)], tone[2])

    def shifted(self, dx, dy):
        ox, oy = self.at(dx, dy)
        return Iso(self.svg, ox, oy, self.u)


def cube(svg, cx, top, size, tone=GLOW):
    """A single cube: `top` is the y of its far corner."""
    Iso(svg, cx, top, size).box(0, 0, -1, 1, 1, 1, tone)


def vision(iso):
    """QWERTY: a camera tower watching a car."""
    iso.box(0.6, 0.6, 0, 0.9, 0.9, 2.7, STEEL)
    iso.box(0.3, 0.3, 2.7, 1.5, 1.5, 0.8, GLOW)
    iso.face([(1.8, 1.1, 3.1), (3.8, 1.3, 0), (3.6, 3.7, 0), (1.5, 3.7, 0)], SKY, ' class="beam"')
    iso.box(2.3, 2.1, 0, 1.1, 0.7, 0.35, SNOW)
    iso.box(2.5, 2.15, 0.35, 0.6, 0.6, 0.25, STEEL)


def voice(iso):
    """Aura: equalizer bars that rise out of the floor."""
    u, svg = iso.u, iso.svg
    svg.css.append(
        ".piston { animation: piston 1.1s ease-in-out infinite alternate both; }\n"
        f"    @keyframes piston {{ from {{ transform: translateY(0); }} to {{ transform: translateY({num(u)}px); }} }}"
    )
    for i, h in enumerate([1.5, 2.4, 3.2, 2.2, 1.4]):
        x, y, w = 0.25 + i * 0.74, 1.65, 0.56
        left, front, right = iso.at(x, y + w), iso.at(x + w, y + w), iso.at(x + w, y)
        top = left[1] - 5 * u
        svg.defs.append(
            f'<clipPath id="bar{i}"><path d="M{num(left[0])} {num(top)}V{num(left[1])}'
            f'L{num(front[0])} {num(front[1])}L{num(right[0])} {num(right[1])}V{num(top)}z"/></clipPath>'
        )
        svg.add(f'<g clip-path="url(#bar{i})"><g class="piston" style="animation-delay:-{num(i * 0.43)}s">')
        iso.box(x, y, 0, w, w, h, GLOW if i == 2 else DEEP)
        svg.add("</g></g>")


def data(iso):
    """PulseStack: server racks with activity lights."""
    for n, (x, y, floors) in enumerate([(0.3, 0.3, 6), (2.2, 0.3, 4), (0.3, 2.2, 4), (2.2, 2.2, 2)]):
        for f in range(floors):
            z, x1 = f * 0.52, x + 1.5
            iso.box(x, y, z, 1.5, 1.5, 0.42, GLOW if (n, f) == (0, 5) else STEEL)
            delay = (n * 5 + f * 3) % 8 * 0.2
            iso.face([(x1, y + 1.2, z + 0.28), (x1, y + 0.7, z + 0.28), (x1, y + 0.7, z + 0.14), (x1, y + 1.2, z + 0.14)],
                     SKY, f' class="led" style="animation-delay:-{num(delay)}s"')


def robot(iso):
    """AutoQuest: a robot arm holding a block."""
    u, svg = iso.u, iso.svg
    iso.box(2.9, 0.3, 0, 0.8, 0.8, 0.8, DEEP)
    iso.box(0.9, 0.9, 0, 2.0, 2.0, 0.45, STEEL)
    iso.box(1.4, 1.4, 0.45, 1.0, 1.0, 0.7, SNOW)
    # The arm turns about its own origin, which sits on the shoulder joint.
    sx, sy = iso.at(1.9, 1.9, 1.35)
    svg.add(f'<g transform="translate({num(sx)} {num(sy)})"><g class="arm">')
    limb = f"M0 0L{num(-0.7 * u)} {num(-1.9 * u)}L{num(1.5 * u)} {num(-2.3 * u)}"
    grip = f"M{num(1.5 * u)} {num(-2.3 * u)}v{num(0.55 * u)}"
    round_line = 'stroke-linecap="round" stroke-linejoin="round"'
    svg.add(f'<path d="{limb}" fill="none" stroke="{STEEL[0]}" stroke-width="{num(0.52 * u)}" {round_line}/>')
    svg.add(f'<path d="{limb}{grip}" fill="none" stroke="{SKY}" stroke-width="{num(0.14 * u)}" {round_line}/>')
    Iso(svg, 1.5 * u, -1.75 * u, u * 0.55).box(-0.5, -0.5, -1, 1, 1, 1, GLOW)
    svg.add("</g></g>")


STATIONS = [("QWERTY", vision, 0, 0), ("AURA", voice, 6, 0), ("PULSESTACK", data, 0, 6), ("AUTOQUEST", robot, 6, 6)]
PAD = ("#1B2530", "#0F151C", "#151D26")


def world(svg, cx, top, u, tag=9.5):
    """An island with one station per project and traffic on the roads between them."""
    iso = Iso(svg, cx, top, u)
    iso.box(0, 0, -0.7, 10, 10, 0.7, SLAB)
    for _, _, x, y in STATIONS:
        iso.box(x + 0.1, y + 0.1, 0, 3.8, 3.8, 0.14, PAD)
    svg.add(f'<path d="{iso.path((0.3, 5), (9.7, 5))}{iso.path((5, 0.3), (5, 9.7))}" stroke="{SKY}" '
            f'stroke-width="1.2" stroke-dasharray="5 6" opacity="0.4"/>')
    dx, dy = num(8.6 * u), num(4.3 * u)
    for name, sign in (("east", ""), ("west", "-")):
        svg.css.append(
            f".{name} {{ animation: {name} 5s linear infinite both; }}\n"
            f"    @keyframes {name} {{ 0% {{ transform: translate(0, 0); opacity: 0; }} 8%, 92% {{ opacity: 1; }} "
            f"100% {{ transform: translate({sign}{dx}px, {dy}px); opacity: 0; }} }}"
        )

    def station(index):
        _, draw, x, y = STATIONS[index]
        with svg.enter(0.15 + index * 0.18):
            draw(iso.shifted(x, y))

    # Back to front, so nearer things cover farther ones.
    station(0)
    for name, x, y, delay in (("east", 0.4, 4.8, 0), ("east", 0.4, 4.8, 2.5), ("west", 4.8, 0.4, 1.2), ("west", 4.8, 0.4, 3.7)):
        svg.add(f'<g class="{name}" style="animation-delay:-{delay}s">')
        iso.box(x, y, 0, 0.5, 0.5, 0.35, SNOW)
        svg.add("</g>")
    station(2)
    station(1)
    svg.add('<g class="float">')
    iso.box(4.5, 4.5, 1.7, 1, 1, 1, GLOW)
    svg.add("</g>")
    station(3)

    signs = [(cx, top - 4.1 * u), (cx + 7.3 * u, top + 1.0 * u), (cx - 6 * u, top - 0.8 * u), (cx, top + 11.7 * u)]
    for (name, *_), (x, y) in zip(STATIONS, signs):
        w = len(name) * tag * BUDGET[MONO] + 18
        svg.add(f'<rect x="{num(x - w / 2)}" y="{num(y - 10)}" width="{num(w)}" height="20" rx="5" '
                f'fill="{CARD}" stroke="{BORDER}"/>')
        svg.text(x, y + tag * 0.36, name, tag, TEXT, MONO, bold=True, anchor="middle", limit=x + w / 2 - 6)


# --- hero -------------------------------------------------------------------

GLYPHS = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
}


def wordmark(svg, word, x, y, pitch, depth=5):
    """Extruded voxel letters. Lower rows come first, so each front hides the top below it."""
    rows = ["0".join(GLYPHS[c][r] for c in word) for r in range(7)]
    s = pitch - 1
    svg.defs.append(
        f'<g id="voxel"><path d="M0 0l{depth}-{depth}h{s}l-{depth} {depth}z" fill="{GLOW[2]}"/>'
        f'<path d="M{s} 0l{depth}-{depth}v{s}l-{depth} {depth}z" fill="{GLOW[1]}"/>'
        f'<path d="M0 0h{s}v{s}H0z" fill="{TEXT}"/></g>'
    )
    for r in range(6, -1, -1):
        for c, bit in enumerate(rows[r]):
            if bit == "1":
                svg.add(f'<g class="voxel" style="animation-delay:{c * 0.045 + r * 0.06:.3f}s">'
                        f'<use href="#voxel" x="{x + c * pitch}" y="{y + r * pitch}"/></g>')


KPIS = [("2.54 ms", "Redis Cache p50"), ("100", "Voice Sessions"), ("AIR 2,415", "JEE Main (0.2%)")]
HERO_LABEL = ("Abu Fahad Ansari. Real-time computer vision, streaming voice AI and low-latency data engines. "
              "An isometric world with one station for each project.")


def dot_grid(svg):
    svg.defs.append(f'<pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse">'
                    f'<circle cx="8" cy="8" r="1" fill="{BODY}"/></pattern>')
    svg.add(f'<rect x="1.5" y="1.5" width="{svg.width - 3}" height="{svg.height - 3}" rx="9.5" '
            f'fill="url(#grid)" opacity="0.10"/>')


def status_pill(svg, x, y, size):
    text = "OPEN TO ROLES · NITW CSE '27 · EX-AVEVA"
    w = len(text) * size * BUDGET[MONO] + 38
    svg.add(f'<rect x="{x}" y="{y}" width="{num(w)}" height="26" rx="13" fill="{LIVE}" fill-opacity="0.08" '
            f'stroke="{LIVE}" stroke-opacity="0.35"/>')
    svg.dot(x + 15, y + 13)
    svg.text(x + 26, y + 13 + size * 0.36, text, size, TEXT, MONO, limit=x + w - 8)


def hero(small=False):
    if small:
        svg = Svg(432, 634, HERO_LABEL)
        dot_grid(svg)
        wordmark(svg, "FAHAD", 28, 40, 12, 6)
        status_pill(svg, 28, 146, 12)
        svg.text(28, 216, "Abu Fahad Ansari", 34, TEXT, bold=True)
        svg.text(28, 248, "Real-time computer vision, voice AI", 17)
        svg.text(28, 272, "and low-latency data engines.", 17)
        world(svg, 216, 378, 18.5, 12)
        return svg
    svg = Svg(880, 360, HERO_LABEL)
    dot_grid(svg)
    wordmark(svg, "FAHAD", 28, 46, 9)
    status_pill(svg, 28, 132, 10)
    svg.text(28, 198, "Abu Fahad Ansari", 30, TEXT, bold=True)
    svg.text(28, 224, "Building real-time computer vision,", 13.5)
    svg.text(28, 244, "streaming voice AI, and low-latency data engines.", 13.5, limit=470)
    for i, (value, label) in enumerate(KPIS):
        x = 28 + i * 138
        svg.panel(x, 268, 128, 54)
        svg.text(x + 12, 291, value, 17, SKY, MONO, bold=True, limit=x + 124)
        svg.text(x + 12, 309, label, 10, MUTED, MONO, limit=x + 124)
    world(svg, 662, 122, 18)
    return svg


# --- action buttons ---------------------------------------------------------

LINKEDIN = ("M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 "
            "2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 "
            "4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 1 1 0-4.128 2.062 2.062 0 0 1 0 "
            "4.128zM7.119 20.452H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 "
            "23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0z")
LINE_ICON = f'fill="none" stroke="{TEXT}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {
    "linkedin": f'<path transform="translate(14 11) scale(0.5833)" d="{LINKEDIN}" fill="{TEXT}"/>',
    "email": f'<path d="M14.7 12.7h13.6v10.6H14.7zM15 13.2l6.5 5.6 6.5-5.6" {LINE_ICON}/>',
    "resume": f'<path d="M16.7 11.2h6l3.6 3.6v10H16.7zM22.4 11.4v3.7h3.7M19 18.4h5M19 21.4h5" {LINE_ICON}/>',
}


def button(width, icon, label, label_width):
    """Compact on purpose: all three fit on one line in GitHub's 278px phone column."""
    svg = Svg(width, 36, label, rx=8, edge=8)
    svg.add(f'<g transform="translate(-5 0)">{ICONS[icon]}</g>')
    svg.text(28, 22.3, label, 12, TEXT, pin=label_width)
    svg.arrow(width - 14, 21, size=6, color=MUTED, width=1.4)
    return svg


# --- projects ---------------------------------------------------------------

PROJECTS = {
    "qwerty": dict(
        name="QWERTY", width=83, art=vision, field="COMPUTER VISION",
        tagline="search video by describing what happened",
        stat=("30 FPS", "1080p on a laptop GPU"), about="Finds incidents in video from a prompt or a photo.",
        tools=["YOLO-World", "ByteTrack", "OpenCLIP", "PyTorch"],
        steps=[("Video", "file or stream"), ("YOLO-World", "detect"), ("ByteTrack", "track"),
               ("Depth", "metres per box"), ("Fast rules", "every frame"), ("VLM check", "optional, async")],
        scores=[("30 FPS", "1080p on an RTX 3050 laptop"), ("6 / 6", "CCTV incidents found, 8 clips"),
                ("IN TRAINING", "Dashcam search, not reliable yet")]),
    "aura": dict(
        name="Aura", width=45, art=voice, field="VOICE AI",
        tagline="a voice agent you can interrupt",
        stat=("<500 ms", "to first audio"), about="A voice agent you can interrupt mid-sentence.",
        tools=["FastAPI", "Deepgram", "Llama 3", "Cartesia"],
        steps=[("Microphone", "16 kHz PCM"), ("Silero VAD", "32 ms frames"), ("Deepgram", "streaming ASR"),
               ("Llama 3", "token stream"), ("Clause buffer", "split early"), ("Cartesia", "streaming TTS")],
        scores=[("<500 ms", "to first audio"), ("100", "concurrent voice sessions"),
                ("32 ms", "voice checks, so you can cut in")]),
    "pulsestack": dict(
        name="PulseStack CDP", width=145, art=data, field="DATA SYSTEMS",
        tagline="audience queries that stay fast as events grow",
        stat=("41.8x", "faster audience query"), about="Customer data platform with an 11M-row warehouse.",
        tools=["PostgreSQL", "Redis", "Apache Pinot", "DuckDB"],
        steps=[("Events", "SDK, webhooks"), ("PostgreSQL", "partitioned"), ("Outbox relay", "no dual writes"),
               ("Redpanda", "event stream"), ("Apache Pinot", "real-time OLAP"), ("Next.js", "live funnels")],
        scores=[("41.8x", "faster: 153.43 ms to 3.67 ms p50"), ("2.54 ms", "cached preview, was 144.33 ms"),
                ("14.7x", "smaller: 2.42 GiB to 168 MiB")]),
    "autoquest": dict(
        name="AutoQuest", width=101, art=robot, field="ROBOTICS",
        tagline="from VR teleoperation to robot arm control",
        stat=("30 FPS", "arm control over UDP"), about="Vision-language-action stack for a 6-DoF arm.",
        tools=["SmolVLA", "ONNX Runtime", "Unity", "ESP32"],
        steps=[("Quest VR", "teleoperation"), ("Unity sim", "randomized"), ("SmolVLA", "LoRA fine-tune"),
               ("ONNX Runtime", "inference"), ("Rollout filter", "jerk, bounds"), ("ESP32", "UDP at 30 FPS")],
        scores=[("30.06 FPS", "UDP control, 60/60 packets valid"), ("2.98e-8", "max ONNX gap from PyTorch"),
                ("CPU TEST", "small fallback policy, not SmolVLA")]),
}


def level(key):
    return list(PROJECTS).index(key) + 1


def plinth(svg, cx, top, u, art):
    iso = Iso(svg, cx, top, u)
    iso.box(0, 0, -0.45, 4, 4, 0.45, SLAB)
    art(iso)


def card(key, small=False):
    p = PROJECTS[key]
    if small:
        svg = Svg(432, 330, f"{p['name']}: {p['about']}")
        plinth(svg, 216, 72, 18, p["art"])
        svg.label_text(28, 192, p["field"], SKY, 22)
        svg.text(28, 236, p["name"].split()[0], 42, TEXT, bold=True)
        svg.text(28, 280, p["stat"][0], 34, SKY, MONO, bold=True)
        svg.text(28, 309, p["stat"][1], 24, limit=420)
        return svg
    svg = Svg(432, 190, f"{p['name']}: {p['about']}")
    plinth(svg, 350, 60, 12, p["art"])
    svg.label_text(28, 40, f"LEVEL {level(key):02} · {p['field']}", SKY, 10)
    svg.text(28, 70, p["name"], 20, TEXT, bold=True, pin=p["width"])
    svg.arrow(28 + p["width"] + 11, 67, size=9)
    value, unit = p["stat"]
    svg.text(28, 101, value, 17, TEXT, MONO, bold=True)
    svg.text(28 + len(value) * 17 * MONO_ADVANCE + 9, 101, unit, 11.5, limit=292)
    svg.text(28, 131, p["about"], 12.5)
    svg.pills(28, 146, p["tools"])
    return svg


def tab(kicker, title, action, small=False):
    """The clickable header of an expandable section."""
    if small:
        lines = wrap(title, 33)
        svg = Svg(432, 62 + 24 * len(lines), f"{kicker}. {title}", rx=8)
        cube(svg, 40, 18, 12)
        svg.label_text(64, 36, kicker, SKY, 15)
        for i, line in enumerate(lines):
            svg.text(28, 68 + i * 24, line, 19, TEXT, bold=True, limit=426)
        return svg
    svg = Svg(880, 62, f"{kicker}. {title}", rx=8)
    svg.add('<g class="float">')
    cube(svg, 44, 19, 12)
    svg.add("</g>")
    svg.label_text(72, 35.5, kicker, SKY, 11)
    svg.text(172, 36, title, 14, TEXT, bold=True, limit=790)
    svg.key(852, 16, action)
    return svg


def mission(key, small=False):
    p = PROJECTS[key]
    title = f"MISSION {level(key):02} · {p['name'].upper()}"
    label = (f"{p['name']} pipeline: " + ", ".join(step for step, _ in p["steps"])
             + ". Results: " + "; ".join(f"{value} {text}" for value, text in p["scores"]))
    if small:
        svg = Svg(432, 550, label)
        svg.label_text(28, 42, title, SKY, 16)
        svg.add(f'<path d="M44 84v190" stroke="{SKY}" stroke-width="2" opacity="0.35"/>')
        svg.css.append(".drop { animation: drop 6s linear infinite; }\n"
                       "    @keyframes drop { 0% { transform: translateY(0); } 90%, 100% { transform: translateY(190px); } }")
        for i, (step, note) in enumerate(p["steps"]):
            y = 84 + i * 38
            cube(svg, 44, y - 11, 11, STEEL)
            svg.text(68, y + 6, step, 18, TEXT, bold=True, limit=250)
            svg.text(404, y + 6, note, 14, BODY, MONO, anchor="end")
        svg.add(f'<circle class="drop" cx="44" cy="84" r="5" fill="{SKY}"/>')
        for i, (value, text) in enumerate(p["scores"]):
            y = 306 + i * 76
            svg.panel(28, y, 376, 66)
            svg.text(42, y + 29, value, 22, SKY, MONO, bold=True)
            svg.text(42, y + 52, text, 16, limit=400)
        return svg

    svg = Svg(880, 288, label)
    dot_grid(svg)
    svg.label_text(28, 36, title, SKY, 11)
    u, half, dx, dy, loop = 12, 1.8, 140, 7, 8
    spots = [(90 + i * dx, 126 - i * dy) for i in range(6)]
    trail = "M" + "L".join(f"{x} {y}" for x, y in spots)
    svg.add(f'<path d="{trail}" fill="none" stroke="{SKY}" stroke-width="1.4" stroke-dasharray="4 6" opacity="0.4"/>')
    svg.css.append(f".lit {{ animation: lit {loop}s linear infinite; }}\n"
                   "    @keyframes lit { 0% { opacity: 0.9; } 14%, 100% { opacity: 0; } }")
    for i, ((x, y), (step, note)) in enumerate(zip(spots, p["steps"])):
        iso = Iso(svg, x, y, u)
        iso.box(-half, -half, -0.7, 2 * half, 2 * half, 0.7, DEEP if i == 5 else STEEL)
        iso.face([(-half, -half, 0), (half, -half, 0), (half, half, 0), (-half, half, 0)], SKY,
                 f' class="lit" opacity="0" style="animation-delay:{num(i * 0.16 * loop)}s"')
        svg.text(x, y + 50, step, 12.5, TEXT, bold=True, anchor="middle", limit=x + 68)
        svg.text(x, y + 66, note, 9.5, BODY, MONO, anchor="middle", limit=x + 68)

    # One cube hops from platform to platform, then fades and starts again.
    end = f"transform: translate({5 * dx}px, {-5 * dy}px);"
    frames = ["0% { transform: translate(0, 0); opacity: 1; }"]
    for i in range(5):
        mid = i + 0.5
        frames += [f"{i * 16 + 6}% {{ transform: translate({i * dx}px, {-i * dy}px); }}",
                   f"{i * 16 + 11}% {{ transform: translate({num(mid * dx)}px, {num(-mid * dy - 24)}px); }}"]
    frames += [f"80% {{ {end} }}", f"92% {{ {end} opacity: 1; }}", f"98%, 100% {{ {end} opacity: 0; }}"]
    svg.css.append(f".hop {{ animation: hop {loop}s ease-in-out infinite; }}\n    @keyframes hop {{ {' '.join(frames)} }}")
    svg.add('<g class="hop">')
    Iso(svg, *spots[0], u).box(-0.55, -0.55, 0, 1.1, 1.1, 1.1, SNOW)
    svg.add("</g>")

    for i, (value, text) in enumerate(p["scores"]):
        x = 28 + i * 280
        svg.panel(x, 208, 264, 56)
        svg.text(x + 14, 232, value, 17, SKY, MONO, bold=True, limit=x + 256)
        svg.text(x + 14, 251, text, 11.5, limit=x + 258)
    return svg


# --- the game ---------------------------------------------------------------

ROUNDS = [
    "An audience query takes 153 ms over 1M events. Your move?",
    "Run speech, LLM and voice in sequence and users wait 3 s. Your move?",
    "Video arrives at 30 FPS. The smart model is slow. Your move?",
    "The robot policy outputs jerky, unsafe paths. Your move?",
]


def game(small=False):
    title, line = "THINK LIKE AN ENGINEER", "Four real problems from these projects. Pick what you would do."
    if small:
        svg = Svg(432, 206, f"{title}. {line}")
        dot_grid(svg)
        x0, y0, u = 216, 34, 17
        svg.text(216, 122, title, 23, TEXT, MONO, bold=True, anchor="middle", limit=426)
        svg.text(216, 152, "Four real problems from my projects.", 17, anchor="middle")
        svg.text(216, 176, "Pick what you would do.", 17, anchor="middle")
    else:
        svg = Svg(880, 128, f"{title}. {line}")
        dot_grid(svg)
        x0, y0, u = 730, 44, 19
        svg.label_text(28, 40, "PLAYABLE · NO SIGN-IN", SKY, 10)
        svg.text(28, 74, title, 24, TEXT, MONO, bold=True, limit=440)
        svg.text(28, 100, line, 13.5, limit=560)
    for i, letter in enumerate("ABC?"):
        cx = x0 + (i - 1.5) * u * 2.5
        svg.add(f'<g class="float" style="animation-delay:-{num(i * 0.7)}s">')
        cube(svg, cx, y0, u, GLOW if letter == "?" else DEEP)
        svg.text(cx, y0 + u * 0.76, letter, u * 0.8, CARD, MONO, bold=True, anchor="middle")
        svg.add("</g>")
    return svg


def verdict(won):
    text, tone, color = ("LEVEL CLEARED", GLOW, LIVE) if won else ("TRY ANOTHER", STEEL, BODY)
    svg = Svg(210 if won else 186, 44, text.capitalize(), rx=8, edge=14)
    svg.add('<g class="float">')
    cube(svg, 28, 12, 10, tone)
    svg.add("</g>")
    svg.text(52, 27, text, 13, color, MONO, bold=True)
    return svg


# --- experience, stack, footer ----------------------------------------------

JOBS = [
    ("2026", "AVEVA", "AI/ML Intern",
     "6-signal memory decay engine, GDPR cleanup & DAG dedup", "6-signal memory decay engine"),
    ("2025", "Amazon MLSS", "ML Summer School Fellow", "Selected top 3,000 nationwide", "Top 3,000 nationwide"),
    ("2024–Present", "SDC NITW", "Executive Member",
     "Software Development Club, NIT Warangal", "Software Development Club"),
]
HONORS = [
    ("JEE Main 2023", "AIR 2,415 (Top 0.2% of 1.2M+)", "AIR 2,415"),
    ("JEE Advanced 2023", "AIR 9,684", "AIR 9,684"),
    ("GS India Hackathon", "All India Rank 231", "AIR 231"),
    ("HackOn With Amazon", "Cleared S5 & S6 Coding Rounds", "Cleared S5 & S6"),
    ("IGNITW 2025", "Runner-up", "Runner-up"),
]


def experience(small=False):
    label = "Experience, honors and current focus"
    if small:
        svg = Svg(432, 640, label)
        svg.label_text(28, 42, "EXPERIENCE", SKY, 16)
        for i, (when, where, role, _, short) in enumerate(JOBS):
            y = 82 + i * 86
            cube(svg, 38, y - 16, 9)
            svg.text(58, y, where, 20, TEXT, bold=True)
            svg.text(404, y, when, 14, MUTED, MONO, anchor="end")
            svg.text(58, y + 24, role, 16)
            svg.text(58, y + 45, short, 15, MUTED)
        svg.add(f'<path d="M28 336h376" stroke="{BORDER}"/>')
        svg.label_text(28, 372, "ACHIEVEMENTS", SKY, 16)
        for i, (name, _, short) in enumerate(HONORS):
            y = 406 + i * 31
            svg.text(28, y, name, 16, TEXT, bold=True)
            svg.text(404, y, short, 15, anchor="end")
        svg.add(f'<path d="M28 556h376" stroke="{BORDER}"/>')
        svg.dot(34, 585, 4)
        svg.text(48, 590, "CURRENT QUEST", 15, TEXT, MONO, bold=True)
        svg.text(28, 616, "Training de-biased crash models", 16)
        return svg

    svg = Svg(880, 232, label)
    svg.add(f'<path d="M456 1.5v229" stroke="{BORDER}"/>')
    svg.label_text(28, 36, "EXPERIENCE · QUEST LOG", SKY)
    svg.add(f'<path d="M37 68v112" stroke="{SKY}" stroke-width="1.4" opacity="0.4"/>')
    for i, (when, where, role, what, _) in enumerate(JOBS):
        y = 74 + i * 54
        cube(svg, 37, y - 13, 8, GLOW if i == 0 else DEEP)
        svg.text(58, y, [(where, TEXT, True), (f" · {role}", BODY, False)], 13, limit=350)
        svg.text(432, y, when, 10.5, MUTED, MONO, anchor="end", limit=432)
        svg.text(58, y + 19, what, 11.5, limit=432)
    svg.label_text(480, 36, "HONORS · ACHIEVEMENTS UNLOCKED", SKY)
    for i, (name, result, _) in enumerate(HONORS):
        y = 66 + i * 22
        cube(svg, 487, y - 9.5, 5.5)
        svg.text(504, y, [(name, TEXT, True), (f" · {result}", BODY, False)], 11.5)
    svg.add(f'<path d="M480 171h372" stroke="{BORDER}"/>')
    svg.dot(487, 189)
    svg.text(504, 192.5, "CURRENT QUEST", 10, TEXT, MONO, bold=True)
    svg.text(504, 211, "Training de-biased BADAS-Open crash models", 11.5)
    return svg


STACK = [
    ("LANGUAGES", ["Python", "C++ · C#", "SQL", "TypeScript · JavaScript"]),
    ("AI & VISION", ["PyTorch · ONNX Runtime", "YOLO-World · ByteTrack", "OpenCLIP · OpenCV", "XGBoost · Silero VAD"]),
    ("BACKEND & REAL-TIME", ["FastAPI · Asyncio", ".NET · Node.js", "WebSockets · Next.js", "Redpanda"]),
    ("DATA & INFRA", ["PostgreSQL · Redis", "Apache Pinot · DuckDB", "Snowflake · Docker", "Azure AI Search"]),
]


def stack(small=False):
    if small:
        svg = Svg(432, 594, "Tech stack")
        svg.label_text(28, 42, "TECH STACK", SKY, 16)
        for i, (title, lines) in enumerate(STACK):
            y = 78 + i * 130
            svg.text(28, y, title, 14, MUTED, MONO, bold=True)
            for j, line in enumerate(lines):
                svg.text(28, y + 25 + j * 23, line, 17, TEXT if j == 0 else BODY)
        return svg
    svg = Svg(880, 170, "Tech stack")
    svg.label_text(28, 36, "TECH STACK · LOADOUT", SKY)
    for i, (title, lines) in enumerate(STACK):
        x = 28 + i * 212
        if i:
            svg.add(f'<path d="M{x - 18} 54v94" stroke="{BORDER}"/>')
        svg.text(x, 65, title, 10, MUTED, MONO, bold=True, spacing=0.6, limit=x + 188)
        for j, line in enumerate(lines):
            svg.text(x, 88 + j * 19, line, 12.5, TEXT if j == 0 else BODY, limit=x + 188)
    return svg


def footer(small=False):
    label = "Next level: 2027 SWE or AI/ML role. Warangal, Hyderabad or remote. Email me."
    if small:
        svg = Svg(432, 170, label)
        svg.dot(34, 37, 4)
        svg.text(48, 42, "NEXT LEVEL", 15, LIVE, MONO, bold=True)
        svg.text(28, 76, "2027 SWE / AI-ML role", 24, TEXT, bold=True)
        svg.text(28, 102, "Warangal / Hyderabad / Remote", 17)
        svg.key(129, 118, "EMAIL ME", 15)
        return svg
    svg = Svg(880, 76, label)
    svg.dot(34, 30)
    svg.text(46, 33.5, "NEXT LEVEL", 10, LIVE, MONO, bold=True)
    svg.text(28, 57, [("2027 SWE / AI-ML role", TEXT, True), (" · Warangal / Hyderabad / Remote", BODY, False)], 14)
    svg.key(852, 21, "EMAIL ME", 12)
    return svg


BUILDERS = {
    "btn-linkedin": lambda: button(92, "linkedin", "LinkedIn", 45),
    "btn-email": lambda: button(75, "email", "Email", 28.5),
    "btn-resume": lambda: button(88, "resume", "Resume", 42),
    "win": lambda: verdict(True),
    "miss": lambda: verdict(False),
}


def responsive(name, build, *args):
    """Register a panel and its narrow-screen version."""
    BUILDERS[name] = lambda: build(*args)
    BUILDERS[f"{name}-sm"] = lambda: build(*args, small=True)


for _name, _build in (("hero", hero), ("game", game), ("experience", experience), ("stack", stack), ("footer", footer)):
    responsive(_name, _build)
for _key, _p in PROJECTS.items():
    responsive(f"card-{_key}", card, _key)
    responsive(f"mission-{_key}", mission, _key)
    responsive(f"tab-{_key}", tab, f"MISSION {level(_key):02}", f"{_p['name']}: {_p['tagline']}", "OPEN")
for _n, _question in enumerate(ROUNDS, 1):
    responsive(f"round-{_n}", tab, f"ROUND {_n}", _question, "PLAY")


# --- local preview ----------------------------------------------------------

PREVIEW = """<!DOCTYPE html>
<html lang="en" data-theme="dark">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Profile preview</title>
<style>
  html { background: #0d1117; color: #e6edf3; }
  html[data-theme="light"] { background: #ffffff; color: #1f2328; }
  body { margin: 0; padding: 16px; font: 16px/1.5 -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }
  button { display: block; margin: 0 auto 24px; padding: 6px 14px; font: inherit; font-size: 13px; color: inherit;
           background: transparent; border: 1px solid #8b949e; border-radius: 6px; cursor: pointer; }
  main { max-width: 896px; margin: 0 auto; }
  p { margin: 0 0 16px; }
  img { max-width: 100%; vertical-align: middle; }
  a { color: #4493f8; }
  html[data-theme="light"] a { color: #0969da; }
  details { margin: 0 0 16px; }
  summary { cursor: pointer; }
  code { font: 13.6px Consolas, monospace; padding: 0.2em 0.4em; background: #8b949e33; border-radius: 6px; }
  kbd { display: inline-block; padding: 4px 5px; font: 11px/10px Consolas, monospace; vertical-align: middle;
        background: #151b23; border: 1px solid #3d444db3; border-radius: 6px; box-shadow: inset 0 -1px 0 #3d444db3; }
  html[data-theme="light"] kbd { background: #f6f8fa; border-color: #d1d9e0b3; box-shadow: inset 0 -1px 0 #d1d9e0b3; }
  pre { margin: 0 0 16px; padding: 16px; overflow: auto; font: 13.6px/1.45 Consolas, monospace; background: #8b949e22; border-radius: 6px; }
</style>
<button type="button">Switch to GitHub Light</button>
<main>
{{README}}
</main>
<script>
  const root = document.documentElement, button = document.querySelector("button");
  button.onclick = () => {
    const light = root.dataset.theme === "dark";
    root.dataset.theme = light ? "light" : "dark";
    button.textContent = light ? "Switch to GitHub Dark" : "Switch to GitHub Light";
  };
</script>
</html>
"""


def write_preview():
    html = (ROOT / "README.md").read_text(encoding="utf-8")
    (ROOT / "_preview.html").write_text(PREVIEW.replace("{{README}}", html), encoding="utf-8", newline="\n")


def main():
    ASSETS.mkdir(exist_ok=True)
    for name, build in BUILDERS.items():
        (ASSETS / f"{name}.svg").write_text(build().render(), encoding="utf-8", newline="\n")
        print(f"wrote assets/{name}.svg")
    write_preview()
    print("wrote _preview.html")


if __name__ == "__main__":
    main()
