#!/usr/bin/env python3
"""Generate the profile SVGs and a local preview (stdlib only, deterministic).

    python scripts/generate_svgs.py

Writes assets/*.svg and _preview.html. Numbers on the project cards come from
the READMEs of the linked repositories: change them there first, then here.

GitHub shows these files through <img>, so there are no scripts, hover states or
web fonts. The markup is always the finished frame and keyframes only describe
where an element comes from, so nothing depends on an animation having run.
"""
from contextlib import contextmanager
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

CARD, PANEL, BORDER, HAIRLINE = "#090B0E", "#0D1117", "#1F242D", "#1B222C"
TEXT, BODY, MUTED = "#F8FAFC", "#94A3B8", "#64748B"
SKY, LIVE = "#38BDF8", "#10B981"

EDGE = 24                       # minimum clear space at the right of a card
BUDGET = {SANS: 0.60, MONO: 0.64}  # worst-case advance in em, for overflow checks
MONO_ADVANCE = 0.6              # advance that textLength pins monospace text to

MOTION = {
    "px": """.px { animation: pixelWave 4.8s ease-in-out infinite both; }
    @keyframes pixelWave { 0%, 100% { opacity: 0.6; } 14% { opacity: 1; } 34% { opacity: 0.86; } 58% { opacity: 0.66; } 78% { opacity: 0.82; } }""",
    "enter": """.enter { animation: enter 0.45s ease-out both; }
    @keyframes enter { from { opacity: 0; transform: translateY(6px); } }""",
    "live": """.live { animation: pulse 1.8s ease-in-out infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }""",
    "cursor": """.cursor { animation: blink 1.1s steps(1, end) infinite; }
    @keyframes blink { 50% { opacity: 0; } }""",
    "lock": """.lock { transform-box: fill-box; transform-origin: center; animation: lock 2.8s ease-in-out infinite; }
    @keyframes lock { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.07); } }""",
    "scan": """.scan { animation: scan 3.6s ease-in-out infinite alternate; }
    @keyframes scan { from { transform: translateY(-15px); } to { transform: translateY(15px); } }""",
    "bar": """.bar { transform-box: fill-box; transform-origin: center; animation: bar 1.3s ease-in-out infinite alternate both; }
    @keyframes bar { from { transform: scaleY(0.35); } to { transform: scaleY(1); } }""",
    "arm": """.arm { animation: arm 3.2s ease-in-out infinite alternate; }
    @keyframes arm { from { transform: rotate(-14deg); } to { transform: rotate(18deg); } }""",
    "flow": """.flow { animation: flow 2.4s ease-in-out infinite both; }
    @keyframes flow { 0% { transform: translateX(0); opacity: 0; } 15% { opacity: 1; } 45% { transform: translateX(18px); opacity: 1; } 55%, 100% { transform: translateX(18px); opacity: 0; } }""",
    "halo": """.halo { transform-box: fill-box; transform-origin: center; animation: halo 2.2s ease-out infinite; }
    @keyframes halo { 0% { transform: scale(0.5); opacity: 0.55; } 100% { transform: scale(1.7); opacity: 0; } }""",
}


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


class Svg:
    """A rounded card on a transparent canvas."""

    def __init__(self, width, height, label, rx=10, edge=EDGE):
        self.width, self.height, self.label, self.rx = width, height, label, rx
        self.limit = width - edge
        self.parts, self.defs = [], []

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
        css += [rule for name, rule in MOTION.items() if f'class="{name}"' in body]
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


# --- hero -------------------------------------------------------------------

GLYPHS = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
}


def wordmark(svg, word, x, y, pitch=5, cell=4):
    rows = ["0".join(GLYPHS[c][r] for c in word) for r in range(7)]
    cells = "".join(
        f'<rect class="px" x="{x + c * pitch}" y="{y + r * pitch}" width="{cell}" height="{cell}" '
        f'style="animation-delay:{c * 0.045 + r * 0.06:.3f}s"/>'
        for r, row in enumerate(rows) for c, bit in enumerate(row) if bit == "1"
    )
    svg.add(f'<g fill="{TEXT}">{cells}</g>')
    return x + len(rows[0]) * pitch


