
import os
import json
import urllib.request
from datetime import date, datetime, timedelta, time, timezone

USERNAME = "nasaaie53"
TOKEN = os.environ["GH_USER_TOKEN"]

# Display the latest 31 days
today = datetime.now(timezone.utc).date()
start_date = today - timedelta(days=30)

# GitHub GraphQL query
query = """
query($from: DateTime!, $to: DateTime!) {
  viewer {
    login
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
      hasAnyRestrictedContributions
    }
  }
}
"""

variables = {
    "from": datetime.combine(
        start_date, time.min, tzinfo=timezone.utc
    ).isoformat(),
    "to": datetime.combine(
        today + timedelta(days=1), time.min, tzinfo=timezone.utc
    ).isoformat()
}

payload = json.dumps({
    "query": query,
    "variables": variables
}).encode("utf-8")

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=payload,
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "GitHub-Contribution-Graph"
    }
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(json.dumps(result["errors"], indent=2))

viewer = result["data"]["viewer"]

if viewer["login"].lower() != USERNAME.lower():
    raise RuntimeError(
        f"Wrong GitHub account: {viewer['login']}"
    )

collection = viewer["contributionsCollection"]
calendar = collection["contributionCalendar"]

print("Authenticated account:", viewer["login"])
print(
    "Has restricted contributions:",
    collection["hasAnyRestrictedContributions"]
)


# Extract daily contribution counts
contributions = {}

for week in calendar["weeks"]:
    for day in week["contributionDays"]:
        contributions[day["date"]] = day["contributionCount"]

# Exactly 31 days, including today
dates = [
    start_date + timedelta(days=i)
    for i in range(31)
]

values = [
    contributions.get(d.isoformat(), 0)
    for d in dates
]

# Graph dimensions
WIDTH = 1600
HEIGHT = 430

LEFT = 80
RIGHT = 35
TOP = 85
BOTTOM = 110

PLOT_WIDTH = WIDTH - LEFT - RIGHT
PLOT_HEIGHT = HEIGHT - TOP - BOTTOM

max_value = max(values + [1])
y_max = max(5, ((max_value + 4) // 5) * 5)

def x_position(index):
    return LEFT + (
        index / (len(values) - 1)
    ) * PLOT_WIDTH

def y_position(value):
    return (
        TOP + PLOT_HEIGHT
        - (value / y_max) * PLOT_HEIGHT
    )

points = [
    (x_position(i), y_position(value))
    for i, value in enumerate(values)
]

# Create smooth curve using Bezier control points
curve_commands = []

for i in range(len(points) - 1):
    p0 = points[i - 1] if i > 0 else points[i]
    p1 = points[i]
    p2 = points[i + 1]

    p3 = (
        points[i + 2]
        if i + 2 < len(points)
        else points[i + 1]
    )

    cp1x = p1[0] + (p2[0] - p0[0]) / 6
    cp1y = p1[1] + (p2[1] - p0[1]) / 6

    cp2x = p2[0] - (p3[0] - p1[0]) / 6
    cp2y = p2[1] - (p3[1] - p1[1]) / 6

    curve_commands.append(
        f"C {cp1x:.2f},{cp1y:.2f} "
        f"{cp2x:.2f},{cp2y:.2f} "
        f"{p2[0]:.2f},{p2[1]:.2f}"
    )

line_path = (
    f"M {points[0][0]:.2f},{points[0][1]:.2f} "
    + " ".join(curve_commands)
)

baseline = TOP + PLOT_HEIGHT

area_path = (
    f"M {points[0][0]:.2f},{baseline:.2f} "
    f"L {points[0][0]:.2f},{points[0][1]:.2f} "
    + " ".join(curve_commands)
    + f" L {points[-1][0]:.2f},{baseline:.2f} Z"
)

# Start SVG
svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'viewBox="0 0 {WIDTH} {HEIGHT}" '
    f'width="{WIDTH}" height="{HEIGHT}">',

    '<rect width="100%" height="100%" fill="#0d1117"/>',

    '<text x="80" y="38" fill="#ffffff" '
    'font-size="25" font-weight="bold" '
    'font-family="Arial">'
    'My GitHub Contribution Graph'
    '</text>',

    '<text x="80" y="62" fill="#8b949e" '
    'font-size="14" font-family="Arial">'
    'Daily contributions · Last 31 days'
    '</text>'
]

# Y-axis grid and labels
for i in range(6):
    value = round(y_max * i / 5)
    y = y_position(value)

    svg.append(
        f'<line x1="{LEFT}" y1="{y:.2f}" '
        f'x2="{WIDTH-RIGHT}" y2="{y:.2f}" '
        'stroke="#30363d" stroke-dasharray="4 5"/>'
    )

    svg.append(
        f'<text x="{LEFT-15}" y="{y+5:.2f}" '
        'fill="#8b949e" font-size="15" '
        'text-anchor="end" font-family="Arial">'
        f'{value}</text>'
    )

# Contributions area
svg.append(
    f'<path d="{area_path}" '
    'fill="#22d3ee" opacity="0.10"/>'
)

# Smooth contribution line
svg.append(
    f'<path d="{line_path}" '
    'fill="none" stroke="#22d3ee" '
    'stroke-width="4" stroke-linecap="round" '
    'stroke-linejoin="round"/>'
)

# Every day gets a visible point and exact-date tooltip
for i, (x, y) in enumerate(points):
    current_date = dates[i]
    count = values[i]

    exact_date = current_date.strftime(
        "%A, %d %B %Y"
    )

    svg.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" '
        'r="5" fill="#ffffff" '
        'stroke="#22d3ee" stroke-width="1.5">'
        f'<title>{exact_date}: {count} contributions</title>'
        '</circle>'
    )

# X-axis: display EVERY date
for i, current_date in enumerate(dates):
    x = x_position(i)

    svg.append(
        f'<line x1="{x:.2f}" y1="{baseline:.2f}" '
        f'x2="{x:.2f}" y2="{baseline+8:.2f}" '
        'stroke="#8b949e"/>'
    )

    date_label = current_date.strftime("%d %b")

    svg.append(
        f'<text x="{x:.2f}" y="{baseline+35:.2f}" '
        'fill="#c9d1d9" font-size="15" '
        'text-anchor="middle" font-family="Arial">'
        f'{date_label}</text>'
    )

# Axis titles
svg.append(
    f'<text x="{WIDTH/2}" y="{HEIGHT-15}" '
    'fill="#8b949e" font-size="16" '
    'text-anchor="middle" font-family="Arial">'
    'Date</text>'
)

svg.append(
    f'<text transform="translate(25,{TOP+PLOT_HEIGHT/2}) rotate(-90)" '
    'fill="#8b949e" font-size="16" '
    'text-anchor="middle" font-family="Arial">'
    'Contributions</text>'
)

# Close SVG
svg.append('</svg>')

# Save graph
with open("activity-graph.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(svg))

print("Contribution graph generated successfully!")
print(f"Period: {start_date} to {today}")
print(f"Total contributions: {sum(values)}")
