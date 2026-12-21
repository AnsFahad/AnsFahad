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
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
IMAGES = ROOT / "scripts" / "render" / "images"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

# Charcoal, soft white and one steel blue. Green only marks "open to roles".
CARD, BORDER, RULE = "#0F1113", "#25282D", "#33373D"
TEXT, BODY, MUTED = "#F3F2EF", "#A9ADB4", "#7F848C"
STEEL, LIVE = "#8FB0D3", "#4CAF7D"

EDGE = 24                       # minimum clear space at the right of a card
BUDGET = 0.60                   # worst-case advance in em, for overflow checks

MOTION = {
    "live": """.live { animation: pulse 2.4s ease-in-out infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }""",
    "led": """.led { animation: led 3.2s steps(1, end) infinite; }
    @keyframes led { 0% { opacity: 0.85; } 45% { opacity: 0; } }""",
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

    def image(self, name, x, y, w, h, extra=""):
        data = b64encode((IMAGES / f"{name}.webp").read_bytes()).decode()
        self.add(f'<image x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}"{extra} '
                 f'href="data:image/webp;base64,{data}"/>')

    def photo(self, name, y=0):
        """A render as wide as the card, with its moving parts."""
        info = json.loads((IMAGES / f"{name}.json").read_text(encoding="utf-8"))
        if not self.defs:
            self.defs.append(f'<clipPath id="card"><rect x="1.5" y="1.5" width="{self.width - 3}" height="{self.height - 3}" rx="{self.rx - 0.5}"/></clipPath>')
        self.add(f'<g clip-path="url(#card)"><g transform="translate(0 {y})">')
        self.image(name, 0, 0, info["width"], info["height"])
        for clip in info["clips"]:
            (x, top, cw, ch), n, part = clip["crop"], clip["frames"], clip["name"]
            # A loop steps past its last frame back to the first. A swing stops on both ends and reverses.
            last, steps, mode = (n, f"steps({n})", "") if clip["loop"] else (n - 1, f"steps({n}, jump-none)", " alternate")
            self.css.append(f".film-{part} {{ animation: film-{part} 4s {steps} infinite{mode}; }}\n"
                            f"    @keyframes film-{part} {{ to {{ transform: translateX(-{last * cw}px); }} }}")
            self.add(f'<svg x="{x}" y="{top}" width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}"><g class="film-{part}">')
            self.image(f"{name}.{part}", 0, 0, cw * n, ch, ' preserveAspectRatio="none"')
            self.add("</g></svg>")
        self.blinking(info["marks"])
        self.add("</g></g>")

    def blinking(self, marks):
        """Switch some of the rendered rack lights off and on."""
        for i, (x, y) in enumerate(p for name, p in sorted(marks.items()) if name.startswith("led")):
            self.add(f'<circle class="led" style="animation-delay:-{num(i * 5 % 8 * 0.4)}s" cx="{x}" cy="{y}" r="2" fill="#101113"/>')

    def text(self, x, y, runs, size, fill=BODY, bold=False, anchor="start", limit=None, pin=None):
        """One line of text. `runs` is a string or [(text, fill, bold), ...].

        `pin` fixes the rendered width with textLength. Otherwise this raises if
        the line could pass `limit` in the widest fallback font.
        """
        if isinstance(runs, str):
            runs = [(runs, fill, bold)]
        length = sum(len(t) for t, _, _ in runs)
        budget = pin or length * BUDGET * size
        left = {"start": x, "middle": x - budget / 2, "end": x - budget}[anchor]
        limit = self.limit if limit is None else limit
        if left + budget > limit + 0.01 or left < 0:
            raise ValueError(f"{self.label}: {runs} needs {left:.0f}-{left + budget:.0f}, limit {limit}")
        attrs = [f'x="{num(x)}" y="{num(y)}" font-size="{num(size)}"']
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if pin:
            attrs.append(f'textLength="{num(pin)}"')
        spans = "".join(
            f'<tspan fill="{f}"{" font-weight=" + chr(34) + "700" + chr(34) if b else ""}>{escape(t)}</tspan>'
            for t, f, b in runs
        )
        self.add(f'<text {" ".join(attrs)}>{spans}</text>')

    def rule(self, x1, y, x2):
        self.add(f'<path d="M{num(x1)} {num(y)}H{num(x2)}" stroke="{RULE}"/>')

    def dot(self, x, y, r=3):
        self.add(f'<circle class="live" cx="{num(x)}" cy="{num(y)}" r="{r}" fill="{LIVE}"/>')

    def arrow(self, x, y, size=8, color=STEEL, width=1.6):
        """North-east arrow, drawn: the character turns into an emoji on some phones."""
        self.add(f'<path d="M{num(x)} {num(y)}l{size}-{size}m-{num(size * 0.75)} 0h{num(size * 0.75)}'
                 f'v{num(size * 0.75)}" fill="none" stroke="{color}" stroke-width="{width}" '
                 f'stroke-linecap="round" stroke-linejoin="round"/>')

    def render(self):
        w, h = self.width, self.height
        body = "\n  ".join(self.parts)
        css = [f"text {{ font-family: {SANS}; }}"]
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


# --- hero -------------------------------------------------------------------

HERO_LABEL = ("Abu Fahad Ansari, AI/ML and backend engineer. Real-time computer vision, voice AI and low-latency data systems. "
              "Open to 2027 roles.")


def lockup(svg, left, right, above, below, size):
    """ABU and ANSARI in small capitals around the rendered FAHAD, so the full name reads once."""
    abu, ansari = size * 3.1, size * 6.3
    svg.text(left, above, "ABU", size, TEXT, pin=abu)
    svg.rule(left + abu + 14, above - size * 0.36, right)
    svg.rule(left, below - size * 0.36, right - ansari - 14)
    svg.text(right, below, "ANSARI", size, TEXT, pin=ansari, anchor="end")


def hero(small=False):
    if small:
        svg = Svg(432, 636, HERO_LABEL)
        svg.photo("hero-sm-set", 334)
        svg.photo("hero-sm")
        svg.defs.append(f'<linearGradient id="out" x2="0" y2="1"><stop stop-color="{CARD}" stop-opacity="0"/><stop offset="1" stop-color="{CARD}"/></linearGradient>')
        svg.add('<path d="M1.5 188h429v43h-429z" fill="url(#out)"/>')  # the floor ends softly under the text
        lockup(svg, 24, 388, 46, 174, 16)
        svg.text(24, 238, "AI/ML and backend engineer", 24, TEXT, bold=True)
        svg.text(24, 268, "Real-time computer vision, voice AI", 17)
        svg.text(24, 292, "and low-latency data systems.", 17)
        svg.dot(29, 326, 4)
        svg.text(42, 332, "Open to 2027 roles · NIT Warangal", 17, TEXT)
        return svg
    svg = Svg(880, 360, HERO_LABEL)
    svg.photo("hero")
    lockup(svg, 25, 340, 56, 167, 12)
    svg.text(25, 228, "AI/ML and backend engineer", 21, TEXT, bold=True, limit=430)
    svg.text(25, 254, "Real-time computer vision, voice AI", 14)
    svg.text(25, 274, "and low-latency data systems.", 14)
    svg.dot(29, 312)
    svg.text(40, 316.5, [("Open to 2027 roles", TEXT, True), (" · NIT Warangal", BODY, False)], 13)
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
        name="QWERTY", width=83, field="Computer vision", about="Find incidents in video by describing them",
        stat=("30 FPS", "1080p on a laptop GPU"), tools="YOLO-World · ByteTrack · PyTorch",
        steps=[("Video", "file or stream"), ("YOLO-World", "detect"), ("ByteTrack", "track"),
               ("Depth", "metres per box"), ("Fast rules", "every frame"), ("VLM check", "optional, async")],
        scores=[("30 FPS", "1080p on an RTX 3050 laptop"), ("6 / 6", "CCTV incidents found, 8 clips"),
                ("In training", "Dashcam search, not reliable yet")]),
    "aura": dict(
        name="Aura", width=45, field="Voice AI", about="A voice agent you can interrupt",
        stat=("<500 ms", "to first audio"), tools="FastAPI · Deepgram · Llama 3",
        steps=[("Microphone", "16 kHz PCM"), ("Silero VAD", "32 ms frames"), ("Deepgram", "streaming ASR"),
               ("Llama 3", "token stream"), ("Clause buffer", "split early"), ("Cartesia", "streaming TTS")],
        scores=[("<500 ms", "to first audio"), ("100", "concurrent voice sessions"),
                ("32 ms", "voice checks, so you can cut in")]),
    "pulsestack": dict(
        name="PulseStack CDP", width=145, field="Data systems", about="Customer data platform, 11M-row warehouse",
        stat=("41.8x", "faster audience query"), tools="PostgreSQL · Redis · Apache Pinot",
        steps=[("Events", "SDK, webhooks"), ("PostgreSQL", "partitioned"), ("Outbox relay", "no dual writes"),
               ("Redpanda", "event stream"), ("Apache Pinot", "real-time OLAP"), ("Next.js", "live funnels")],
        scores=[("41.8x", "faster: 153.43 ms to 3.67 ms p50"), ("2.54 ms", "cached preview, was 144.33 ms"),
                ("14.7x", "smaller: 2.42 GiB to 168 MiB")]),
    "autoquest": dict(
        name="AutoQuest", width=101, field="Robotics", about="Vision-language-action stack for a 6-DoF arm",
        stat=("30 FPS", "arm control over UDP"), tools="SmolVLA · ONNX Runtime · Unity",
        steps=[("Quest VR", "teleoperation"), ("Unity sim", "randomized"), ("SmolVLA", "LoRA fine-tune"),
               ("ONNX Runtime", "inference"), ("Rollout filter", "jerk, bounds"), ("ESP32", "UDP at 30 FPS")],
        scores=[("30.06 FPS", "UDP control, 60/60 packets valid"), ("2.98e-8", "max ONNX gap from PyTorch"),
                ("CPU test", "small fallback policy, not SmolVLA")]),
}


