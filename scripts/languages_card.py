"""Draws the languages card (dark and light) from my public repositories.

Uses only the standard library. Forks are skipped, and so are repositories
that ship a third-party library inside, which would distort the numbers.
"""
import json
import os
import urllib.request
from collections import Counter
from html import escape

USER = "Mirelasbianchi"
SKIP = {
    USER,  # this profile repository
    "Projeto-peixinho",  # includes a full copy of Phaser (7.5 MB)
}
TOP = 9

COLORS = {
    "JavaScript": "#f1e05a", "Python": "#3572A5", "HTML": "#e34c26", "CSS": "#8a5cd6",
    "Astro": "#ff5a03", "HCL": "#844FBA", "EJS": "#a91e50", "TypeScript": "#3178c6",
    "C++": "#f34b7d", "Rust": "#dea584", "Dockerfile": "#4f7f8f", "Other": "#8b8499",
}
LABELS = {"HCL": "Terraform (HCL)"}
THEMES = {
    "dark": {"bg": "#120f1a", "title": "#ff7ac6", "text": "#c3a6ff", "muted": "#8f84a8", "track": "#2a2438"},
    "light": {"bg": "#fbf8ff", "title": "#c2187a", "text": "#6a3fc8", "muted": "#7a6f90", "track": "#e8e0f4"},
}


def get(path):
    request = urllib.request.Request("https://api.github.com" + path)
    request.add_header("Accept", "application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def collect():
    repos, page = [], 1
    while batch := get(f"/users/{USER}/repos?per_page=100&page={page}"):
        repos += batch
        page += 1
    names = [r["name"] for r in repos if not r["fork"] and r["name"] not in SKIP]
    return {name: get(f"/repos/{USER}/{name}/languages") for name in names}


def summarize(data):
    size, projects = Counter(), Counter()
    for languages in data.values():
        size.update(languages)
        projects.update(languages.keys())
    total = sum(size.values())
    rows = [(n, v / total * 100, projects[n]) for n, v in size.most_common(TOP)]
    rest = [n for n, _ in size.most_common()[TOP:]]
    if rest:
        used = sum(1 for languages in data.values() if any(n in languages for n in rest))
        rows.append(("Other", sum(size[n] for n in rest) / total * 100, used))
    return rows, sum(1 for languages in data.values() if languages)


def draw(rows, count, theme):
    c = THEMES[theme]
    width, left, inner = 1070, 40, 990
    half = (len(rows) + 1) // 2
    height = 132 + half * 46
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        "font-family=\"Consolas,'Courier New',monospace\" font-size=\"16\" role=\"img\" aria-label=\"Languages in my projects\">",
        f'<rect width="{width}" height="{height}" rx="15" fill="{c["bg"]}"/>',
        f'<text x="{left}" y="42" font-size="18" font-weight="bold" fill="{c["title"]}">languages@projects</text>',
        f'<text x="{left + inner}" y="42" text-anchor="end" fill="{c["muted"]}">{count} projects, share of code</text>',
        f'<clipPath id="bar"><rect x="{left}" y="62" width="{inner}" height="16" rx="8"/></clipPath><g clip-path="url(#bar)">',
    ]
    x = left
    for name, share, _ in rows:
        w = inner * share / 100
        out.append(f'<rect x="{x:.2f}" y="62" width="{w + 0.5:.2f}" height="16" fill="{COLORS.get(name, COLORS["Other"])}"/>')
        x += w
    out.append("</g>")
    biggest = max(share for _, share, _ in rows)
    for i, (name, share, used) in enumerate(rows):
        x, y = left + (i // half) * 515, 118 + (i % half) * 46
        color = COLORS.get(name, COLORS["Other"])
        plural = "project" if used == 1 else "projects"
        out += [
            f'<circle cx="{x + 6}" cy="{y - 5}" r="6" fill="{color}"/>',
            f'<text x="{x + 22}" y="{y}" fill="{c["text"]}">{escape(LABELS.get(name, name))}</text>',
            f'<text x="{x + 475}" y="{y}" text-anchor="end" fill="{c["muted"]}">{used} {plural}  '
            f'<tspan fill="{c["title"]}" font-weight="bold">{share:.1f}%</tspan></text>',
            f'<rect x="{x}" y="{y + 10}" width="475" height="5" rx="2.5" fill="{c["track"]}"/>',
            f'<rect x="{x}" y="{y + 10}" width="{max(5, 475 * share / biggest):.1f}" height="5" rx="2.5" fill="{color}"/>',
        ]
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    rows, count = summarize(collect())
    for theme in THEMES:
        with open(f"languages_{theme}.svg", "w", encoding="utf-8") as file:
            file.write(draw(rows, count, theme))
