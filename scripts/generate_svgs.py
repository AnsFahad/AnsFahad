#!/usr/bin/env python3
"""Generate the profile SVGs and a local preview (stdlib only, deterministic).

    python scripts/generate_svgs.py

Writes assets/*.svg and _preview.html. Numbers on the project cards come from
the READMEs of the linked repositories: change them there first, then here.

GitHub shows these files through <img>, so there are no scripts, hover states or
web fonts. The markup is always the finished frame and keyframes only describe
where an element comes from, so nothing depends on an animation having run.

The 3D pictures are ray traced by scripts/render (see the README there) and
embedded, because an SVG shown through <img> cannot load other files. Moving
parts are film strips: all frames side by side, stepped with CSS.

Every panel also has a "-sm" version with larger type. The README picks it with
<picture> on narrow screens, where the wide one would be too small to read.
"""
import json
from base64 import b64encode
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
IMAGES = ROOT / "scripts" / "render" / "images"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

CARD, PANEL, BORDER, HAIRLINE = "#090B0E", "#0D1117", "#1F242D", "#1B222C"
TEXT, BODY, MUTED = "#F8FAFC", "#94A3B8", "#64748B"
SKY, LIVE = "#38BDF8", "#10B981"

EDGE = 24                       # minimum clear space at the right of a card
BUDGET = {SANS: 0.60, MONO: 0.64}  # worst-case advance in em, for overflow checks
MONO_ADVANCE = 0.6              # advance that textLength pins monospace text to