def card(key, small=False):
    p = PROJECTS[key]
    label = f"{p['name']}: {p['about']}. {' '.join(p['stat'])}."
    if small:
        svg = Svg(432, 330, label)
        svg.photo(f"card-{key}-sm")
        svg.text(28, 246, p["name"].split()[0], 40, TEXT, bold=True)
        svg.text(28, 281, p["stat"][0], 29, STEEL, bold=True)
        svg.text(28, 309, p["stat"][1], 23, limit=420)
        return svg
    svg = Svg(432, 176, label)
    svg.photo(f"card-{key}")
    svg.text(28, 48, p["name"], 20, TEXT, bold=True, pin=p["width"])
    svg.arrow(28 + p["width"] + 10, 45, size=8, color=MUTED)
    svg.text(28, 71, p["about"], 12, limit=350)
    svg.text(28, 114, p["stat"][0], 22, STEEL, bold=True)
    svg.text(28, 132, p["stat"][1], 11.5)
    svg.text(28, 154, p["tools"], 11, MUTED)
    return svg


def flow(key, small=False):
    """How a project works: its pipeline, then its measured results."""
    p = PROJECTS[key]
    label = (f"{p['name']} pipeline: " + ", ".join(step for step, _ in p["steps"])
             + ". Results: " + "; ".join(f"{value} {text}" for value, text in p["scores"]))
    node = f'fill="{CARD}" stroke="{STEEL}" stroke-width="1.6"'
    if small:
        svg = Svg(432, 498, label)
        svg.text(28, 46, p["name"], 22, TEXT, bold=True)
        svg.text(404, 46, p["field"], 16, MUTED, anchor="end")
        svg.add(f'<path d="M34 80v170" stroke="{RULE}" stroke-width="1.6"/>')
        for i, (step, note) in enumerate(p["steps"]):
            y = 80 + i * 34
            svg.add(f'<circle cx="34" cy="{y}" r="4.5" {node}/>')
            svg.text(54, y + 6, step, 17, TEXT, limit=250)
            svg.text(404, y + 6, note, 15, MUTED, anchor="end")
        svg.rule(28, 282, 404)
        for i, (value, text) in enumerate(p["scores"]):
            y = 320 + i * 60
            svg.text(28, y, value, 22, STEEL, bold=True)
            svg.text(28, y + 23, text, 16)
        return svg
    svg = Svg(880, 194, label)
    svg.text(28, 38, [(p["name"], TEXT, True), (f" · {p['field']}", MUTED, False)], 14)
    dx = 140
    svg.add(f'<path d="M34 69h{5 * dx}" stroke="{RULE}" stroke-width="1.4"/>')
    for i, (step, note) in enumerate(p["steps"]):
        x = 28 + i * dx
        svg.add(f'<circle cx="{x + 6}" cy="69" r="4" {node}/>')
        svg.text(x, 93, step, 12.5, TEXT, bold=True, limit=x + dx - 8)
        svg.text(x, 109, note, 11, MUTED, limit=x + dx - 8)
    svg.rule(28, 126, 852)
    for i, (value, text) in enumerate(p["scores"]):
        svg.text(28 + i * 280, 154, value, 16, STEEL, bold=True)
        svg.text(28 + i * 280, 171, text, 11.5, limit=28 + i * 280 + 260)
    return svg