def hero():
    svg = Svg(880, 242, "Abu Fahad Ansari. Real-time computer vision, streaming voice AI "
                        "and low-latency data engines.")
    svg.defs.append(
        f'<pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse">'
        f'<circle cx="8" cy="8" r="1" fill="{BODY}"/></pattern>'
    )
    svg.add('<rect x="1.5" y="1.5" width="877" height="239" rx="9.5" fill="url(#grid)" opacity="0.10"/>')

    left, right = 28, 452
    x = wordmark(svg, "FAHAD", left, 27) + 15
    svg.add(f'<rect x="{x}" y="32" width="{right - x}" height="24" rx="12" fill="{LIVE}" '
            f'fill-opacity="0.08" stroke="{LIVE}" stroke-opacity="0.35"/>')
    svg.dot(x + 14, 44)
    svg.text(x + 24, 47.5, "OPEN TO ROLES · NITW '27 · EX-AVEVA", 9.5, TEXT, MONO, limit=right - 5)

    svg.text(left, 100, "Abu Fahad Ansari", 26, TEXT, bold=True, limit=right)
    svg.text(left, 124, "Building real-time computer vision,", 13, limit=right)
    svg.text(left, 143, "streaming voice AI, and low-latency data engines.", 13, limit=right)

    for i, (value, label) in enumerate([
        ("2.54 ms", "Redis Cache p50"),
        ("100", "Voice Sessions"),
        ("AIR 2,415", "JEE Main (0.2%)"),
    ]):
        x = left + i * 145
        svg.panel(x, 162, 134, 54)
        svg.text(x + 13, 185, value, 17, SKY, MONO, bold=True, limit=x + 128)
        svg.text(x + 13, 203, label, 10, MUTED, MONO, limit=x + 128)

    svg.panel(474, 26, 378, 190, rx=8)
    svg.label_text(488, 47, "ACTIVE SYSTEMS")
    svg.text(838, 47, "github.com/AnsFahad", 10, MUTED, MONO, anchor="end")
    for i, (name, what) in enumerate([
        ("QWERTY", "Prompt-Based Video Search"),
        ("Aura", "Streaming Voice AI · 100 sessions"),
        ("PulseStack", "OLTP/OLAP · 11M rows"),
        ("AVEVA", "6-Signal Memory Engine"),
    ]):
        y = 59 + i * 37
        with svg.enter(0.25 + i * 0.18):
            svg.add(f'<rect x="486" y="{y}" width="354" height="31" rx="5" fill="{CARD}" stroke="{HAIRLINE}"/>')
            svg.text(498, y + 19.5, "[ OK ]", 10.5, LIVE, MONO, bold=True)
            svg.text(550, y + 19.5, [(name, TEXT, True), (f" — {what}", BODY, False)], 10.5, font=MONO, limit=834)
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


# --- project cards ----------------------------------------------------------

def card_text(svg, y, category, title, title_width, summary, tools):
    """`title_width` is the title's rendered width, pinned so the arrow stays beside it."""
    svg.label_text(28, y, category, SKY, 10.5)
    svg.text(28, y + 29, title, 20, TEXT, bold=True, pin=title_width)
    svg.arrow(28 + title_width + 11, y + 26, size=9)
    svg.text(28, y + 54, summary[0], 12.5)
    svg.text(28, y + 73, summary[1], 12.5)
    svg.pills(28, y + 90, tools)


def brackets(x, y, w, h, arm):
    """Four corner brackets around a box."""
    return (f"M{x} {y + arm}V{y}H{x + arm}M{x + w - arm} {y}H{x + w}V{y + arm}"
            f"M{x + w} {y + h - arm}V{y + h}H{x + w - arm}M{x + arm} {y + h}H{x}V{y + h - arm}")


