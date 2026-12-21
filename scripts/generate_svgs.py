#!/usr/bin/env python3
"""Generate the FAHAD.OS profile SVGs (stdlib only, deterministic).

    python scripts/generate_svgs.py

Writes assets/*.svg, then wraps README.md in _preview.html for a local check.
Edit the content in the build_* functions; layout and heights follow from it.

Every text run carries an explicit textLength, so columns land on the same
pixel whether the viewer's font is Consolas, SF Mono or Liberation Mono. A run
that would cross the right margin raises an error instead of being clipped.

Motion is CSS only, because GitHub shows these files through <img>: no scripts
and no hover. The markup always describes the finished frame and keyframes only
say where an element comes from, so a viewer without animation (or with reduced
motion on) gets the complete card.
"""
from contextlib import contextmanager
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

FONT = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, Courier, monospace"
WHITE, BODY, MUTED = "#ffffff", "#cccccc", "#777777"

FULL, HALF = 880, 432
MARGIN = 24        # minimum clear space on the left and right of every line
BAR = 32           # title bar height
LINE = 22          # baseline-to-baseline distance
TOP = BAR + 28     # first baseline
BOTTOM = 22        # space under the last baseline
ADVANCE = 0.6      # monospace glyph advance in em: 7.2px at 12px

TYPE_AT, TYPE_FOR = 0.1, 0.8    # when a command starts typing, and for how long
OUTPUT_AT, STAGGER = 0.95, 0.12  # first output row, then the gap between rows

# class -> its CSS. A file only carries the rules for the classes it uses.
MOTION = {
    "typed": """.typed { animation: type 0.8s both; }
    @keyframes type { from { width: 0; } }""",
    "fade": """.fade { animation: fade 0.35s ease-out both; }
    @keyframes fade { from { opacity: 0; } }""",
    "slide": """.slide { animation: slide 0.3s ease-out both; }
    @keyframes slide { from { opacity: 0; transform: translateX(-8px); } }""",
    "flash": """.flash { animation: flash 0.45s ease-out both; }
    @keyframes flash { 0% { opacity: 0; } 35% { opacity: 0.6; } 100% { opacity: 0; } }""",
    "px": """.px { animation: pixelWave 4.5s ease-in-out infinite both; }
    @keyframes pixelWave { 0%, 100% { opacity: 0.54; } 14% { opacity: 1; } 32% { opacity: 0.83; } 55% { opacity: 0.6; } 76% { opacity: 0.78; } }""",
    "star": """.star { animation: twinkle 3s ease-in-out infinite both; }
    @keyframes twinkle { 0%, 100% { opacity: 0.45; } 50% { opacity: 1; } }""",
    "live": """.live { animation: pulse 1.6s ease-in-out infinite; }
    @keyframes pulse { 0%, 100% { opacity: 0.2; } 50% { opacity: 1; } }""",
    "cursor": """.cursor { animation: blink 1.1s steps(1, end) infinite; }
    @keyframes blink { 50% { opacity: 0; } }""",
}


def width_of(text, size=12):
    return len(text) * size * ADVANCE


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


