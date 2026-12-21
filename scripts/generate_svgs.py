#!/usr/bin/env python3
"""Generate the profile SVGs and a local preview (stdlib only, deterministic).

    python scripts/generate_svgs.py

Writes assets/*.svg and _preview.html. Numbers on the project cards come from
the READMEs of the linked repositories: change them there first, then here.

Most of the profile is plain Markdown. Only the name, the link buttons and the cards are images. Each has a dark and a light version, which the README picks with
<picture>, in GitHub's own text and border colors. They are drawn at their real
size, so the text inside is as large as the text around it.

GitHub shows these files through <img>, so there are no scripts, hover states or
web fonts. The logos in icons.json are from Simple Icons (CC0).
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ICONS = json.loads((ROOT / "scripts" / "icons.json").read_text(encoding="utf-8"))

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
BUDGET = 0.60  # worst-case advance in em, for overflow checks

THEMES = {
    "dark": dict(text="#F0F6FC", muted="#9198A1", border="#3D444D", accent="#6CA4E8", rest="#626C78", on="#0D1117", open="#3FB950"),
    "light": dict(text="#1F2328", muted="#59636E", border="#D1D9E0", accent="#2C6CB8", rest="#8C96A2", on="#FFFFFF", open="#1A7F37"),
    # Readable on both backgrounds, for the one picture that is chosen by screen width.
    "any": dict(text="#768390", muted="#768390", border="#6E778180", accent="#2F7AD9", rest="#6E7781", on="#FFFFFF"),
}


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


class Svg:
    def __init__(self, width, height, label, theme, pad=20):
        self.width, self.height, self.label, self.pad = width, height, label, pad
        self.c = THEMES[theme]
        self.parts, self.css = [], ""

    def add(self, markup):
        self.parts.append(markup)

    def text(self, x, y, text, size, color="muted", bold=False, anchor="start", pin=None):
        """One line of text. Raises if it could leave the card in the widest fallback font.
        `pin` fixes the rendered width instead."""
        width = pin or len(text) * BUDGET * size
        left = {"start": x, "middle": x - width / 2, "end": x - width}[anchor]
        if left < 0 or left + width > self.width - self.pad / 2 + 0.01:
            raise ValueError(f"{self.label}: {text!r} needs {left:.0f}-{left + width:.0f} of {self.width}")
        extra = (' font-weight="600"' if bold else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "")
        extra += f' textLength="{num(pin)}"' if pin else ""
        self.add(f'<text x="{num(x)}" y="{num(y)}" font-size="{num(size)}" fill="{self.c[color]}"{extra}>{escape(text)}</text>')

    def rule(self, x1, y, x2):
        self.add(f'<path d="M{num(x1)} {num(y)}H{num(x2)}" stroke="{self.c["border"]}"/>')

    def render(self):
        w, h = self.width, self.height
        body = "\n  ".join(self.parts)
        label = escape(self.label, {'"': "&quot;"})
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">
  <style>text {{ font-family: {SANS}; }} {self.css}</style>
  {body}
</svg>
"""


# --- the name ---------------------------------------------------------------

def letter(char, x, y, h):
    """One capital, `h` tall, with its top left at (x, y). Returns its path and width."""
    t = 0.165 * h
    w = {"F": 0.56, "A": 0.80, "H": 0.69, "D": 0.72}[char] * h
    if char == "F":
        shape = [[(0, 0), (w, 0), (w, t), (t, t), (t, h * 0.43), (w * 0.9, h * 0.43), (w * 0.9, h * 0.43 + t), (t, h * 0.43 + t), (t, h), (0, h)]]
    elif char == "H":
        a, b = (h - t) / 2, (h + t) / 2
        shape = [[(0, 0), (t, 0), (t, a), (w - t, a), (w - t, 0), (w, 0), (w, h), (w - t, h), (w - t, b), (t, b), (t, h), (0, h)]]
    elif char == "A":
        k, top, bar = t * 1.1, t * 0.62, h * 0.61
        lean = (w / 2 - top) / h
        inner = lambda at: k + (h - at) * lean  # x of the inside edge of the left leg at a height
        peak, low = h - (w / 2 - k) / lean, bar + t * 0.9
        shape = [[(0, h), (w / 2 - top, 0), (w / 2 + top, 0), (w, h), (w - k, h), (w - inner(low), low), (inner(low), low), (k, h)],
                 [(w / 2, peak), (w - inner(bar), bar), (inner(bar), bar)]]
    else:
        r, s = h / 2, h / 2 - t
        q = lambda *v: " ".join(num(n) for n in v)
        return (f"M{q(x, y)}H{num(x + w - r)}A{q(r, r)} 0 0 1 {q(x + w - r, y + h)}H{num(x)}z"
                f"M{q(x + t, y + t)}V{num(y + h - t)}H{num(x + w - r)}A{q(s, s)} 0 0 0 {q(x + w - r, y + t)}z"), w
    return "".join("M" + "L".join(f"{num(x + px)} {num(y + py)}" for px, py in ring) + "z" for ring in shape), w


