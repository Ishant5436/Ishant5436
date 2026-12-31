#!/usr/bin/env python3
"""Draw the profile card from public GitHub data.

    python3 card/make_card.py            fetch fresh numbers, then draw
    python3 card/make_card.py --offline  draw again from stats.json

Writes dark.svg and light.svg for wide screens and phone.svg for narrow ones.
Standard library only. Numbers are fetched before anything is written, so a
failed request leaves the last good card in place.
"""
import datetime
import html
import json
import os
import pathlib
import re
import sys
import textwrap
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent

# What the card says. A "|" is a line break on phones and a space elsewhere.

LOGIN = "Ishant5436"
FACTS = [
    ("Name", "Ishant Panchal"),
    ("Role", "Systems engineer,|Web3 security researcher"),
    ("Student at", "K. J. Somaiya|College of Engineering"),
    ("Location", "Mumbai, India"),
]
CONTACT = [("X", "@IshantP38294")]
BIO = (
    "I build low-latency trading infrastructure and the tooling that lets "
    "autonomous agents transact on-chain safely."
)
TOOLS = [  # icon file, caption
    ("CPP", "C++"),
    ("Rust", "Rust"),
    ("Python", "Python"),
    ("TypeScript", "TypeScript"),
    ("Solidity", "Solidity"),
    ("FastAPI", "FastAPI"),
    ("NestJS", "NestJS"),
    ("NextJS", "Next.js"),
    ("Supabase", "Supabase"),
    ("GithubActions", "Actions"),
]

# How it looks.

FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
ADVANCE = 0.62  # letter width as a share of font size, rounded up

# Each language keeps its colour and its place in the bar, whatever its share.
# The colour order was checked for colour-blind readers; reordering breaks that.
LANGUAGES = ["Python", "TypeScript", "JavaScript", "Rust", "Dart", "C++", "Solidity"]
MARKUP = {"HTML", "CSS", "SCSS", "Makefile", "CMake", "Dockerfile", "Jupyter Notebook"}

DARK = {
    "ink": "#e6edf3",
    "dim": "#9198a1",
    "faint": "#3d444d",
    "accent": "#7fe0cf",
    "theme": "Dark",
    "bars": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef"],
    "other": "#656c76",
    # Artwork: small dots to large ones, then the prompt.
    "dots": ["#1d4f4b", "#2f7d74", "#4aa899", "#67cdbd", "#8ce8d8", "#c9fff3"],
    "prompt": "#c9fff3",
}
LIGHT = {
    "ink": "#1f2328",
    "dim": "#59636e",
    "faint": "#c3cad1",
    "accent": "#0f766e",
    "theme": "Light",
    "bars": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"],
    "other": "#818b98",
    "dots": ["#9fd0c8", "#5fada2", "#2f8c80", "#17766b", "#0f5f56", "#0a4a43"],
    "prompt": "#ffffff",
}


# Numbers, all from GitHub's public API.


def get(path):
    request = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-card"},
    )
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=20) as response:
        reply = json.load(response)
    if isinstance(reply, dict) and reply.get("incomplete_results"):
        raise SystemExit("GitHub returned a partial search result; keeping the old card")
    return reply


def pages(path):
    found, number = [], 1
    while True:
        reply = get(f"{path}&per_page=100&page={number}")
        batch = reply["items"] if isinstance(reply, dict) else reply
        found += batch
        if len(batch) < 100:
            return found
        number += 1


def fetch():
    joined = get(f"users/{LOGIN}")["created_at"][:10]
    own = [
        repo["full_name"]
        for repo in pages(f"users/{LOGIN}/repos?type=owner")
        if not repo["fork"] and not repo["private"]
    ]
    languages = Counter()
    with ThreadPoolExecutor(8) as pool:
        for sizes in pool.map(lambda name: get(f"repos/{name}/languages"), own):
            languages.update(sizes)
    merged = pages(f"search/issues?q=author:{LOGIN}+is:pr+is:merged+is:public+-user:{LOGIN}")
    commits = get(f"search/commits?q=author:{LOGIN}+is:public&per_page=1")["total_count"]
    if not (own and merged and commits):
        raise SystemExit("GitHub returned an empty result; keeping the old card")
    return {
        "joined": joined,
        "merged_prs": len(merged),
        "projects": len({item["repository_url"] for item in merged}),
        "own_repos": len(own),
        "commits": commits,
        "languages": dict(languages.most_common()),
    }


def uptime(joined, today):
    months = (today.year - joined.year) * 12 + today.month - joined.month
    months -= today.day < joined.day
    years, months = divmod(months, 12)
    counts = [(years, "year"), (months, "month")]
    return ", ".join(f"{n} {unit}{'s' * (n != 1)}" for n, unit in counts if n)


def shares(sizes):
    """Fixed-order [(language, share of all code)], markup left out."""
    code = {name: size for name, size in sizes.items() if name not in MARKUP}
    total = sum(code.values())
    rows = [(name, code.pop(name, 0) / total) for name in LANGUAGES]
    rows.append(("Other", sum(code.values()) / total))
    return [(name, share) for name, share in rows if share >= 0.01]