# --- background: experience, honors, stack -----------------------------------

JOBS = [
    ("AVEVA", "AI/ML Intern", "2026"),
    ("Amazon ML Summer School", "top 3,000 nationwide", "2025"),
    ("SDC NITW", "Executive Member", "2024–now"),
]
HONORS = [("JEE Main 2023", "AIR 2,415"), ("JEE Advanced 2023", "AIR 9,684"), ("GS India Hackathon", "AIR 231")]
STACK_ROWS = [["Python", "C++", "TypeScript", "PyTorch"], ["ONNX Runtime", "OpenCV", "FastAPI", "Redis"],
              ["PostgreSQL", "Apache Pinot", "Docker"]]
STACK = sum(STACK_ROWS, [])


def background(small=False):
    label = ("Experience: " + "; ".join(", ".join(job) for job in JOBS) + ". Honors: " + "; ".join(", ".join(h) for h in HONORS)
             + ". Stack: " + ", ".join(STACK) + ".")
    if small:
        svg = Svg(432, 540, label)
        svg.text(28, 46, "Experience", 17, STEEL, bold=True)
        for i, (where, role, when) in enumerate(JOBS):
            y = 80 + i * 56
            svg.text(28, y, where, 19, TEXT, bold=True, limit=330)
            svg.text(404, y, when, 16, MUTED, anchor="end")
            svg.text(28, y + 23, role[0].upper() + role[1:], 16)
        svg.rule(28, 238, 404)
        svg.text(28, 274, "Honors", 17, STEEL, bold=True)
        for i, (name, result) in enumerate(HONORS):
            svg.text(28, 306 + i * 30, name, 18, TEXT, bold=True)
            svg.text(404, 306 + i * 30, result, 17, anchor="end")
        svg.rule(28, 390, 404)
        svg.text(28, 426, "Stack", 17, STEEL, bold=True)
        for i, row in enumerate(STACK_ROWS):
            svg.text(28, 458 + i * 27, " · ".join(row), 16)
        return svg
    svg = Svg(880, 208, label)
    svg.text(28, 40, "Experience", 12.5, STEEL, bold=True)
    for i, (where, role, when) in enumerate(JOBS):
        y = 68 + i * 25
        svg.text(28, y, [(where, TEXT, True), (f" · {role}", BODY, False)], 13, limit=410)
        svg.text(464, y, when, 12, MUTED, anchor="end")
    svg.add(f'<path d="M500 28v94" stroke="{RULE}"/>')
    svg.text(536, 40, "Honors", 12.5, STEEL, bold=True)
    for i, (name, result) in enumerate(HONORS):
        svg.text(536, 68 + i * 25, name, 13, TEXT, bold=True)
        svg.text(852, 68 + i * 25, result, 13, anchor="end")
    svg.rule(28, 144, 852)
    svg.text(28, 180, "Stack", 12.5, STEEL, bold=True)
    svg.text(92, 180, " · ".join(STACK), 11)
    return svg


BUILDERS = {
    "btn-linkedin": lambda: button(92, "linkedin", "LinkedIn", 45),
    "btn-email": lambda: button(75, "email", "Email", 28.5),
    "btn-resume": lambda: button(88, "resume", "Resume", 42),
}


def responsive(name, build, *args):
    """Register a panel and its narrow-screen version."""
    BUILDERS[name] = lambda: build(*args)
    BUILDERS[f"{name}-sm"] = lambda: build(*args, small=True)


responsive("hero", hero)
responsive("background", background)
for _key in PROJECTS:
    responsive(f"card-{_key}", card, _key)
    responsive(f"flow-{_key}", flow, _key)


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
