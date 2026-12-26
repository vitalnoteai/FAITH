"""The small drawings on the desktop boards, ported from the top of docs/design/faith/1.3/desktop/platform.js. Everything in them comes from a record."""
from html import escape
from .html import Markup
INK = dict(fg="#F2F8FF", muted="#A4BDD3", grid="#29465B", cyan="#52DDFF", mint="#59E8BA", amber="#FFD188", warn="#FFD188", red="#FF9797", violet="#C9B2FF")

def label(x, y, t, c="fg", weight=400, size=14, at="start"): return f'<text x="{x:g}" y="{y:g}" fill="{INK[c]}" font-size="{size}" font-weight="{weight}" text-anchor="{at}">{escape(str(t))}</text>'
def line(path, c="grid", weight=1, dash=False): return f'<path d="{path}" fill="none" stroke="{INK[c]}" stroke-width="{weight:g}" stroke-linecap="round" stroke-linejoin="round"{" stroke-dasharray=" + chr(34) + "5 5" + chr(34) if dash else ""}/>'
def box(x, y, w, h, c="cyan", alpha=.10, r=8): return f'<rect x="{x:g}" y="{y:g}" width="{max(w, 2):g}" height="{h:g}" rx="{r}" fill="{INK[c]}" fill-opacity="{alpha}" stroke="{INK[c]}" stroke-opacity=".55"/>'
def dot(x, y, c="cyan", r=5): return f'<circle cx="{x:g}" cy="{y:g}" r="{r}" fill="{INK[c]}"/>'
def plot(title, h, inside, w=690):
    t = escape(title, quote=True); return Markup(f'<svg role="img" aria-label="{t}" viewBox="0 0 {w:g} {h:g}" style="display:block;width:100%;font-family:Inter,sans-serif;font-variant-numeric:tabular-nums"><title>{t}</title>{inside}</svg>')

def checkpoints(points):
    """Up to four dated things on one line, in order: (when, what, tone). Spaced evenly, because what matters is which comes first."""
    n = len(points); xs = [70 + 552 * i / max(1, n - 1) for i in range(n)] if n > 1 else [70]
    return plot("; ".join(f"{a}, {b}" for a, b, _ in points), 67, line("M32 32H658", "grid", 3) + "".join(dot(x, 32, c, 6) + label(x, 18, a, c, 700, 14, "middle") + label(x, 59, b, "fg", 400, 13, "middle") for x, (a, b, c) in zip(xs, points)))

def workday(rows, total, limit, title, start=None):
    """One person's day. rows: (name, drive minutes, visit minutes, tone). With no times set yet the bars sit end to end, and the axis counts hours. limit is the length of a workday in minutes."""
    span = max(limit + 30, total + 20); left, width = 150, 545; at = lambda m: left + width * m / span; h = 40 + 44 * (len(rows) + 1); s = ""
    for q in range(0, int(span) + 1, 120): s += label(at(q), 20, f"{q // 60} h", "muted", 400, 15, "middle") + line(f"M{at(q):g} 29V{h - 8}", "grid", 1, True)
    t = 0
    for i, (name, drive, minutes, tone) in enumerate(rows):
        y = 34 + i * 44; s += label(6, y + 22, name, "fg", 700, 15); s += box(at(t), y + 8, at(t + drive) - at(t), 16, "muted", .16, 3) if drive else ""
        s += box(at(t + drive), y, at(t + drive + minutes) - at(t + drive), 32, tone) + label((at(t + drive) + at(t + drive + minutes)) / 2, y + 21, f"{minutes}", tone, 700, 14, "middle"); t += drive + minutes
    y = 34 + len(rows) * 44; s += label(6, y + 22, "All together", "fg", 700, 15) + box(at(0), y, at(min(total, limit)) - at(0), 32, "cyan", .16) + (box(at(limit), y, at(total) - at(limit), 32, "amber", .25) if total > limit else "") + label(at(total) - 8, y + 21, f"{total // 60} h {total % 60} min", "amber" if total > limit else "cyan", 700, 14, "end") + line(f"M{at(limit):g} 29V{h - 4}", "amber", 1.5, True)
    return plot(title, h, s, 710)

def lengths(points, unit="cm"):
    """One measurement over time. points: (day, value or None). A visit with no measurement is drawn as a gap and never joined across."""
    v = [p for _, p in points if p is not None]; n = len(points)
    if not v: return ""
    lo, hi = min(v), max(v); pad = max((hi - lo) * .15, .2); lo, hi = lo - pad, hi + pad; y = lambda p: 16 + 90 * (hi - p) / (hi - lo); x = lambda i: 89 + 458 * i / max(1, n - 1); s = ""
    for q in range(4): s += line(f"M52 {16 + q * 30}H625", "grid") + label(4, 21 + q * 30, f"{hi - (hi - lo) * q / 3:.1f}", "muted", 400, 17)
    run = []
    for i, (_, p) in enumerate(points + [("", None)]):
        if p is not None: run.append(f"{x(i):g} {y(p):g}")
        else: s += line("M" + " L".join(run), "cyan", 3) if len(run) > 1 else ""; run = []
    w = min(130, 400 / n)
    for i, (day, p) in enumerate(points):
        s += dot(x(i), y(p), "cyan", 5) + label(x(i), y(p) - 11, f"{p:g}", "cyan", 700, 17, "middle") if p is not None else box(x(i) - w / 2, 8, w, 101, "amber", .18) + label(x(i), 62, "Missing" if w > 70 else "?", "amber", 400, 17 if w > 70 else 14, "middle")
        if n < 8 or i % 2 == 0: s += label(x(i), 132, day, "muted", 400, 17 if n < 7 else 13, "middle")
    return plot(f"Length in {unit}. " + ", ".join(f"{day} {p:g}" if p is not None else f"{day} missing" for day, p in points), 142, s, 640)