MOTION = {
    "live": """.live { animation: pulse 1.8s ease-in-out infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }""",
    "float": """.float { animation: float 1.6s ease-in-out infinite alternate; }
    @keyframes float { from { transform: translateY(2px); } to { transform: translateY(-4px); } }""",
    "scan": """.scan { animation: scan 3s ease-in-out infinite; }
    @keyframes scan { 0%, 100% { opacity: 0.15; } 20%, 80% { opacity: 1; } }""",
    "led": """.led { animation: led 1.6s steps(1, end) infinite; }
    @keyframes led { 0% { opacity: 0.85; } 45% { opacity: 0; } }""",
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
        self.parts, self.defs, self.css, self.sprites = [], [], [], set()

    def add(self, markup):
        self.parts.append(markup)

    def image(self, name, x, y, w, h, extra=""):
        data = b64encode((IMAGES / f"{name}.webp").read_bytes()).decode()
        self.add(f'<image x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}"{extra} '
                 f'href="data:image/webp;base64,{data}"/>')

    def photo(self, name):
        """A render that fills the card, with its moving parts. Returns the named points in it."""
        info = json.loads((IMAGES / f"{name}.json").read_text(encoding="utf-8"))
        w, h = self.width, self.height
        self.defs.append(f'<clipPath id="card"><rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="{self.rx - 0.5}"/></clipPath>')
        self.add('<g clip-path="url(#card)">')
        self.image(name, 0, 0, w, h)
        for clip in info["clips"]:
            (x, y, cw, ch), n, part = clip["crop"], clip["frames"], clip["name"]
            # A loop steps past its last frame back to the first. A swing stops on both ends and reverses.
            last, steps, mode = (n, f"steps({n})", "") if clip["loop"] else (n - 1, f"steps({n}, jump-none)", " alternate")
            self.css.append(f".film-{part} {{ animation: film-{part} 2.2s {steps} infinite{mode}; }}\n"
                            f"    @keyframes film-{part} {{ to {{ transform: translateX(-{last * cw}px); }} }}")
            self.add(f'<svg x="{x}" y="{y}" width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}"><g class="film-{part}">')
            self.image(f"{name}.{part}", 0, 0, cw * n, ch, ' preserveAspectRatio="none"')
            self.add("</g></svg>")
        self.add("</g>")
        return info["marks"]

    def cube(self, cx, cy, size, tone="sky"):
        """A small rendered cube, about `size` wide, centered on a point."""
        name = f"cube-{tone}"
        box = size * 1.2
        if name not in self.sprites:
            self.sprites.add(name)
            data = b64encode((IMAGES / f"{name}.webp").read_bytes()).decode()
            self.defs.append(f'<symbol id="{name}" viewBox="0 0 40 40"><image width="40" height="40" href="data:image/webp;base64,{data}"/></symbol>')
        self.add(f'<use href="#{name}" x="{num(cx - box / 2)}" y="{num(cy - box / 2)}" width="{num(box)}" height="{num(box)}"/>')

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
        self.defs.append('<linearGradient id="cap" x2="0" y2="1"><stop stop-color="#9BE1FF"/><stop offset="0.12" stop-color="#4CC4FA"/>'
                         '<stop offset="1" stop-color="#22A6E6"/></linearGradient><linearGradient id="skirt" x2="0" y2="1">'
                         '<stop offset="0.6" stop-color="#0A6EA3"/><stop offset="1" stop-color="#064A70"/></linearGradient>')
        self.add(f'<rect {box} y="{num(y + 4)}" fill="url(#skirt)"/>')
        self.add(f'<g class="press"><rect {box} y="{num(y)}" fill="url(#cap)"/>')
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


# --- overlays on the renders ------------------------------------------------

def detection(svg, marks):
    """Corner brackets around the car, like an object detector draws."""
    xs, ys = zip(*(marks[f"car{i}"] for i in range(4)))
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 3
    k = (x1 - x0) * 0.22
    svg.add(f'<path class="scan" d="M{num(x0)} {num(y0 + k)}v-{num(k)}h{num(k)}M{num(x1 - k)} {num(y0)}h{num(k)}v{num(k)}'
            f'M{num(x1)} {num(y1 - k)}v{num(k)}h-{num(k)}M{num(x0 + k)} {num(y1)}h-{num(k)}v-{num(k)}" '
            f'fill="none" stroke="{LIVE}" stroke-width="1.4"/>')


def blinking(svg, marks, r):
    """Switch some of the rendered rack lights off and on."""
    spots = [p for name, p in sorted(marks.items()) if name.startswith("led")]
    for i, (x, y) in enumerate(spots):
        svg.add(f'<circle class="led" style="animation-delay:-{num(i * 5 % 8 * 0.2)}s" cx="{x}" cy="{y}" r="{num(r)}" fill="#05070A"/>')


def traffic(svg, marks, r):
    """Points of light that run along the roads into the hub."""
    svg.defs.append(f'<radialGradient id="spark"><stop stop-color="#F0FBFF"/><stop offset="0.25" stop-color="#7DD3FC"/>'
                    f'<stop offset="1" stop-color="{SKY}" stop-opacity="0"/></radialGradient>')
    for i, road in enumerate(("north", "east", "south")):
        (x0, y0), (x1, y1) = marks[f"{road}0"], marks[f"{road}1"]
        svg.css.append(f".{road} {{ animation: {road} 2.4s ease-in infinite; }}\n    @keyframes {road} {{ 0% {{ opacity: 0; }} 15%, 85% {{ opacity: 1; }} "
                       f"100% {{ transform: translate({num(x1 - x0)}px, {num(y1 - y0)}px); opacity: 0; }} }}")
        svg.add(f'<circle class="{road}" style="animation-delay:-{num(i * 0.8)}s" cx="{x0}" cy="{y0}" r="{r}" fill="url(#spark)"/>')


def sign(svg, x, y, name, size):
    w = len(name) * size * BUDGET[MONO] + 18
    svg.add(f'<rect x="{num(x - w / 2)}" y="{num(y - 10)}" width="{num(w)}" height="20" rx="5" '
            f'fill="{CARD}" fill-opacity="0.85" stroke="{BORDER}"/>')
    svg.text(x, y + size * 0.36, name, size, TEXT, MONO, bold=True, anchor="middle", limit=x + w / 2 - 6)


# --- hero -------------------------------------------------------------------

KPIS = [("2.54 ms", "Redis Cache p50"), ("100", "Voice Sessions"), ("AIR 2,415", "JEE Main (0.2%)")]
HERO_LABEL = ("Abu Fahad Ansari. Real-time computer vision, streaming voice AI and low-latency data engines. "
              "An isometric world with one station for each project.")


def status_pill(svg, x, y, size):
    text = "OPEN TO ROLES · NITW CSE '27 · EX-AVEVA"
    w = len(text) * size * BUDGET[MONO] + 38
    svg.add(f'<rect x="{x}" y="{y}" width="{num(w)}" height="26" rx="13" fill="{LIVE}" fill-opacity="0.08" '
            f'stroke="{LIVE}" stroke-opacity="0.35"/>')
    svg.dot(x + 15, y + 13)
    svg.text(x + 26, y + 13 + size * 0.36, text, size, TEXT, MONO, limit=x + w - 8)


def hero(small=False):
    svg = Svg(432, 634, HERO_LABEL) if small else Svg(880, 360, HERO_LABEL)
    marks = svg.photo("hero-sm" if small else "hero")
    traffic(svg, marks, 7 if small else 6)
    detection(svg, marks)
    blinking(svg, marks, 1.2)
    if small:
        status_pill(svg, 28, 146, 12)
        svg.text(28, 216, "Abu Fahad Ansari", 34, TEXT, bold=True)
        svg.text(28, 246, "Real-time computer vision, voice AI", 17)
        svg.text(28, 270, "and low-latency data engines.", 17)
        for x, y, name in ((262, 330, "QWERTY"), (84, 316, "PULSESTACK"), (350, 362, "AURA"), (216, 607, "AUTOQUEST")):
            sign(svg, x, y, name, 12)
        return svg
    status_pill(svg, 28, 138, 10)
    svg.text(28, 202, "Abu Fahad Ansari", 30, TEXT, bold=True)
    svg.text(28, 227, "Building real-time computer vision,", 13.5)
    svg.text(28, 246, "streaming voice AI, and low-latency data engines.", 13.5, limit=470)
    for i, (value, label) in enumerate(KPIS):
        x = 28 + i * 138
        svg.panel(x, 270, 128, 54)
        svg.text(x + 12, 293, value, 17, SKY, MONO, bold=True, limit=x + 124)
        svg.text(x + 12, 311, label, 10, BODY, MONO, limit=x + 124)
    for x, y, name in ((700, 34, "QWERTY"), (500, 70, "PULSESTACK"), (806, 84, "AURA"), (672, 314, "AUTOQUEST")):
        sign(svg, x, y, name, 9.5)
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
        name="QWERTY", width=83, field="COMPUTER VISION",
        tagline="search video by describing what happened",
        stat=("30 FPS", "1080p on a laptop GPU"), about="Finds incidents in video from a prompt or a photo.",
        tools=["YOLO-World", "ByteTrack", "OpenCLIP", "PyTorch"],
        steps=[("Video", "file or stream"), ("YOLO-World", "detect"), ("ByteTrack", "track"),
               ("Depth", "metres per box"), ("Fast rules", "every frame"), ("VLM check", "optional, async")],
        scores=[("30 FPS", "1080p on an RTX 3050 laptop"), ("6 / 6", "CCTV incidents found, 8 clips"),
                ("IN TRAINING", "Dashcam search, not reliable yet")]),
    "aura": dict(
        name="Aura", width=45, field="VOICE AI",
        tagline="a voice agent you can interrupt",
        stat=("<500 ms", "to first audio"), about="A voice agent you can interrupt mid-sentence.",
        tools=["FastAPI", "Deepgram", "Llama 3", "Cartesia"],
        steps=[("Microphone", "16 kHz PCM"), ("Silero VAD", "32 ms frames"), ("Deepgram", "streaming ASR"),
               ("Llama 3", "token stream"), ("Clause buffer", "split early"), ("Cartesia", "streaming TTS")],
        scores=[("<500 ms", "to first audio"), ("100", "concurrent voice sessions"),
                ("32 ms", "voice checks, so you can cut in")]),
    "pulsestack": dict(
        name="PulseStack CDP", width=145, field="DATA SYSTEMS",
        tagline="audience queries that stay fast as events grow",
        stat=("41.8x", "faster audience query"), about="Customer data platform with an 11M-row warehouse.",
        tools=["PostgreSQL", "Redis", "Apache Pinot", "DuckDB"],
        steps=[("Events", "SDK, webhooks"), ("PostgreSQL", "partitioned"), ("Outbox relay", "no dual writes"),
               ("Redpanda", "event stream"), ("Apache Pinot", "real-time OLAP"), ("Next.js", "live funnels")],
        scores=[("41.8x", "faster: 153.43 ms to 3.67 ms p50"), ("2.54 ms", "cached preview, was 144.33 ms"),
                ("14.7x", "smaller: 2.42 GiB to 168 MiB")]),
    "autoquest": dict(
        name="AutoQuest", width=101, field="ROBOTICS",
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


def station(svg, key, small=False):
    marks = svg.photo(f"card-{key}-sm" if small else f"card-{key}")
    if key == "qwerty":
        detection(svg, marks)
    if key == "pulsestack":
        blinking(svg, marks, 1.8 if small else 1.1)


def card(key, small=False):
    p = PROJECTS[key]
    if small:
        svg = Svg(432, 330, f"{p['name']}: {p['about']}")
        station(svg, key, small=True)
        svg.label_text(28, 192, p["field"], SKY, 22)
        svg.text(28, 236, p["name"].split()[0], 42, TEXT, bold=True)
        svg.text(28, 280, p["stat"][0], 34, SKY, MONO, bold=True)
        svg.text(28, 309, p["stat"][1], 24, limit=420)
        return svg
    svg = Svg(432, 210, f"{p['name']}: {p['about']}")
    station(svg, key)
    svg.label_text(28, 40, f"LEVEL {level(key):02} · {p['field']}", SKY, 10)
    svg.text(28, 70, p["name"], 20, TEXT, bold=True, pin=p["width"])
    svg.arrow(28 + p["width"] + 11, 67, size=9)
    value, unit = p["stat"]
    svg.text(28, 106, value, 17, TEXT, MONO, bold=True)
    svg.text(28 + len(value) * 17 * MONO_ADVANCE + 9, 106, unit, 11.5, limit=275)
    svg.text(28, 153, p["about"], 12.5)
    svg.pills(28, 166, p["tools"])
    return svg


def tab(kicker, title, action, small=False):
    """The clickable header of an expandable section."""
    if small:
        lines = wrap(title, 33)
        svg = Svg(432, 62 + 24 * len(lines), f"{kicker}. {title}", rx=8)
        svg.cube(42, 31, 24)
        svg.label_text(64, 36, kicker, SKY, 15)
        for i, line in enumerate(lines):
            svg.text(28, 68 + i * 24, line, 19, TEXT, bold=True, limit=426)
        return svg
    svg = Svg(880, 62, f"{kicker}. {title}", rx=8)
    svg.add('<g class="float">')
    svg.cube(44, 32, 27)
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
            svg.cube(44, y, 24, "gun")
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
    marks = svg.photo("stage")
    svg.label_text(28, 36, title, SKY, 11)
    dx, dy, loop = 140, 7, 8
    spots = [(90 + i * dx, 128 - i * dy) for i in range(6)]
    svg.css.append(f".lit {{ animation: lit {loop}s linear infinite; }}\n"
                   "    @keyframes lit { 0% { opacity: 0.75; } 14%, 100% { opacity: 0; } }")
    svg.defs.append('<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.5"/></filter>')
    for i, ((x, y), (step, note)) in enumerate(zip(spots, p["steps"])):
        tile = "L".join("{} {}".format(*marks[f"tile{i}_{n}"]) for n in range(4))
        svg.add(f'<path class="lit" opacity="0" style="animation-delay:{num(i * 0.16 * loop)}s" d="M{tile}z" fill="{SKY}" filter="url(#soft)"/>')
        svg.text(x, y + 50, step, 12.5, TEXT, bold=True, anchor="middle", limit=x + 68)
        svg.text(x, y + 66, note, 9.5, BODY, MONO, anchor="middle", limit=x + 68)

    # One cube hops from platform to platform, then fades and starts again. Its shadow stays on the ground.
    end = f"transform: translate({5 * dx}px, {-5 * dy}px);"
    for name, lift in (("hop", 26), ("shade", 0)):
        frames = ["0% { transform: translate(0, 0); opacity: 1; }"]
        for i in range(5):
            mid = i + 0.5
            frames += [f"{i * 16 + 6}% {{ transform: translate({i * dx}px, {-i * dy}px); opacity: 1; }}",
                       f"{i * 16 + 11}% {{ transform: translate({num(mid * dx)}px, {num(-mid * dy - lift)}px); opacity: {1 if lift else 0.25}; }}"]
        frames += [f"80%, 92% {{ {end} opacity: 1; }}", f"98%, 100% {{ {end} opacity: 0; }}"]
        svg.css.append(f".{name} {{ animation: {name} {loop}s ease-in-out infinite; }}\n    @keyframes {name} {{ {' '.join(frames)} }}")
    x, y = spots[0]
    svg.add(f'<g class="shade"><ellipse cx="{x + 5}" cy="{y + 2}" rx="17" ry="8" fill="#000" fill-opacity="0.7" filter="url(#soft)"/></g>')
    svg.add('<g class="hop">')
    svg.cube(x, y - 10, 33, "shell")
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
        svg.photo("game-sm")
        svg.text(216, 132, title, 23, TEXT, MONO, bold=True, anchor="middle", limit=426)
        svg.text(216, 160, "Four real problems from my projects.", 17, anchor="middle")
        svg.text(216, 183, "Pick what you would do.", 17, anchor="middle")
        return svg
    svg = Svg(880, 128, f"{title}. {line}")
    svg.photo("game")
    svg.dot(32, 36.5)
    svg.label_text(44, 40, "PLAYABLE · NO SIGN-IN", SKY, 10)
    svg.text(28, 74, title, 24, TEXT, MONO, bold=True, limit=440)
    svg.text(28, 100, line, 13.5, limit=560)
    return svg


def verdict(won):
    text, tone, color = ("LEVEL CLEARED", "sky", LIVE) if won else ("TRY ANOTHER", "gun", BODY)
    svg = Svg(210 if won else 186, 44, text.capitalize(), rx=8, edge=14)
    svg.add('<g class="float">')
    svg.cube(28, 23, 24, tone)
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
            svg.cube(39, y - 7, 21)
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
        svg.cube(37, y - 4, 19, "sky" if i == 0 else "gun")
        svg.text(58, y, [(where, TEXT, True), (f" · {role}", BODY, False)], 13, limit=350)
        svg.text(432, y, when, 10.5, MUTED, MONO, anchor="end", limit=432)
        svg.text(58, y + 19, what, 11.5, limit=432)
    svg.label_text(480, 36, "HONORS · ACHIEVEMENTS UNLOCKED", SKY)
    for i, (name, result, _) in enumerate(HONORS):
        y = 66 + i * 22
        svg.cube(487, y - 4, 13)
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