# Drawing. Every position is a number, so nothing depends on the visitor's font.


class Canvas:
    def __init__(self, width, colours):
        self.width, self.colours, self.parts = width, colours, []

    def text(self, x, y, words, colour="ink", size=14, anchor="start", weight=400):
        self.parts.append(
            f'<text x="{x:g}" y="{y:g}" fill="{self.colours[colour]}" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{html.escape(words)}</text>'
        )

    def line(self, x1, x2, y, dots=False):
        style = ' stroke-width="1.5" stroke-dasharray="1.5 5"' if dots else ""
        self.parts.append(
            f'<path d="M{x1:g} {y:g}H{x2:g}" stroke="{self.colours["faint"]}"{style}/>'
        )

    def icon(self, name, x, y, size):
        path = HERE / "icons" / f"{name}.svg"
        if not path.exists():
            path = HERE / "icons" / f"{name}-{self.colours['theme']}.svg"
        body = re.search(r"<svg[^>]*>(.*)</svg>", path.read_text(), re.S)[1]
        # Icons reuse ids such as "a"; prefix them so they cannot clash.
        body = re.sub(r'(id="|url\(#|href="#)', rf"\g<1>{name}-", body)
        self.parts.append(
            f'<svg x="{x:g}" y="{y:g}" width="{size}" height="{size}" '
            f'viewBox="0 0 256 256" fill="none">{body}</svg>'
        )

    def finish(self, height, background=""):
        label = html.escape(f"{FACTS[0][1]}: {FACTS[1][1].replace('|', ' ')}. {BIO}")
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.width}" height="{height:g}" viewBox="0 0 {self.width} {height:g}" '
            f'font-family="{FONT}" role="img" aria-label="{label}">\n'
            "<!-- Icons: github.com/tandpfun/skill-icons, MIT License, see icons/LICENSE -->\n"
            # Start dim, never invisible: a preview may only ever show the first frame.
            "<style>@keyframes show{from{opacity:.3}}@keyframes blink{50%{opacity:0}}"
            "@media (prefers-reduced-motion:no-preference)"
            "{.row{animation:show .5s ease-out both}"
            ".cursor{animation:blink 1.2s steps(1) infinite}}</style>\n"
            + background
            + "\n".join(self.parts)
            + "\n</svg>\n"
        )


def artwork(canvas, x, y, size):
    """Draw art.json: one dot per digit, 0 for none up to 9 for the largest.

    It holds a version for dark pages, one for light pages, and the prompt."""
    art = json.loads((HERE / "art.json").read_text())
    rows, colours = art[canvas.colours["theme"].lower()], canvas.colours["dots"]
    cell = size / len(rows)
    canvas.parts.append(
        f'<g transform="translate({x + cell / 2:g} {y + cell / 2:g}) scale({cell:g})" '
        'stroke-linecap="round">'
    )
    for top in range(0, len(rows), 4):  # four rows light up together
        dots = scan(rows[top : top + 4], top)
        paths = "".join(
            f'<path stroke="{colours[max(0, int(mark) - 4)]}" '
            f'stroke-width="{int(mark) / 8:.2f}" d="{dots[mark]}"/>'
            for mark in sorted(dots.keys() - {"0"})
        )
        if paths:
            canvas.parts.append(f'<g class="row" style="animation-delay:{top / 80:g}s">{paths}</g>')
    prompt = scan(art["prompt"], 0)
    for mark, name in (">", "chevron"), ("_", "cursor"):
        canvas.parts.append(
            f'<path class="{name}" stroke="{canvas.colours["prompt"]}" stroke-width="1.2" '
            f'd="{prompt[mark]}"/>'
        )
    canvas.parts.append("</g>")


def scan(rows, top):
    """Collect every mark's positions as zero-length lines, which draw as dots."""
    dots = defaultdict(str)
    for down, line in enumerate(rows, top):
        for across, mark in enumerate(line):
            dots[mark] += f"M{across} {down}h0"
    return dots


def heading(canvas, x1, x2, y, words, size):
    canvas.text(x1, y, words, "ink", size, weight=700)
    canvas.line(x1 + len(words) * size * ADVANCE + 10, x2, y - 4.5)


def row(canvas, x1, x2, y, label, value, size):
    letter = size * ADVANCE
    canvas.text(x1, y, label, "accent", size)
    canvas.text(x2, y, value, "ink", size, anchor="end")
    start, end = x1 + len(label) * letter + 8, x2 - len(value) * letter - 8
    if end - start > 10:
        canvas.line(start, end, y - 3.5, dots=True)