def card_qwerty():
    svg = Svg(432, 182, "QWERTY: find incidents in video from a prompt or a photo")
    card_text(svg, 41, "COMPUTER VISION", "QWERTY", 83, [
        "Finds incidents in video from a prompt or a photo.",
        "30 FPS at 1080p on a 4 GB laptop GPU.",
    ], ["YOLO-World", "ByteTrack", "OpenCLIP", "PyTorch"])
    cx, cy = 362, 50
    line = f'fill="none" stroke="{SKY}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"'
    car = (f"M{cx - 18} {cy + 10}v-9l4-2 4-9h20l4 9 4 2v9zM{cx - 14} {cy - 1}h28"
           f"M{cx - 14} {cy + 10}v4h5v-4M{cx + 9} {cy + 10}v4h5v-4")
    svg.add(f'<path d="{car}" fill="none" stroke="{BODY}" stroke-width="1.4" stroke-linejoin="round"/>')
    svg.add(f'<path d="M{cx - 44} {cy}h8M{cx + 36} {cy}h8" {line} opacity="0.5"/>')
    svg.add(f'<path class="scan" d="M{cx - 26} {cy}h52" {line} opacity="0.7"/>')
    svg.add(f'<path class="lock" d="{brackets(cx - 30, cy - 22, 60, 44, 9)}" {line}/>')
    return svg


def card_aura():
    svg = Svg(432, 182, "Aura: streaming voice agent with real-time barge-in")
    card_text(svg, 41, "VOICE AI", "Aura", 45, [
        "Streaming voice agent with real-time barge-in.",
        "Sub-500 ms first audio, 100 concurrent sessions.",
    ], ["FastAPI", "Deepgram", "Llama 3", "Cartesia"])
    for i, h in enumerate([14, 26, 38, 46, 34, 24, 12]):
        x = 330 + i * 12
        svg.add(f'<path class="bar" style="animation-delay:-{num((i * 0.37) % 1.3)}s" '
                f'd="M{x} {num(48 - h / 2)}v{h}" fill="none" stroke="{SKY}" stroke-width="1.4" stroke-linecap="round"/>')
    return svg


def card_pulsestack():
    svg = Svg(432, 182, "PulseStack CDP: real-time customer data platform")
    card_text(svg, 41, "DATA SYSTEMS", "PulseStack CDP", 145, [
        "Customer data platform with an 11M-row warehouse.",
        "3.67 ms SQL over 1M events, 2.54 ms cache (p50).",
    ], ["PostgreSQL", "Redis", "Apache Pinot", "DuckDB"])
    svg.add(f'<path d="M312 70h90" stroke="{BORDER}"/>')
    svg.add(f'<polyline points="312,30 324,34 334,28 346,44 356,40 368,56 380,53 396,61" fill="none" '
            f'stroke="{SKY}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')
    svg.add(f'<circle class="halo" cx="396" cy="61" r="6" fill="{SKY}" opacity="0.25"/>')
    svg.add(f'<circle cx="396" cy="61" r="2.6" fill="{SKY}"/>')
    return svg


def card_autoquest():
    svg = Svg(432, 182, "AutoQuest: sim-to-real vision-language-action stack for a robot arm")
    card_text(svg, 41, "ROBOTICS", "AutoQuest", 101, [
        "Vision-language-action stack for a 6-DoF arm.",
        "30 FPS UDP control; ONNX matches PyTorch to 3e-8.",
    ], ["SmolVLA", "ONNX Runtime", "Unity", "ESP32"])
    line = f'fill="none" stroke="{SKY}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"'
    joint = f'fill="{CARD}" stroke="{SKY}" stroke-width="1.4"'
    svg.add(f'<path d="M322 72h28M328 72l3-9h10l3 9M336 60L350 34" {line}/>')
    # The forearm turns about its own origin, which sits on the elbow joint.
    svg.add(f'<g transform="translate(350 34)"><g class="arm"><path d="M0 0L32 9M32 9l5-6h7M32 9l2 8 7 2" {line}/>'
            f'<circle cx="32" cy="9" r="2.6" {joint}/></g></g>')
    svg.add(f'<circle cx="336" cy="60" r="3.4" {joint}/><circle cx="350" cy="34" r="3.4" {joint}/>')
    return svg