class Window:
    """One terminal window. `left`/`right` inset the frame inside the viewBox."""

    def __init__(self, width, title, label, left=0, right=0, beam=None, live=False):
        """`beam` is (seconds, peak opacity) of the CRT sweep; `live` adds a title dot."""
        self.width, self.title, self.label = width, title, label
        self.x0, self.x1 = left, width - right
        self.start = self.x0 + MARGIN
        self.limit = self.x1 - MARGIN
        self.beam, self.live = beam, live
        self.parts, self.clips = [], []

    @contextmanager
    def enter(self, delay, how="fade"):
        """Everything drawn inside appears together, `delay` seconds after load."""
        self.parts.append(f'<g class="{how}" style="animation-delay:{num(delay)}s">')
        yield
        self.parts.append("</g>")

    def text(self, x, y, text, fill=WHITE, size=12, bold=False, italic=False, extra=""):
        """Draw one run and return the x where it ends."""
        length = width_of(text, size)
        end = x + length
        if x < self.start - 0.01 or end > self.limit + 0.01:
            raise ValueError(
                f"{self.title}: {text!r} spans {x:.1f}-{end:.1f}, "
                f"allowed {self.start}-{self.limit}"
            )
        style = ' font-weight="700"' if bold else ""
        style += ' font-style="italic"' if italic else ""
        self.parts.append(
            f'<text x="{num(x)}" y="{num(y)}" font-size="{size}" fill="{fill}"{style}{extra} '
            f'textLength="{num(length)}">{escape(text)}</text>'
        )
        return end

    def pill(self, x, y, text, pad=6, flash=None):
        """Solid white pill, black bold text. `x` is the pill's left edge.

        The pill is already pure white, so `flash` (a delay) lights a halo around it.
        """
        width = width_of(text) + 2 * pad
        if flash is not None:
            self.parts.append(
                f'<rect class="flash" style="animation-delay:{num(flash)}s" opacity="0" '
                f'x="{num(x - 3)}" y="{num(y - 15)}" width="{num(width + 6)}" height="22" '
                f'rx="4" fill="{WHITE}"/>'
            )
        self.parts.append(
            f'<rect x="{num(x)}" y="{num(y - 12)}" width="{num(width)}" height="16" '
            f'rx="2" fill="{WHITE}"/>'
        )
        self.text(x + pad, y, text, fill="#000000", bold=True)
        return x + width

    def command(self, y, command, prompt="$", at=TYPE_AT, lasting=TYPE_FOR):
        """Prompt plus a command that types out, one clip step per character."""
        x = self.text(self.start, y, prompt, MUTED) + 7.2
        clip = f"type{len(self.clips)}"
        self.clips.append(
            f'<clipPath id="{clip}"><rect class="typed" x="{num(x)}" y="{num(y - 14)}" '
            f'width="{num(width_of(command))}" height="20" style="animation-delay:{num(at)}s;'
            f'animation-duration:{num(lasting)}s;'
            f'animation-timing-function:steps({len(command)},end)"/></clipPath>'
        )
        return self.text(x, y, command, WHITE, extra=f' clip-path="url(#{clip})"')

    def cursor(self, y, prompt=">"):
        end = self.text(self.start, y, prompt, MUTED)
        self.parts.append(
            f'<rect class="cursor" x="{num(end + 7.2)}" y="{num(y - 11)}" '
            f'width="7.2" height="14" fill="{WHITE}"/>'
        )

    def star(self, x, y, delay):
        """Twinkling five-point star in a 12px box. A shape, so no glyph fallback."""
        points = "6,0 7.6,4.2 12,4.4 8.5,7.2 9.7,11.5 6,9 2.3,11.5 3.5,7.2 0,4.4 4.4,4.2"
        self.parts.append(
            f'<polygon class="star" style="animation-delay:{num(delay)}s" '
            f'transform="translate({num(x)} {num(y - 10.5)})" '
            f'points="{points}" fill="{WHITE}"/>'
        )

    def render(self, height):
        x0, x1, h = self.x0, self.x1, height
        frame = (
            f'x="{num(x0 + 0.5)}" y="0.5" width="{num(x1 - x0 - 1)}" '
            f'height="{num(h - 1)}" rx="10"'
        )
        circles = "".join(
            f'<circle cx="{x0 + cx}" cy="16" r="4.5" fill="none" stroke="#555555"/>'
            for cx in (20, 36, 52)
        )
        middle, title_width = (x0 + x1) / 2, width_of(self.title, 11)
        if self.live:
            circles += (
                f'<circle class="live" cx="{num(middle - title_width / 2 - 10)}" cy="16" '
                f'r="3" fill="{WHITE}"/>'
            )
        # Window body below the title bar, following the rounded bottom corners.
        inside = (
            f"M{num(x0)} {BAR}H{num(x1)}V{num(h - 10)}a10 10 0 0 1-10 10"
            f"H{num(x0 + 10)}a10 10 0 0 1-10-10z"
        )
        defs, sweep, rules = list(self.clips), "", []
        if self.beam:
            seconds, peak = self.beam
            defs.append(f'<clipPath id="body"><path d="{inside}"/></clipPath>')
            defs.append(
                '<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1">'
                '<stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
                f'<stop offset="0.5" stop-color="#ffffff" stop-opacity="{peak}"/>'
                '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>'
            )
            sweep = (
                f'<g clip-path="url(#body)"><rect class="beam" x="{num(x0)}" y="{BAR - 24}" '
                f'width="{num(x1 - x0)}" height="24" fill="url(#glow)"/></g>'
            )
            rules.append(
                f".beam {{ animation: sweep {seconds}s linear infinite; }}\n"
                f"    @keyframes sweep {{ to {{ transform: translateY({num(h - BAR + 24)}px); }} }}"
            )
        body = "\n  ".join(self.parts)
        drawn = body + circles + "".join(self.clips)
        rules += [css for name, css in MOTION.items() if f'class="{name}"' in drawn]
        css = "\n    ".join(rules)
        extra_defs = "".join(f"\n    {d}" for d in defs)
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{num(h)}" viewBox="0 0 {self.width} {num(h)}" role="img" aria-label="{escape(self.label, {'"': "&quot;"})}" font-family="{FONT}">
  <style><![CDATA[
    {css}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  ]]></style>
  <defs>
    <pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#ffffff"/></pattern>{extra_defs}
  </defs>
  <rect {frame} fill="#000000"/>
  <path d="{inside}" fill="url(#scan)" opacity="0.04"/>
  {sweep}
  <path d="M{num(x0 + 1)} {BAR}.5H{num(x1 - 1)}" stroke="#1f1f1f"/>
  {circles}
  <text x="{num(middle)}" y="20" font-size="11" fill="#666666" text-anchor="middle" textLength="{num(title_width)}">{escape(self.title)}</text>
  {body}
  <rect {frame} fill="none" stroke="#262626"/>