def panel(canvas, x1, x2, y, stats, size, step, narrow=False):
    joined = datetime.date.fromisoformat(stats["joined"])
    age = uptime(joined, datetime.date.today())
    heading(canvas, x1, x2, y, f"{LOGIN}@github", size)
    for label, value in FACTS + [("Uptime", f"{age} on GitHub")]:
        first, *rest = value.split("|") if narrow else [value.replace("|", " ")]
        y += step
        row(canvas, x1, x2, y, label, first, size)
        for more in rest:
            y += step - 3
            canvas.text(x2, y, more, "ink", size, anchor="end")
    y += step + 9
    heading(canvas, x1, x2, y, "Contact", size)
    for label, value in CONTACT:
        y += step
        row(canvas, x1, x2, y, label, value, size)
    y += step + 9
    heading(canvas, x1, x2, y, "GitHub", size)
    y += step
    merged = f"{stats['merged_prs']} across {stats['projects']} outside projects"
    row(canvas, x1, x2, y, "Merged PRs", merged, size)
    y += step
    middle = (x1 + x2) / 2
    row(canvas, x1, middle - 12, y, "Own repos", f"{stats['own_repos']:,}", size)
    row(canvas, middle + 12, x2, y, "Commits", f"{stats['commits']:,}", size)
    return y


def prompt(canvas, x, y, command, note="", right=0):
    canvas.text(x, y, "$", "accent", 13, weight=700)
    canvas.text(x + 15, y, command, "dim", 13)
    if note:
        canvas.text(right, y, note, "dim", 11.5, anchor="end")


def bio(canvas, x, y, width, size):
    prompt(canvas, x, y, "whoami")
    y += 2
    for words in textwrap.wrap(BIO, int(width / (size * ADVANCE))):
        y += 21
        canvas.text(x, y, words, "ink", size)
    return y


def tools(canvas, x, y, width, per_row, icon=40):
    prompt(canvas, x, y, "ls tools/")
    gap = (width - icon) / (per_row - 1)
    for n, (name, caption) in enumerate(TOOLS):
        left, top = x + n % per_row * gap, y + 14 + n // per_row * (icon + 32)
        canvas.icon(name, left, top, icon)
        canvas.text(left + icon / 2, top + icon + 16, caption, "dim", 11.5, anchor="middle")
    return top + icon + 16


def languages(canvas, x, y, width, per_row, stats, note):
    prompt(canvas, x, y, "ls languages/", note, x + width)
    rows = shares(stats["languages"])
    colours = dict(zip(LANGUAGES, canvas.colours["bars"]), Other=canvas.colours["other"])
    y += 14
    canvas.parts.append(
        f'<clipPath id="bar"><rect x="{x:g}" y="{y:g}" width="{width:g}" height="8" rx="4"/>'
        '</clipPath><g clip-path="url(#bar)">'
    )
    left, scale = x, (width - 2 * (len(rows) - 1)) / sum(share for _, share in rows)
    for name, share in rows:
        canvas.parts.append(
            f'<rect x="{left:.2f}" y="{y:g}" width="{share * scale:.2f}" height="8" '
            f'fill="{colours[name]}"/>'
        )
        left += share * scale + 2
    canvas.parts.append("</g>")
    for n, (name, share) in enumerate(rows):
        across, down = x + n % per_row * width / per_row, y + 30 + n // per_row * 22
        canvas.parts.append(
            f'<circle cx="{across + 4:g}" cy="{down - 4.5:g}" r="4" fill="{colours[name]}"/>'
            f'<text x="{across + 15:g}" y="{down:g}" font-size="13" fill="{canvas.colours["ink"]}">'
            f'{html.escape(name)} <tspan fill="{canvas.colours["dim"]}">{share:.0%}</tspan></text>'
        )
    return down


def wide_card(stats, colours):
    canvas = Canvas(800, colours)
    artwork(canvas, 0, 6, 256)
    y = panel(canvas, 290, 798, 18, stats, size=14, step=21)
    y = bio(canvas, 0, max(y, 262) + 38, 800, size=14)
    y = tools(canvas, 0, y + 36, 792, per_row=10)
    y = languages(canvas, 0, y + 36, 798, 4, stats, "share of code in my own public repos")
    return canvas.finish(y + 10)


def phone_card(stats):
    """One card for every phone. It carries its own dark background, so it
    stays readable whichever theme the visitor uses."""
    canvas = Canvas(400, DARK)
    artwork(canvas, 80, 20, 240)
    y = panel(canvas, 18, 382, 292, stats, size=13, step=21, narrow=True)
    y = bio(canvas, 18, y + 38, 364, size=13)
    y = tools(canvas, 18, y + 36, 360, per_row=5)
    y = languages(canvas, 18, y + 36, 364, 2, stats, "by code size")
    height = y + 22
    background = f'<rect width="400" height="{height:g}" rx="12" fill="#0d1117"/>\n'
    return canvas.finish(height, background)


def main():
    store = HERE / "stats.json"
    if "--offline" not in sys.argv:
        store.write_text(json.dumps(fetch(), indent=2) + "\n")
    stats = json.loads(store.read_text())
    cards = {
        "dark.svg": wide_card(stats, DARK),
        "light.svg": wide_card(stats, LIGHT),
        "phone.svg": phone_card(stats),
    }
    for name, svg in cards.items():
        (HERE / name).write_text(svg)


if __name__ == "__main__":
    main()
