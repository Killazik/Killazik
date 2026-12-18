#!/usr/bin/env python3
"""Build a monochrome animated GitHub contribution calendar from GitHub's public profile SVG."""
import os
import re
import urllib.request
from html import unescape

username = os.environ.get("GITHUB_USERNAME", "Killazik")
url = f"https://github.com/users/{username}/contributions"
request = urllib.request.Request(
    url,
    headers={
        "User-Agent": "Mozilla/5.0 (compatible; contribution-calendar/1.0)",
        "Accept": "text/html",
    },
)
with urllib.request.urlopen(request, timeout=30) as response:
    page = response.read().decode("utf-8", "replace")

marker = page.find("js-calendar-graph-svg")
if marker < 0:
    raise SystemExit("Could not find GitHub contribution calendar SVG.")

start = page.rfind("<svg", 0, marker)
end = page.find("</svg>", marker)
if start < 0 or end < 0:
    raise SystemExit("Could not extract contribution calendar SVG.")
svg = page[start : end + len("</svg>")]

palette = {
    "0": "#292C32",
    "1": "#555B65",
    "2": "#858D99",
    "3": "#C0C5CE",
    "4": "#F2F2F3",
}
cell_index = 0
animated_cells = 0

def animate_cell(match):
    global cell_index, animated_cells
    tag = match.group(0)
    level_match = re.search(r'data-level=["\']([0-4])["\']', tag)
    if not level_match or "data-date=" not in tag:
        return tag
    level = level_match.group(1)
    color = palette[level]
    if re.search(r'\bfill=["\'][^"\']*["\']', tag):
        tag = re.sub(r'\bfill=["\'][^"\']*["\']', f'fill="{color}"', tag, count=1)
    else:
        tag = tag[:-2] + f' fill="{color}"/>'
    delay = min(cell_index * 0.012, 5.5)
    cell_index += 1
    animated_cells += 1
    animation = (
        f'<animate attributeName="opacity" from="0" to="1" '
        f'dur="0.42s" begin="{delay:.3f}s" fill="freeze"/>'
    )
    if tag.endswith("/>"):
        return tag[:-2] + ">" + animation + "</rect>"
    if tag.endswith(">"):
        return tag[:-1] + ">" + animation + "</rect>"
    return tag

svg = re.sub(r"<rect\b[^>]*>", animate_cell, svg)
if animated_cells == 0:
    raise SystemExit("No dated contribution cells were found; refusing to publish an empty calendar.")

opening_end = svg.find(">")
background = '<rect x="0" y="0" width="100%" height="100%" fill="#111214" rx="8"/>'
style = '<style>text{fill:#AEB3BD!important} .ContributionCalendar-label{fill:#858D99!important}</style>'
svg = svg[: opening_end + 1] + background + style + svg[opening_end + 1 :]
svg = svg.replace("<svg ", '<svg role="img" aria-label="KILLAZIK GitHub contribution calendar" ')
svg = "<!-- Generated automatically by .github/workflows/update-contributions.yml -->\n" + svg

os.makedirs("assets", exist_ok=True)
with open("assets/contributions.svg", "w", encoding="utf-8") as output:
    output.write(svg)
print(f"Generated assets/contributions.svg with {animated_cells} contribution days.")