def name(theme):
    """ABU and ANSARI in small capitals around a large FAHAD, so the full name reads once."""
    height, top, gap = 96, 34, 0.15
    x, paths = 1, []
    for char in "FAHAD":
        path, w = letter(char, x, top, height)
        paths.append(path)
        x += w + (0.035 if char == "F" else gap) * height  # the first A tucks under the F
    right = x - gap * height
    svg = Svg(418, 164, "Abu Fahad Ansari", theme, pad=0)  # as wide as a card, so the columns below line up
    svg.add(f'<path d="{"".join(paths)}" fill="{svg.c["text"]}" fill-rule="evenodd"/>')
    svg.text(1, 14, "ABU", 14, "text", bold=True, pin=46)
    svg.rule(62, 9.5, right)
    svg.text(right, 160, "ANSARI", 14, "text", bold=True, pin=92, anchor="end")
    svg.rule(1, 155.5, right - 108)
    return svg


# --- the intro and its links -------------------------------------------------

FOCUS = [("eye", "Real-time vision"), ("mic", "Voice AI"), ("sql", "Low-latency data")]


def intro(theme):
    """Beside the name: the role, three fields that light up in turn, and what is open."""
    role, study, status = "AI/ML and backend engineer", "Computer science at NIT Warangal, class of 2027", "Open to 2027 SWE and AI/ML roles"
    svg = Svg(418, 164, f"{role}. {', '.join(label for _, label in FOCUS)}. {study}. {status}.", theme)
    c = svg.c
    svg.add(f'<rect x="0.5" y="0.5" width="417" height="163" rx="6" fill="none" stroke="{c["border"]}"/>')
    svg.text(20, 32, role, 17, "text", bold=True)
    svg.text(20, 53, study, 12.5)
    for i, (icon, label) in enumerate(FOCUS):
        x = 20 + i * 132
        for look, ink in (("", c["muted"]), (f' class="glow" style="animation-delay:{i * 2}s" opacity="0"', c["accent"])):
            svg.add(f'<g{look}><g transform="translate({x} 70) scale(0.8333)">{DRAWN[icon].format(ink=ink)}</g></g>')
        svg.text(x, 110, label, 12.5, "text", bold=True)
    svg.rule(20, 124, 398)
    svg.add(f'<circle class="ping" cx="25" cy="143.5" r="4.5" fill="{c["open"]}" opacity="0"/><circle cx="25" cy="143.5" r="4.5" fill="{c["open"]}"/>')
    svg.text(39, 148, status, 13, "text", bold=True)
    svg.css = (".glow { animation: glow 6s linear infinite; } @keyframes glow { 0%, 40%, 100% { opacity: 0; } 8%, 30% { opacity: 1; } } "
               ".ping { transform-box: fill-box; transform-origin: center; animation: ping 2.4s ease-out infinite; } "
               "@keyframes ping { 0% { opacity: 0.6; transform: scale(1); } 70%, 100% { opacity: 0; transform: scale(2.6); } } "
               "@media (prefers-reduced-motion: reduce) { .glow, .ping { animation: none; } }")
    return svg


BUTTONS = {"resume": ("rag", "Resume", 96), "linkedin": ("linkedin", "LinkedIn", 103), "email": ("mail", "Email", 83)}


def button(key, theme):
    """A link drawn as a button. The resume is the main one, so it is solid."""
    icon, label, width = BUTTONS[key]
    svg = Svg(width, 36, label, theme, pad=8)
    main = key == "resume"
    look = f'fill="{svg.c["accent"]}"' if main else f'fill="none" stroke="{svg.c["border"]}"'
    svg.add(f'<rect x="0.5" y="0.5" width="{width - 1}" height="35" rx="6" {look}/>')
    svg.add(f'<g transform="translate(11 10) scale(0.6667)">{DRAWN[icon].format(ink=svg.c["on" if main else "text"])}</g>')
    svg.text(33, 22.8, label, 13.5, "on" if main else "text", bold=True)
    return svg


# --- project cards ----------------------------------------------------------

# A chart is a title and two rows: (label, amount from 0 to 1, value). The second row is the result.
# QWERTY counts clips, so its rows are (label, how many, out of, value).
PROJECTS = {
    "qwerty": dict(
        name="QWERTY", field="Computer vision", about="Find incidents in video by describing them",
        chart="CCTV test, 8 public clips", dots=[("Incidents found", 6, 6, "6 of 6"), ("False alarms", 1, 8, "1")],
        tools="YOLO-World · ByteTrack · PyTorch",
        back=["You describe the event in plain words", "Local rules check every frame for it", "A vision model confirms it, with timestamps"]),
    "aura": dict(
        name="Aura", field="Voice AI", about="A voice agent you can interrupt mid-sentence",
        chart="Time to first audio, approximate", bars=[("Stages in sequence", 1, "3,000 ms"), ("Streamed by clause", 500 / 3000, "<500 ms")],
        tools="FastAPI · Deepgram · Llama 3 · Cartesia",
        back=["Turns speech into text as you talk", "Speaks each clause as soon as it is written", "Stops the moment you interrupt"]),
    "pulsestack": dict(
        name="PulseStack CDP", field="Data systems", about="Customer data platform, 11M-row warehouse",
        chart="Audience query, 1M events, p50", bars=[("No indexes", 1, "153.4 ms"), ("Partitioned, indexed", 3.67 / 153.43, "3.67 ms")],
        tools="PostgreSQL · Redis · Apache Pinot · DuckDB",
        back=["Saves each customer event in PostgreSQL", "Streams it to Pinot for live analytics", "Finds matching customers in milliseconds"]),
    "autoquest": dict(
        name="AutoQuest", field="Robotics", about="Vision-language-action stack for a robot arm",
        chart="Unsafe paths, CPU test, small fallback policy", bars=[("Raw policy output", 1, "100%"), ("After safety filter", 0, "0%")],
        tools="SmolVLA · ONNX Runtime · Unity · ESP32",
        back=["Learns from VR and simulation demos", "Turns camera view and words into arm moves", "Filters unsafe moves before the arm acts"]),
}


