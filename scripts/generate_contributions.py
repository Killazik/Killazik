#!/usr/bin/env python3
"""Generate an animated monochrome contribution calendar from public GitHub data."""
import json
import os
import urllib.request
from datetime import date

USERNAME = os.environ.get("GITHUB_USERNAME", "Killazik")
API_URL = f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last"

request = urllib.request.Request(
    API_URL,
    headers={"User-Agent": "KILLAZIK-contribution-calendar/1.0", "Accept": "application/json"},
)
try:
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
except Exception as exc:
    raise SystemExit(f"Could not fetch contribution data: {exc}") from exc

contributions = payload.get("contributions")
if not isinstance(contributions, list) or not contributions:
    raise SystemExit("Contribution API returned no daily contribution data.")

days = []
for item in contributions:
    try:
        day = date.fromisoformat(item["date"])
        count = int(item["count"])
        level = int(item["level"])
    except (KeyError, TypeError, ValueError):
        continue
    if not 0 <= level <= 4 or count < 0:
        continue
    days.append((day, count, level))

days.sort(key=lambda item: item[0])
if len(days) < 300:
    raise SystemExit(f"Expected roughly one year of data, received only {len(days)} days.")

palette = ["#292C32", "#555B65", "#858D99", "#C0C5CE", "#F2F2F3"]
cell = 11
gap = 3
step = cell + gap
left = 48
top = 34
columns = (len(days) + 6) // 7 + 1
width = left + columns * step + 18
height = 142

# Pad the beginning so the first date starts in its weekday row (Monday = 0).
first_weekday = days[0][0].weekday()
cells = [None] * first_weekday + days
total = sum(count for _, count, _ in days)

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
    '<title id="title">KILLAZIK GitHub contribution calendar</title>',
    f'<desc id="desc">{total} contributions over the last year.</desc>',
    '<rect width="100%" height="100%" rx="9" fill="#111214"/>',
    '<text x="12" y="17" fill="#AEB3BD" font-family="monospace" font-size="10" letter-spacing="1.5">CONTRIBUTIONS / LAST 12 MONTHS</text>',
    f'<text x="{width - 12}" y="17" text-anchor="end" fill="#858D99" font-family="monospace" font-size="10">{total} CONTRIBUTIONS</text>',
]

for label, row in (("Mon", 0), ("Wed", 2), ("Fri", 4)):
    y = top + row * step + 9
    parts.append(f'<text x="8" y="{y}" fill="#777D87" font-family="monospace" font-size="9">{label}</text>')

month_seen = set()
valid_index = 0
for index, entry in enumerate(cells):
    if entry is None:
        continue
    day, count, level = entry
    col = index // 7
    row = index % 7
    x = left + col * step
    y = top + row * step
    if day.day <= 7:
        month_key = (day.year, day.month)
        if month_key not in month_seen:
            month_seen.add(month_key)
            parts.append(
                f'<text x="{x}" y="29" fill="#858D99" font-family="monospace" font-size="9">{day.strftime("%b")}</text>'
            )
    delay = min(valid_index * 0.008, 3.2)
    valid_index += 1
    title = f"{count} contributions on {day.isoformat()}"
    parts.append(
        f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
        f'fill="{palette[level]}" opacity="0">'
        f'<title>{title}</title>'
        f'<animate attributeName="opacity" from="0" to="1" begin="{delay:.3f}s" dur="0.35s" fill="freeze"/>'
        f'</rect>'
    )

legend_y = height - 12
legend_x = width - 122
parts.append(f'<text x="{legend_x - 34}" y="{legend_y + 9}" fill="#858D99" font-family="monospace" font-size="9">LESS</text>')
for level, color in enumerate(palette):
    x = legend_x + level * 14
    parts.append(f'<rect x="{x}" y="{legend_y}" width="10" height="10" rx="2" fill="{color}"/>')
parts.append(f'<text x="{legend_x + 78}" y="{legend_y + 9}" fill="#858D99" font-family="monospace" font-size="9">MORE</text>')
parts.append("</svg>")

os.makedirs("assets", exist_ok=True)
with open("assets/contributions.svg", "w", encoding="utf-8") as output:
    output.write("\n".join(parts) + "\n")

print(f"Generated assets/contributions.svg: {len(days)} days, {total} contributions.")
