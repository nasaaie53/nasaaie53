
import os
import json
import urllib.request
from datetime import date, datetime, timedelta, time, timezone

USERNAME = "nasaaie53"
TOKEN = os.environ["GH_USER_TOKEN"]

today = date.today()
start_date = today - timedelta(days=364)

query = """
query($username: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $username) {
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
    }
  }
}
"""

variables = {
    "username": USERNAME,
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

calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]

contributions = {}

for week in calendar["weeks"]:
    for day in week["contributionDays"]:
        contributions[day["date"]] = day["contributionCount"]

# Create daily values
dates = [
    start_date + timedelta(days=i)
    for i in range(365)
]

values = [
    contributions.get(d.isoformat(), 0)
    for d in dates
]

# SVG dimensions
WIDTH = 1200
HEIGHT = 340
LEFT = 60
RIGHT = 35
TOP = 40
BOTTOM = 75


PLOT_WIDTH = WIDTH - LEFT - RIGHT
PLOT_HEIGHT = HEIGHT - TOP - BOTTOM

max_value = max(values + [1])
y_max = max(5, ((max_value + 4) // 5) * 5)

def x_position(index):
    return LEFT + (index / (len(values) - 1)) * PLOT_WIDTH

def y_position(value):
    return TOP + PLOT_HEIGHT - (value / y_max) * PLOT_HEIGHT

points = [
    (x_position(i), y_position(value))
    for i, value in enumerate(values)
]

line_points = " ".join(
    f"{x:.2f},{y:.2f}" for x, y in points
)

area_points = (
    f"{LEFT},{TOP + PLOT_HEIGHT} "
    + line_points
    + f" {LEFT + PLOT_WIDTH},{TOP + PLOT_HEIGHT}"
)

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'viewBox="0 0 {WIDTH} {HEIGHT}" width="100%">',
    '<rect width="100%" height="100%" fill="#0d1117"/>',
    '<text x="55" y="23" fill="#ffffff" font-size="16" '
    'font-family="Arial" font-weight="bold">'
    'My GitHub Contribution Graph</text>'
]

# Horizontal grid lines and Y-axis labels
for value in range(0, y_max + 1, max(1, y_max // 4)):
    y = y_position(value)

    svg.append(
        f'<line x1="{LEFT}" y1="{y:.2f}" '
        f'x2="{WIDTH-RIGHT}" y2="{y:.2f}" '
        'stroke="#30363d" stroke-dasharray="4 5"/>'
    )

    svg.append(
        f'<text x="{LEFT-12}" y="{y+4:.2f}" '
        'fill="#8b949e" font-size="11" '
        'text-anchor="end" font-family="Arial">'
        f'{value}</text>'
    )

# Area under the graph
svg.append(
    f'<polygon points="{area_points}" fill="#22d3ee" opacity="0.12"/>'
)

# Contribution line
svg.append(
    f'<polyline points="{line_points}" fill="none" '
    'stroke="#22d3ee" stroke-width="2.5" '
    'stroke-linejoin="round" stroke-linecap="round"/>'
)


# Daily data points with date tooltips
for i, (x, y) in enumerate(points):
    date_label = dates[i].strftime("%d %B %Y")
    count = values[i]

    # Invisible hover area for every day
    svg.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" '
        'fill="transparent">'
        f'<title>{date_label}: {count} contributions</title>'
        '</circle>'
    )

    # Visible markers every 7 days
    if i % 7 == 0 or i == len(points) - 1:
        svg.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.5" '
            'fill="#ffffff">'
            f'<title>{date_label}: {count} contributions</title>'
            '</circle>'
        )

# X-axis date labels every 14 days
for i, current_date in enumerate(dates):
    if i % 14 == 0 or i == len(dates) - 1:
        x = x_position(i)

        svg.append(
            f'<line x1="{x:.2f}" y1="{HEIGHT-BOTTOM}" '
            f'x2="{x:.2f}" y2="{HEIGHT-BOTTOM+6}" '
            'stroke="#8b949e"/>'
        )

        svg.append(
            f'<text x="{x:.2f}" y="{HEIGHT-22}" '
            'fill="#8b949e" font-size="10" '
            'text-anchor="middle" font-family="Arial">'
            f'{current_date.strftime("%d %b")}</text>'
        )


# Close SVG document
svg.append('</svg>')

# Save generated SVG file
with open("activity-graph.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(svg))

print("Graph generated successfully!")
print(f"Total contributions: {calendar['totalContributions']}")