</svg>
"""


def columns(rows, start, gap=2, pads=None):
    """Left edge of each column, from the longest cell in the one before it."""
    pads = pads or {}
    xs, x = [], start
    for i in range(len(rows[0])):
        xs.append(x)
        x += width_of(max((r[i] for r in rows), key=len)) + pads.get(i, 0) + gap * 7.2
    return xs


# --- header -----------------------------------------------------------------

GLYPHS = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
}


def pixel_word(win, word, x, y, pitch=12, cell=10):
    """Dot-matrix word: a faint grid, and lit cells that shimmer in a diagonal wave."""
    rows = ["0".join(GLYPHS[c][r] for c in word) for r in range(7)]
    cells = [(r, c, bit) for r, row in enumerate(rows) for c, bit in enumerate(row)]
    grid = "".join(
        f"M{x + c * pitch} {y + r * pitch}h{cell}v{cell}h-{cell}z" for r, c, bit in cells if bit == "0"
    )
    win.parts.append(f'<path d="{grid}" fill="#141414" shape-rendering="crispEdges"/>')
    lit = "".join(
        f'<rect class="px" x="{x + c * pitch}" y="{y + r * pitch}" width="{cell}" height="{cell}" '
        f'style="animation-delay:{c * 0.045 + r * 0.06:.3f}s"/>'
        for r, c, bit in cells if bit == "1"
    )
    win.parts.append(f'<g fill="{WHITE}" shape-rendering="crispEdges">{lit}</g>')
    return x + len(rows[0]) * pitch


def build_header():
    win = Window(FULL, "fahad@nitw: ~ — FAHAD.OS v2027",
                 "FAHAD.OS: Abu Fahad Ansari, AI/ML, backend systems, computer vision",
                 beam=(7, 0.06))
    y = TOP
    win.text(win.start, y, "FAHAD.OS v2027 (tty1) · CSE @ NIT Warangal · Warangal, IN", MUTED)

    hero = y + 24
    right = pixel_word(win, "FAHAD", win.start, hero) + 40
    win.text(right, hero + 15, "Abu Fahad Ansari", size=18, bold=True)
    win.text(right, hero + 39, "AI/ML · backend systems · computer vision")
    win.text(right, hero + 60, "Python · C++ · C# · SQL · PyTorch", MUTED)
    win.text(right, hero + 81, '"build from first principles, benchmark everything"', MUTED, italic=True)

    y = hero + 84 + 34
    win.command(y, "booting...", ">", at=0.05, lasting=0.45)
    rows = [
        ("OK", "mounted", "dashcam crash & 3D depth pipeline", "QWERTY", "YOLO-World + ByteTrack + monocular depth"),
        ("OK", "streaming", "low-latency voice AI agent", "Aura", "Silero VAD · 100 concurrent sessions"),
        ("OK", "indexed", "hybrid OLTP/OLAP audience CDP", "PulseStack", "2.54 ms cache · 11M warehouse rows"),
        ("OK", "shipped", "industrial AI memory engine", "AVEVA", "6-signal decay scoring · GDPR DAG"),
    ]
    xs = columns(rows, win.start, gap=2.5, pads={0: 12})
    y += 2
    for i, (ok, verb, what, name, metric) in enumerate(rows):
        y += LINE
        at = 0.55 + i * 0.22
        with win.enter(at, "slide"):
            win.pill(xs[0], y, ok, flash=at + 0.1)
            win.text(xs[1], y, verb, MUTED)
            win.text(xs[2], y, what)
            win.text(xs[3], y, name, bold=True)
            win.text(xs[4], y, metric, MUTED)

    done = 0.55 + len(rows) * 0.22
    y += 34
    with win.enter(done):
        win.command(y, "whoami", ">", at=done + 0.05, lasting=0.25)
    y += LINE
    with win.enter(done + 0.35):
        win.text(win.start, y, "ex-AI/ML Intern @ AVEVA · Amazon MLSS Fellow | "
                               "seeking: 2027 SWE / AI-ML Engineer roles", BODY)
    y += LINE + 2
    with win.enter(done + 0.45):
        win.cursor(y)
    return win.render(y + BOTTOM)


# --- full-width panels ------------------------------------------------------

def build_projects():
    win = Window(FULL, "~/projects — ls -l", "Projects", beam=(9, 0.04))
    rows = [
        ("QWERTY", "Python · PyTorch · CV", "real-time dashcam crash detection · 3D depth + kinematics"),
        ("Aura", "Python · Asyncio · WS", "streaming voice agent · Deepgram + Llama 3 + Cartesia TTS"),
        ("PulseStack-CDP", "FastAPI · Pinot · Snow", "100K users · 2.54 ms cache · 3.67 ms query over 1M rows"),
    ]
    rows = [("drwxr-xr-x", *r) for r in rows]
    xs = columns(rows, win.start, pads={1: 12})
    y = TOP
    win.command(y, "ls -l ~/projects")
    y += 4
    for i, (perms, name, stack, impact) in enumerate(rows):
        y += LINE + 2
        with win.enter(OUTPUT_AT + i * STAGGER):
            win.text(xs[0], y, perms, MUTED)
            win.pill(xs[1], y, name)
            win.text(xs[2], y, stack, BODY)
            win.text(xs[3], y, impact)
    y += LINE + 8
    with win.enter(OUTPUT_AT + len(rows) * STAGGER):
        win.text(win.start, y, f"total {len(rows)} · all public · github.com/AnsFahad", MUTED)
    return win.render(y + BOTTOM)


def build_career():
    win = Window(FULL, "career.log", "Career log", beam=(8, 0.04))
    rows = [
        ("2026-06 -> 2026-07", "AVEVA", "AI/ML Intern · 6-signal memory scoring, GDPR cleanup & DAG dedup"),
        ("2025-07 -> 2025-08", "Amazon MLSS", "ML Summer School Fellow · selected top 3,000 nationwide"),
        ("2024-10 -> present", "SDC NITW", "Executive Member · Software Development Club, NIT Warangal"),
    ]
    xs = columns(rows, win.start, gap=3)
    y = TOP
    win.command(y, "cat career.log")
    y += 4
    for i, (dates, company, role) in enumerate(rows):
        y += LINE + 2
        with win.enter(OUTPUT_AT + i * STAGGER):
            win.text(xs[0], y, dates, MUTED)
            win.text(xs[1], y, company, bold=True)
            win.text(xs[2], y, role, BODY)
    return win.render(y + BOTTOM)


def build_stack():
    win = Window(FULL, "stack.conf", "Tech stack", beam=(10, 0.04))
    rows = [
        ("lang", "Python, C/C++, C#, SQL, Java, JavaScript"),
        ("ml_cv", "PyTorch, TensorFlow, YOLOv11, ZoeDepth, OpenCV, XGBoost, LangChain"),
        ("backend", "FastAPI, Node.js, .NET, WebSockets, Asyncio, Docker"),
        ("data", "PostgreSQL, Redis, Apache Pinot, Snowflake, Azure AI Search"),
        ("tooling", "Pytest, Git, Linux/WSL2, GitHub Actions"),
    ]
    xs = columns(rows, win.start, gap=1)
    y = TOP
    win.command(y, "cat stack.conf")
    y += 4
    for i, (key, items) in enumerate(rows):
        y += LINE
        with win.enter(OUTPUT_AT + i * STAGGER):
            win.text(xs[0], y, key, bold=True)
            x = win.text(xs[1], y, "= [", MUTED)
            x = win.text(x + 7.2, y, items, BODY)
            win.text(x + 7.2, y, "]", MUTED)
    return win.render(y + BOTTOM)


def build_logout():
    win = Window(FULL, "logout", "Logout", beam=(8, 0.04))
    y = BAR + 23
    win.command(y, "exit")
    message = "Connection to github.com/AnsFahad closed."
    with win.enter(OUTPUT_AT):
        win.text(win.limit - width_of(message), y, message, MUTED)
    return win.render(70)


# --- half-width pair --------------------------------------------------------
# Both panels use the same slot pitch and slot count, so their rows and heights
# match. The frames are inset on the facing edges, which leaves a gap between
# them while the <img> tags touch (whitespace there would wrap on phones).

SLOTS, SLOT, INSET = 6, 42, 6
HALF_HEIGHT = TOP + 26 + (SLOTS - 1) * SLOT + 18 + BOTTOM


def build_now():
    win = Window(HALF, "now.log", "What I am doing now", right=INSET, live=True)
    rows = [
        ("[2026-12]", "training", "de-biased dashcam crash models (BADAS-Open)"),
        ("[2026-12]", "scaling", "PulseStack CDP (Pinot + Snowflake + Next.js)"),
        ("[2027-01]", "open to", "2027 full-time SWE / AI-ML roles"),
        ("[2027-05]", "graduating", "B.Tech CSE, NIT Warangal"),
    ]
    win.command(TOP, "tail -f now.log")
    y = TOP + 26
    for i, (stamp, state, detail) in enumerate(rows):
        with win.enter(OUTPUT_AT + i * STAGGER):
            end = win.text(win.start, y, stamp, MUTED)
            win.text(end + 7.2, y, state, bold=True)
            win.text(win.start + 14.4, y + 18, detail, BODY)
        y += SLOT
    with win.enter(OUTPUT_AT + len(rows) * STAGGER):
        win.cursor(y)
    return win.render(HALF_HEIGHT)


def build_honors():
    win = Window(HALF, "honors.txt", "Honors", left=INSET)
    rows = [
        ("JEE Main 2023", "AIR 2,415 (top 0.2% of 1.2M+)"),
        ("JEE Advanced 2023", "AIR 9,684"),
        ("Amazon MLSS '25", "Top 3,000 nationwide"),
        ("GS India Hack", "All India Rank 231"),
        ("HackOn Amazon", "Cleared coding rounds (S5 & S6)"),
        ("IGNITW 2025", "Runner-up"),
    ]
    win.command(TOP, "cat honors.txt")
    y = TOP + 26
    for i, (name, result) in enumerate(rows):
        with win.enter(OUTPUT_AT + i * STAGGER):
            win.star(win.start, y, delay=i * 0.5)
            win.text(win.start + 20, y, name, bold=True)
            win.text(win.start + 20, y + 18, result, BODY)
        y += SLOT
    return win.render(HALF_HEIGHT)


# --- local preview ----------------------------------------------------------

PREVIEW = """<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>README preview</title>
<style>
  body {{ margin: 0; padding: 32px 16px; background: #0d1117; color: #e6edf3;
         font: 16px/1.5 -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }}
  main {{ max-width: 896px; margin: 0 auto; }}
  p {{ margin: 0 0 16px; }}
  img {{ max-width: 100%; vertical-align: middle; }}
  a {{ color: #4493f8; }}
  code {{ padding: .2em .4em; font: 85% ui-monospace, SFMono-Regular, Consolas, monospace;
          background: #656c7633; border-radius: 6px; }}
  sub {{ font-size: 75%; }}
  .missing {{ display: block; padding: 32px; border: 1px dashed #333; color: #777; font-size: 13px; }}
</style>
<main>
{readme}
</main>
<script>
  for (const img of document.images) {{
    const flag = () => {{
      const note = document.createElement("span");
      note.className = "missing";
      note.textContent = "Not available yet: " + (img.alt || img.src);
      img.replaceWith(note);
    }};
    if (img.complete && !img.naturalWidth) flag(); else img.onerror = flag;
  }}
</script>
</html>
"""

BUILDERS = {
    "header": build_header,
    "projects": build_projects,
    "career": build_career,
    "now": build_now,
    "honors": build_honors,
    "stack": build_stack,
    "logout": build_logout,
}


def main():
    ASSETS.mkdir(exist_ok=True)
    for name, build in BUILDERS.items():
        path = ASSETS / f"{name}.svg"
        path.write_text(build(), encoding="utf-8", newline="\n")
        print(f"wrote {path.relative_to(ROOT).as_posix()}")
    readme = ROOT / "README.md"
    if readme.exists():
        html = PREVIEW.format(readme=readme.read_text(encoding="utf-8"))
        (ROOT / "_preview.html").write_text(html, encoding="utf-8", newline="\n")
        print("wrote _preview.html")


if __name__ == "__main__":
    main()