def card(key, theme):
    """A project card. It turns over by itself, because a README cannot react to a click: the front has
    the result, the back how it works in three steps. Without motion only the front shows."""
    p = PROJECTS[key]
    rows = p.get("bars") or [(label, value) for label, _, _, value in p["dots"]]
    svg = Svg(418, 204, f"{p['name']}: {p['about']}. {p['chart']}: " + ", ".join(f"{r[0]} {r[-1]}" for r in rows) + ". " + ". ".join(p["back"]) + ".", theme)
    svg.add('<g class="front">')
    svg.add(f'<rect x="0.5" y="0.5" width="417" height="203" rx="6" fill="none" stroke="{svg.c["border"]}"/>')
    svg.text(20, 34, p["name"], 17, "accent", bold=True)
    svg.text(398, 34, p["field"], 12.5, anchor="end")
    svg.text(20, 58, p["about"], 13.5, "text")
    svg.text(20, 93, p["chart"], 12)
    left, length = 158, 150
    for i in range(2):
        y, color = 118 + i * 25, ("rest", "accent")[i]
        if "dots" in p:
            label, count, total, value = p["dots"][i]
            color = ("accent", "rest")[i]
            for n in range(total):
                fill = f'fill="{svg.c[color]}"' if n < count else f'fill="none" stroke="{svg.c["border"]}" stroke-width="1.5"'
                svg.add(f'<circle cx="{left + 5 + n * 16}" cy="{y - 4.5}" r="{5 if n < count else 4.25}" {fill}/>')
            end, strong = left + 8 * 16, i == 0
        else:
            label, amount, value = p["bars"][i]
            w, strong = amount * length, i == 1
            r = min(4, w / 2)
            if w:
                svg.add(f'<path d="M{left} {y - 10}h{num(w - r)}a{num(r)} {num(r)} 0 0 1 {num(r)} {num(r)}v{num(11 - 2 * r)}'
                        f'a{num(r)} {num(r)} 0 0 1 -{num(r)} {num(r)}h-{num(w - r)}z" fill="{svg.c[color]}"/>')
            end = left + w
        svg.text(20, y, label, 12.5, "text")
        svg.text(end + 9, y, value, 12.5, "text", bold=strong)
    if "bars" in p:
        svg.add(f'<path d="M{left} 104v45" stroke="{svg.c["muted"]}"/>')
    svg.rule(20, 163, 398)
    svg.text(20, 185, p["tools"], 12)
    svg.add('</g><g class="back" opacity="0">')
    svg.add(f'<rect x="0.5" y="0.5" width="417" height="203" rx="6" fill="none" stroke="{svg.c["border"]}"/>')
    svg.text(20, 34, p["name"], 17, "accent", bold=True)
    svg.text(398, 34, "How it works", 12.5, anchor="end")
    svg.add(f'<path d="M30 77v12M30 109v12" stroke="{svg.c["rest"]}" stroke-width="1.5"/>')
    for i, step in enumerate(p["back"]):
        y = 71 + i * 32
        svg.add(f'<circle cx="30" cy="{y - 4.5}" r="9.5" fill="none" stroke="{svg.c["accent"]}" stroke-width="1.5"/>')
        svg.text(30, y - 0.5, str(i + 1), 11.5, "accent", bold=True, anchor="middle")
        svg.text(50, y, step, 13.5, "text")
    svg.rule(20, 163, 398)
    svg.text(20, 185, "View the code", 12.5, "accent", bold=True)
    svg.add(f'<path d="M382 180.5h14m-5-5l5 5-5 5" fill="none" stroke="{svg.c["accent"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g>')
    # 14 s: 6.3 s on each side and 0.7 s to turn. The cards turn one after another.
    edge, flat = "transform: scale(0, 0.94);", "transform: none;"
    leave, land = "animation-timing-function: cubic-bezier(0.5, 0, 0.9, 0.5);", "animation-timing-function: cubic-bezier(0.1, 0.5, 0.5, 1);"
    svg.css = (f".front, .back {{ transform-origin: 209px 102px; animation: front 14s {num(list(PROJECTS).index(key) * 0.3)}s infinite; }} .back {{ animation-name: back; }} "
               f"@keyframes front {{ 0%, 45% {{ opacity: 1; {flat} {leave} }} 47.5% {{ opacity: 1; {edge} }} 47.51%, 97.49% {{ opacity: 0; {edge} }} 97.5% {{ opacity: 1; {edge} {land} }} 100% {{ opacity: 1; {flat} }} }} "
               f"@keyframes back {{ 0%, 47.49% {{ opacity: 0; {edge} }} 47.5% {{ opacity: 1; {edge} {land} }} 50%, 95% {{ opacity: 1; {flat} {leave} }} 97.5% {{ opacity: 1; {edge} }} 97.51%, 100% {{ opacity: 0; {edge} }} }} "
               "@media (prefers-reduced-motion: reduce) { .front, .back { animation: none; } }")
    return svg