# --- pipelines shown in the README's expandable sections ----------------------

PIPELINES = {
    "qwerty": ("QWERTY pipeline", [
        ("Video", "file or stream"), ("YOLO-World", "detect"), ("ByteTrack", "track"),
        ("Depth", "metres per box"), ("Fast rules", "every frame"), ("VLM check", "optional, async")]),
    "aura": ("Aura pipeline", [
        ("Microphone", "16 kHz PCM"), ("Silero VAD", "32 ms frames"), ("Deepgram", "streaming ASR"),
        ("Llama 3", "token stream"), ("Clause buffer", "split early"), ("Cartesia", "streaming TTS")]),
    "pulsestack": ("PulseStack CDP event path", [
        ("Events", "SDK, webhooks"), ("PostgreSQL", "partitioned"), ("Outbox relay", "no dual writes"),
        ("Redpanda", "event stream"), ("Apache Pinot", "real-time OLAP"), ("Next.js", "live funnels")]),
    "autoquest": ("AutoQuest pipeline", [
        ("Quest VR", "teleoperation"), ("Unity sim", "randomized"), ("SmolVLA", "LoRA fine-tune"),
        ("ONNX Runtime", "inference"), ("Rollout filter", "jerk, bounds"), ("ESP32", "UDP at 30 FPS")]),
}


def pipeline(name):
    label, steps = PIPELINES[name]
    svg = Svg(880, 100, f"{label}: " + ", ".join(step for step, _ in steps))
    width, gap = 117, 24.4
    for i, (step, note) in enumerate(steps):
        x = 28 + i * (width + gap)
        svg.panel(x, 24, width, 52)
        svg.text(x + width / 2, 46, step, 12, TEXT, bold=True, anchor="middle", limit=x + width - 4)
        svg.text(x + width / 2, 63, note, 9.5, BODY, MONO, anchor="middle", limit=x + width - 4)
        if i:
            svg.add(f'<path d="M{num(x - gap + 2)} 50h{num(gap - 4)}" stroke="{SKY}" stroke-width="1.4" opacity="0.35"/>')
            svg.add(f'<circle class="flow" style="animation-delay:{num(i * 0.22)}s" cx="{num(x - gap + 3)}" '
                    f'cy="50" r="2.4" fill="{SKY}"/>')
    return svg


# --- experience, stack, footer ----------------------------------------------

def experience():
    svg = Svg(880, 224, "Experience, honors and current focus")
    svg.add(f'<path d="M456 1.5v221" stroke="{BORDER}"/>')

    svg.label_text(28, 35, "EXPERIENCE")
    jobs = [
        ("2026", "AVEVA", "AI/ML Intern", "6-signal memory decay engine, GDPR cleanup & DAG dedup"),
        ("2025", "Amazon MLSS", "ML Summer School Fellow", "Selected top 3,000 nationwide"),
        ("2024–Present", "SDC NITW", "Executive Member", "Software Development Club, NIT Warangal"),
    ]
    svg.add(f'<path d="M34 66v108" stroke="{SKY}" stroke-width="1.4" opacity="0.4"/>')
    for i, (when, where, role, what) in enumerate(jobs):
        y = 70 + i * 54
        with svg.enter(0.15 + i * 0.12):
            svg.add(f'<circle cx="34" cy="{y - 4}" r="4.5" fill="{CARD}" stroke="{SKY}" stroke-width="1.6"/>')
            svg.text(54, y, [(where, TEXT, True), (f" · {role}", BODY, False)], 13, limit=346)
            svg.text(432, y, when, 10.5, MUTED, MONO, anchor="end", limit=432)
            svg.text(54, y + 19, what, 11.5, limit=432)

    svg.label_text(480, 35, "HONORS & CURRENT FOCUS")
    star = "0,-5.5 1.5,-1.8 5.4,-1.7 2.3,0.8 3.3,4.6 0,2.4 -3.3,4.6 -2.3,0.8 -5.4,-1.7 -1.5,-1.8"
    for i, (name, result) in enumerate([
        ("JEE Main 2023", "AIR 2,415 (Top 0.2% of 1.2M+)"),
        ("JEE Advanced 2023", "AIR 9,684"),
        ("GS India Hackathon", "All India Rank 231"),
        ("HackOn With Amazon", "Cleared S5 & S6 Coding Rounds"),
        ("IGNITW 2025", "Runner-up"),
    ]):
        y = 64 + i * 22
        svg.add(f'<polygon transform="translate(486 {y - 4})" points="{star}" fill="{SKY}"/>')
        svg.text(500, y, [(name, TEXT, True), (f" · {result}", BODY, False)], 11.5)
    svg.add(f'<path d="M480 167h372" stroke="{BORDER}"/>')
    svg.dot(486, 183)
    svg.text(500, 187, [("NOW", TEXT, True), (" · Training de-biased BADAS-Open crash models", BODY, False)], 11.5)
    svg.text(500, 204, "NIT Warangal", 11, MUTED)
    return svg