# --- how each project works -------------------------------------------------

# name, what it is, its steps, and which step makes the difference
FLOWS = [
    ("QWERTY", "Video search", ["Video", "YOLO-World", "ByteTrack", "Fast rules", "VLM check", "Timestamps"], 3),
    ("Aura", "Voice agent", ["Microphone", "Silero VAD", "Deepgram", "Llama 3", "Clause buffer", "Voice reply"], 4),
    ("PulseStack", "Data platform", ["Events", "PostgreSQL", "Outbox relay", "Redpanda", "Apache Pinot", "Dashboard"], 1),
    ("AutoQuest", "Robot arm", ["Quest VR", "Unity", "SmolVLA", "ONNX Runtime", "Safety filter", "Arm moves"], 4),
]


def flows(theme, small=False):
    """A pipeline diagram per project. A run flows through it, from the input to the output, then starts again.
    The small version is for phones: it wraps the steps onto two rows."""
    width, head, row = (418, 46, 134) if small else (840, 46, 66)
    w, h, gap = (114, 30, 18) if small else (103, 30, 15)
    height = head + row * len(FLOWS)
    svg = Svg(width, height, "How each project works. " + " ".join(f"{name}: {', '.join(steps)}." for name, _, steps, _ in FLOWS), theme)
    c = svg.c
    svg.add(f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="6" fill="none" stroke="{c["border"]}"/>')
    svg.text(20, 28, "From input to output", 12.5)
    svg.add(f'<rect x="{width - 88}" y="18" width="12" height="12" rx="3" fill="{c["accent"]}"/>')
    svg.text(width - 69, 28, "Key step", 12.5, pin=49)
    for n, (name, kind, steps, star) in enumerate(FLOWS):
        y = head + n * row
        svg.rule(0.5, y, width - 0.5)
        if small:
            svg.text(20, y + 28, name, 15, "text", bold=True)
            svg.text(398, y + 28, kind, 12.5, anchor="end")
            spots = [(20 + i % 3 * (w + gap), y + 42 + i // 3 * (h + 16)) for i in range(6)]
        else:
            svg.text(20, y + 30, name, 14, "text", bold=True)
            svg.text(20, y + 48, kind, 11.5)
            spots = [(820 - 6 * w - 5 * gap + i * (w + gap), y + (row - h) / 2) for i in range(6)]
        for i in range(5):
            (x0, y0), (x1, y1) = spots[i], spots[i + 1]
            if y0 == y1:
                link = f"M{num(x0 + w + 1)} {num(y0 + h / 2)}H{num(x1 - 1)}"
            else:  # wrap: down, back to the left, down
                link = f"M{num(x0 + w / 2)} {num(y0 + h + 1)}v7H{num(x1 + w / 2)}V{num(y1 - 1)}"
            svg.add(f'<path d="{link}" fill="none" stroke="{c["rest"]}" stroke-width="1.5"/>'
                    f'<path class="run l{i} r{n}" d="{link}" pathLength="1" fill="none" stroke="{c["accent"]}" stroke-width="2.5" stroke-dasharray="1 2" opacity="0"/>')
        for i, (step, (x, top)) in enumerate(zip(steps, spots)):
            hot = i == star
            solid = c["accent"] if hot else "#57606A" if small else None  # solid blocks read well on any background
            look = f'fill="{solid}"' if solid else f'fill="{c["rest"]}" fill-opacity="0.12" stroke="{c["border"]}"'
            svg.add(f'<rect x="{num(x)}" y="{num(top)}" width="{w}" height="{h}" rx="6" {look}/>')
            if hot:  # already solid, so a ring appears around it
                svg.add(f'<rect class="run ring r{n}" x="{num(x - 3)}" y="{num(top - 3)}" width="{w + 6}" height="{h + 6}" rx="9" fill="none" stroke="{c["accent"]}" stroke-width="1.5" opacity="0"/>')
            else:
                svg.add(f'<rect class="run b{i} r{n}" x="{num(x)}" y="{num(top)}" width="{w}" height="{h}" rx="6" fill="{c["accent"]}" fill-opacity="{0.45 if small else 0.28}" stroke="{c["accent"]}" opacity="0"/>')
            svg.text(x + w / 2, top + 19.5, step, 12.5, "on" if solid else "text", bold=hot, anchor="middle")
    # One run takes 6.5 s: fill a step, cross the link, fill the next, hold at the output, fade.
    # The key step sits at a different place in one row, so its ring gets its own timing there.
    at = lambda seconds: f"{num(seconds / 6.5 * 100)}%"
    rules, clock, begins = [], 0.2, []
    for i in range(6):
        begins.append(clock)
        rules.append(f"@keyframes b{i} {{ 0%, {at(clock)} {{ opacity: 1; transform: scaleX(0); }} {at(clock + 0.45)}, {at(5.4)} {{ opacity: 1; transform: none; }} {at(6)}, 100% {{ opacity: 0; transform: none; }} }}")
        clock += 0.45
        if i < 5:
            cross = 0.45 if small and i == 2 else 0.2  # the wrap to the second row is longer
            rules.append(f"@keyframes l{i} {{ 0%, {at(clock)} {{ opacity: 1; stroke-dashoffset: 1; }} {at(clock + cross)}, {at(5.4)} {{ opacity: 1; stroke-dashoffset: 0; }} {at(6)}, 100% {{ opacity: 0; stroke-dashoffset: 0; }} }}")
            clock += cross
    for star in sorted({flow[3] for flow in FLOWS}):
        rules.append(f"@keyframes k{star} {{ 0%, {at(begins[star])} {{ opacity: 0; }} {at(begins[star] + 0.45)}, {at(5.4)} {{ opacity: 1; }} {at(6)}, 100% {{ opacity: 0; }} }}")
    names = [f".{kind}{i} {{ animation-name: {kind}{i}; }}" for kind, count in (("b", 6), ("l", 5)) for i in range(count)]
    names += [f".ring.r{n} {{ animation-name: k{flow[3]}; }}" for n, flow in enumerate(FLOWS)]
    delays = [f".r{n} {{ animation-delay: {num(n * 0.25)}s; }}" for n in range(len(FLOWS))]
    svg.css = " ".join([".run { animation: 6.5s linear infinite; transform-box: fill-box; transform-origin: left; }", *names, *delays, *rules,
                        "@media (prefers-reduced-motion: reduce) { .run { animation: none; } }"])
    return svg


# --- experience and honors --------------------------------------------------

# Newest first: (year, lane, title, detail, optional line about the work). Lane 0 is the degree. The club branches off to its left, jobs to its right.
ROLES = [
    ("Next", 0, "Open to 2027 roles", "SWE or AI/ML"),
    ("2026", 2, "AVEVA", "AI/ML Intern", "RAG memory scoring, +20% context accuracy"),
    ("2025", 2, "Amazon ML Summer School", "Selected, top 3,000 nationwide"),
    ("2024", 1, "Software Development Club", "Executive Member, ongoing"),
    ("2023", 0, "NIT Warangal", "Computer science, class of 2027"),
]


def experience(theme):
    """Experience drawn like a git graph. A light climbs it from 2023 to what is next: it splits where a
    branch leaves and carries on where the branch joins again. Without motion the whole graph is lit."""
    svg = Svg(418, 322, "Experience. " + ". ".join(f"{role[0]}: {', '.join(role[2:])}" for role in ROLES) + ".", theme)
    c, lanes = svg.c, (54, 32, 76)
    svg.add(f'<rect x="0.5" y="0.5" width="417" height="321" rx="6" fill="none" stroke="{c["border"]}"/>')
    rows, y = [], 42
    for role in ROLES:
        rows.append(y)
        y += 54 + 19 * (len(role) - 4)  # a role with a line about the work is taller
    main, club, work = lanes
    # One climb takes 9 s: 4 s up, a hold with everything lit, then a fade. Time follows height, so
    # lights on different lanes reach a join together.
    at = lambda seconds: f"{num(seconds / 9 * 100)}%"
    when = lambda y: 0.2 + (rows[4] - y) / (rows[4] - rows[0]) * 4
    line, rules = 'fill="none" stroke-width="2.5"', []

    def animate(kind, frames):
        rules.append(f"@keyframes g{len(rules)} {{ {frames} }}")
        return f'class="{kind}" style="animation-name:g{len(rules) - 1}"'

    def appear(y):
        return animate("run", f"0%, {at(when(y))} {{ opacity: 0; }} {at(when(y) + 0.25)}, {at(7.8)} {{ opacity: 1; }} {at(8.4)}, 100% {{ opacity: 0; }}")

    def lane(d, low, high, color):
        """A dim line, and a lit one that draws itself from height `low` up to `high`."""
        look = animate("run", f"0%, {at(when(low))} {{ opacity: 1; stroke-dashoffset: 1; }} {at(when(high))}, {at(7.8)} {{ opacity: 1; stroke-dashoffset: 0; }} {at(8.4)} {{ opacity: 0; stroke-dashoffset: 0; }} 100% {{ opacity: 0; stroke-dashoffset: 1; }}")
        dim = "" if color == "rest" else ' stroke-opacity="0.35"'
        svg.add(f'<path d="{d}" {line} stroke="{c[color]}"{dim}/>')
        lit.append(f'<path {look} d="{d}" pathLength="1" stroke-dasharray="1 2" {line} stroke="{c["accent"]}"/>')

    def ahead(d, low, color):
        """Dotted: still to come."""
        dotted = f'{line} stroke-linecap="round" stroke-dasharray="0.1 6"'
        dim = "" if color == "rest" else ' stroke-opacity="0.35"'
        svg.add(f'<path d="{d}" {dotted} stroke="{c[color]}"{dim}/>')
        lit.append(f'<path {appear(low)} d="{d}" {dotted} stroke="{c["accent"]}"/>')

    lit = []
    lane(f"M{main} {rows[4]}V69", rows[4], 69, "rest")
    ahead(f"M{main} 62V50", 69, "rest")
    lane(f"M{main} {rows[3] + 28}C{main} {rows[3] + 12} {club} {rows[3] + 16} {club} {rows[3]}", rows[3] + 28, rows[3], "accent")
    lane(f"M{club} {rows[3]}V80", rows[3], 80, "accent")
    ahead(f"M{club} 73C{club} 56 {main - 18} 56 {main - 9} 49", 76, "accent")
    for y in rows[1:3]:
        lane(f"M{main} {y + 25}C{main} {y + 10} {work} {y + 15} {work} {y}", y + 25, y, "accent")
        lane(f"M{work} {y}C{work} {y - 15} {main} {y - 10} {main} {y - 25}", y, y - 25, "accent")
    svg.parts += lit
    for (year, lane_no, title, *details), y in zip(ROLES, rows):
        x = lanes[lane_no]
        # the ring that spreads from a point as the light reaches it
        ripple = animate("run ripple", f"0%, {at(when(y))} {{ opacity: 0; transform: scale(1); }} {at(when(y) + 0.1)} {{ opacity: 0.8; transform: scale(1); }} {at(when(y) + 0.9)}, 100% {{ opacity: 0; transform: scale(2); }}")
        svg.add(f'<circle {ripple} cx="{x}" cy="{y}" r="6" fill="none" stroke="{c["accent"]}" stroke-width="1.5" opacity="0"/>')
        if year == "Next":
            svg.add(f'<circle cx="{x}" cy="{y}" r="6" fill="none" stroke="{c["accent"]}" stroke-width="2.5"/>'
                    f'<circle {appear(y)} cx="{x}" cy="{y}" r="2.5" fill="{c["accent"]}"/>')
        else:
            svg.add(f'<circle cx="{x}" cy="{y}" r="6" fill="{c["rest"]}"/><circle {appear(y)} cx="{x}" cy="{y}" r="6" fill="{c["accent"]}"/>')
        svg.text(104, y - 1, title, 15, "accent" if year == "Next" else "text", bold=True)
        for i, detail in enumerate(details):
            svg.text(104, y + 18 + i * 19, detail, 12.5 if i == 0 else 12, "muted" if i == 0 else "text")
        svg.text(398, y - 1, year, 12.5, anchor="end")
    svg.css = " ".join([".run { animation-duration: 9s; animation-timing-function: linear; animation-iteration-count: infinite; }",
                        ".ripple { transform-box: fill-box; transform-origin: center; }", *rules,
                        "@media (prefers-reduced-motion: reduce) { .run { animation: none !important; } }"])
    return svg


HONORS = [("JEE Main 2023", "2,415"), ("JEE Advanced 2023", "9,684"), ("GS India Hackathon", "231")]


def honors(theme):
    """Rank 2,415 of 1.2M+ is about 1 in 500, so: 500 dots, one of them lit."""
    svg = Svg(418, 322, "Honors. All India Ranks: " + ", ".join(f"{n} {r}" for n, r in HONORS)
              + ". The JEE Main rank is about 1 in every 500 of 1.2 million candidates.", theme)
    c, pitch, x0, y0 = svg.c, 7.56, 20, 76
    svg.add(f'<rect x="0.5" y="0.5" width="417" height="321" rx="6" fill="none" stroke="{c["border"]}"/>')
    svg.text(20, 34, "About 1 in 500", 17, "accent", bold=True)
    svg.text(20, 56, "JEE Main 2023, rank 2,415 of 1.2M+ candidates", 12.5)
    svg.add(f'<pattern id="d" x="{x0}" y="{y0}" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
            f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r="1.9" fill="{c["rest"]}" fill-opacity="0.75"/></pattern>'
            f'<rect x="{x0}" y="{y0}" width="{num(pitch * 50)}" height="{num(pitch * 10)}" fill="url(#d)"/>')
    x, y = x0 + pitch * 36.5, y0 + pitch * 3.5
    svg.add(f'<circle cx="{num(x)}" cy="{num(y)}" r="4.6" fill="{c["accent"]}"/>'
            f'<circle cx="{num(x)}" cy="{num(y)}" r="9.5" fill="none" stroke="{c["accent"]}" stroke-width="1.5"/>')
    svg.rule(20, 178, 398)
    svg.text(398, 204, "All India Rank", 12, anchor="end")
    for i, (title, rank) in enumerate(HONORS):
        svg.text(20, 233 + i * 31, title, 15, "text", bold=True)
        svg.text(398, 233 + i * 31, rank, 15, "text", bold=True, anchor="end")
    return svg


# --- stack ------------------------------------------------------------------

STACK = {
    "ai": [("LLMs and agents", [("llm", "LLMs"), ("rag", "RAG"), ("search", "Vector search"),
                                ("eye", "VLMs"), ("agent", "AI agents"), ("vectors", "Embeddings")]),
           ("Deep learning and vision", [("pytorch", "PyTorch"), ("opencv", "OpenCV"), ("onnx", "ONNX Runtime"),
                                         ("ultralytics", "YOLO"), ("picture", "OpenCLIP"), ("huggingface", "Hugging Face")])],
    "backend": [("Languages and backend", [("python", "Python"), ("cplusplus", "C++"), ("c#", "C#"),
                                           ("fastapi", "FastAPI"), ("docker", "Docker"), (".net", ".NET")]),
                ("Data", [("sql", "SQL"), ("redis", "Redis"), ("postgresql", "PostgreSQL"),
                          ("duckdb", "DuckDB"), ("snowflake", "Snowflake"), ("apache", "Apache Pinot")])],
}
# Drawn here on the same 24 x 24 grid, because they have no usable logo.
# Outlines are pairs: the part drawn as a line, the part filled in.
OUTLINES = {
    "llm": ("M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-8l-5 4.5v-4.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM7 8h10M7 12h6", ""),
    "rag": ("M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h5", ""),
    "search": ("M10.5 2.5a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM16.3 16.3l5.7 5.7", "M8 10.5a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0"),
    "eye": ("M1.5 12S5.5 5 12 5s10.5 7 10.5 7-4 7-10.5 7S1.5 12 1.5 12z", "M8.8 12a3.2 3.2 0 1 0 6.4 0a3.2 3.2 0 1 0-6.4 0"),
    "agent": ("M5 8h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2zM12 8V4M9.5 17.5h5",
              "M7.3 13a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0M13.7 13a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0M10.2 3a1.8 1.8 0 1 0 3.6 0a1.8 1.8 0 1 0-3.6 0"),
    "vectors": ("M3 2v19h19M3 21L16 8", "M14 7a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0M7 7.5a1.8 1.8 0 1 0 3.6 0a1.8 1.8 0 1 0-3.6 0M15.5 15.5a1.8 1.8 0 1 0 3.6 0a1.8 1.8 0 1 0-3.6 0"),
    "picture": ("M4 3h16a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM2.5 18l6-6 5 5 3-3 5 5", "M14.5 8a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0-3.4 0"),
    "mic": ("M12 2.5A3.5 3.5 0 0 0 8.5 6v5.5a3.5 3.5 0 0 0 7 0V6A3.5 3.5 0 0 0 12 2.5zM5 11.5a7 7 0 0 0 14 0M12 18.5v3M8.5 21.5h7", ""),
    "mail": ("M4 4.5h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2zM2.5 6.5L12 13l9.5-6.5", ""),
    "sql": ("M3.5 5v14c0 1.9 3.8 3.5 8.5 3.5s8.5-1.6 8.5-3.5V5M3.5 12c0 1.9 3.8 3.5 8.5 3.5s8.5-1.6 8.5-3.5M3.5 5a8.5 3.5 0 1 0 17 0a8.5 3.5 0 1 0-17 0", ""),
}
DRAWN = {name: f'<path d="{line}" fill="none" stroke="{{ink}}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
               + (f'<path d="{solid}" fill="{{ink}}"/>' if solid else "") for name, (line, solid) in OUTLINES.items()}
DRAWN |= {
    "linkedin": '<path d="M4 1.5h16A2.5 2.5 0 0 1 22.5 4v16a2.5 2.5 0 0 1-2.5 2.5H4A2.5 2.5 0 0 1 1.5 20V4A2.5 2.5 0 0 1 4 1.5zM5.3 9.6v9h2.8v-9zM5 6.7a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0-3.4 0M10.2 9.6v9H13v-4.7c0-1.3.6-2.1 1.7-2.1s1.5.8 1.5 2.1v4.7H19v-5.3c0-2.6-1.3-3.9-3.2-3.9-1.3 0-2.2.6-2.8 1.5V9.6z" fill="{ink}" fill-rule="evenodd"/>',
    ".net": '<mask id="net"><rect width="24" height="24" fill="#fff"/><path transform="translate(1.8 6.4) scale(0.85)" d="' + ICONS["dotnet"] + '" fill="#000" stroke="#000" stroke-width="0.5"/></mask>'
            '<rect width="24" height="24" rx="2" fill="{ink}" mask="url(#net)"/>',
    "c#": '<path d="M12 1.2l9.4 5.4v10.8L12 22.8l-9.4-5.4V6.6z" fill="none" stroke="{ink}" stroke-width="2" stroke-linejoin="round"/>'
          '<path d="M11.3 9.6a3.3 3.3 0 1 0 0 4.8M14.2 8.8v6.4M17 8.8v6.4M12.9 10.9h5.4M12.9 13.1h5.4" fill="none" stroke="{ink}" stroke-width="1.3"/>',
}


def stack(key, theme):
    """Two groups of six tools, each with its logo in the text color."""
    svg = Svg(418, 246, ". ".join(f"{group}: " + ", ".join(n for _, n in tools) for group, tools in STACK[key]) + ".", theme)
    ink = svg.c["text"]
    svg.add(f'<rect x="0.5" y="0.5" width="417" height="245" rx="6" fill="none" stroke="{svg.c["border"]}"/>')
    for g, (group, tools) in enumerate(STACK[key]):
        top = 32 + g * 116
        svg.text(20, top, group, 12.5)
        for i, (icon, title) in enumerate(tools):
            x, y = 20 + i % 3 * 116, top + 15 + i // 3 * 34
            art = DRAWN[icon].format(ink=ink) if icon in DRAWN else f'<path d="{ICONS[icon]}" fill="{ink}"/>'
            svg.add(f'<g transform="translate({x} {y}) scale(0.8333)">{art}</g>')
            svg.text(x + 29, y + 15, title, 14, "text", bold=True)
    svg.rule(20, 121, 398)
    return svg


BUILDERS = {}
for _theme in ("dark", "light"):
    BUILDERS[f"name-{_theme}"] = lambda t=_theme: name(t)
    BUILDERS[f"intro-{_theme}"] = lambda t=_theme: intro(t)
    for _key in BUTTONS:
        BUILDERS[f"{_key}-{_theme}"] = lambda k=_key, t=_theme: button(k, t)
    BUILDERS[f"experience-{_theme}"] = lambda t=_theme: experience(t)
    BUILDERS[f"stack-ai-{_theme}"] = lambda t=_theme: stack("ai", t)
    BUILDERS[f"stack-backend-{_theme}"] = lambda t=_theme: stack("backend", t)
    BUILDERS[f"flows-{_theme}"] = lambda t=_theme: flows(t)
    BUILDERS[f"honors-{_theme}"] = lambda t=_theme: honors(t)
    for _key in PROJECTS:
        BUILDERS[f"{_key}-{_theme}"] = lambda k=_key, t=_theme: card(k, t)

BUILDERS["flows-small"] = lambda: flows("any", small=True)


# --- local preview ----------------------------------------------------------

PREVIEW = """<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Profile preview</title>
<style>
  html { --bg: #0d1117; --ink: #f0f6fc; --muted: #9198a1; --line: #3d444d; --link: #4493f8; --stripe: #151b23; background: var(--bg); color: var(--ink); }
  html[data-theme="light"] { --bg: #fff; --ink: #1f2328; --muted: #59636e; --line: #d1d9e0; --link: #0969da; --stripe: #f6f8fa; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 16px; font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }
  body > button { display: block; margin: 0 auto 24px; padding: 6px 14px; font: inherit; font-size: 13px; color: inherit;
           background: transparent; border: 1px solid var(--line); border-radius: 6px; cursor: pointer; }
  .page { display: flex; gap: 24px; max-width: 1216px; margin: 0 auto; }
  aside { flex: 0 0 296px; } aside i { display: block; aspect-ratio: 1; border-radius: 50%; background: var(--line); }
  aside b { display: block; margin-top: 16px; font-size: 24px; line-height: 1.25; } aside span { font-size: 20px; color: var(--muted); }
  main { flex: 1; min-width: 0; padding: 24px; border: 1px solid var(--line); border-radius: 6px; }
  main > :last-child { margin-bottom: 0; }
  @media (max-width: 767px) { aside { display: none; } main { padding: 16px; } }
  p, table, details { margin: 0 0 16px; } h3 { margin: 24px 0 16px; font-size: 20px; line-height: 1.25; font-weight: 600; }
  img { max-width: 100%; } a { color: var(--link); } summary { cursor: pointer; }
  kbd { display: inline-block; padding: 4px 7px; font: 12px/14px ui-monospace, Consolas, monospace; vertical-align: middle; background: var(--stripe); border: 1px solid var(--line); border-radius: 6px; box-shadow: inset 0 -1px 0 var(--line); }
  table { border-spacing: 0; border-collapse: collapse; display: block; width: max-content; max-width: 100%; overflow: auto; }
  td { padding: 6px 13px; border: 1px solid var(--line); } tr:nth-child(2n) { background: var(--stripe); }
</style>
<button type="button">Switch to GitHub Light</button>
<div class="page"><aside><i></i><b>Abu Fahad Ansari</b><span>AnsFahad</span></aside>
<main>
{{README}}
</main></div>
<script>
  const root = document.documentElement, button = document.querySelector("body > button");
  const show = (theme) => {
    root.dataset.theme = theme;
    document.querySelectorAll('source[srcset*="-dark"]').forEach((s) => { s.media = theme === "dark" ? "all" : "not all"; });
    button.textContent = theme === "dark" ? "Switch to GitHub Light" : "Switch to GitHub Dark";
  };
  button.onclick = () => show(root.dataset.theme === "dark" ? "light" : "dark");
  show("dark");
</script>
</html>
"""


def main():
    ASSETS.mkdir(exist_ok=True)
    for file, build in BUILDERS.items():
        (ASSETS / f"{file}.svg").write_text(build().render(), encoding="utf-8", newline="\n")
        print(f"wrote assets/{file}.svg")
    html = (ROOT / "README.md").read_text(encoding="utf-8")
    (ROOT / "_preview.html").write_text(PREVIEW.replace("{{README}}", html), encoding="utf-8", newline="\n")
    print("wrote _preview.html")


if __name__ == "__main__":
    main()