def stack():
    svg = Svg(880, 166, "Architecture stack")
    svg.label_text(28, 35, "ARCHITECTURE STACK")
    for i, (title, lines) in enumerate([
        ("LANGUAGES", ["Python", "C++ · C#", "SQL", "TypeScript · JavaScript"]),
        ("AI & VISION", ["PyTorch · ONNX Runtime", "YOLO-World · ByteTrack", "OpenCLIP · OpenCV", "XGBoost · Silero VAD"]),
        ("BACKEND & REAL-TIME", ["FastAPI · Asyncio", ".NET · Node.js", "WebSockets · Next.js", "Redpanda"]),
        ("DATA & INFRA", ["PostgreSQL · Redis", "Apache Pinot · DuckDB", "Snowflake · Docker", "Azure AI Search"]),
    ]):
        x = 28 + i * 212
        if i:
            svg.add(f'<path d="M{x - 18} 54v90" stroke="{BORDER}"/>')
        svg.text(x, 63, title, 10, SKY, MONO, bold=True, spacing=0.6, limit=x + 188)
        for j, line in enumerate(lines):
            svg.text(x, 85 + j * 19, line, 12.5, TEXT if j == 0 else BODY, limit=x + 188)
    return svg


def footer():
    svg = Svg(880, 46, "Open to 2027 SWE and AI/ML roles")
    message = "OPEN TO 2027 SWE / AI-ML ROLES · WARANGAL / HYDERABAD / REMOTE · EMAIL ME"
    half = len(message) * 10.5 * MONO_ADVANCE / 2
    svg.dot(440 - half - 14, 23)
    svg.text(440, 26.5, message, 10.5, BODY, MONO, anchor="middle")
    svg.add(f'<rect class="cursor" x="{num(440 + half + 8)}" y="16.5" width="7" height="13" fill="{TEXT}"/>')
    return svg


BUILDERS = {
    "hero": hero,
    "btn-linkedin": lambda: button(92, "linkedin", "LinkedIn", 45),
    "btn-email": lambda: button(75, "email", "Email", 28.5),
    "btn-resume": lambda: button(88, "resume", "Resume", 42),
    "card-qwerty": card_qwerty,
    "card-aura": card_aura,
    "card-pulsestack": card_pulsestack,
    "card-autoquest": card_autoquest,
    "experience": experience,
    "stack": stack,
    "footer": footer,
    **{f"flow-{name}": (lambda name=name: pipeline(name)) for name in PIPELINES},
}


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
  table { display: block; width: max-content; max-width: 100%; overflow: auto; margin: 0 0 16px; border-collapse: collapse; }
  th, td { padding: 6px 13px; border: 1px solid #8b949e55; text-align: left; }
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
