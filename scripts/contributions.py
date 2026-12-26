"""Draws contributions.svg from the GitHub contribution calendar.

The workflow in .github/workflows/contributions.yml runs this once a day.
To preview it by hand, pass a JSON file of {"YYYY-MM-DD": count}.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

W, H, LEFT, TOP, STEP = 1200, 400, 62, 196, 20.6
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }"""


def load():
    if len(sys.argv) > 1:
        return json.load(open(sys.argv[1]))
    body = json.dumps({"query": QUERY, "variables": {"login": os.environ["LOGIN"]}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def draw(days):
    dates = sorted(days)
    first = dt.date.fromisoformat(dates[0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # back to Sunday
    total = sum(days.values())
    active = [d for d in dates if days[d]]
    best = max(days, key=lambda d: (days[d], d))
    best_day = dt.date.fromisoformat(best)

    def at(day):
        n = (dt.date.fromisoformat(day) - start).days
        return LEFT + n // 7 * STEP, TOP + n % 7 * STEP

    idle, nodes, months, seen = [], [], [], None
    for day in dates:
        x, y = at(day)
        n = days[day]
        if day[8:] == "01" or seen is None:
            seen = day[:7]
            if day[8:] == "01" and x < W - 80:
                months.append(f'<text x="{x:.0f}" y="{TOP - 22}">{dt.date.fromisoformat(day):%b}</text>')
        if n == 0:
            idle.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6"/>')
        else:
            r = min(5.5 + n * 0.45, 11)
            tone = "#dff1ff" if n >= 10 else "#7cc4ff" if n >= 4 else "#2e86ff"
            wait = (dates.index(day) % 31) / 10
            nodes.append(f'<circle class="glow" cx="{x:.1f}" cy="{y:.1f}" r="{r + 6:.1f}" style="animation-delay:{wait}s"/>'
                         f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{tone}"/>')

    points = [at(d) for d in active]
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) if len(points) > 1 else ""
    wire = ""
    if path:
        wire = (f'<path class="wire" d="{path}" pathLength="100"/>' + "".join(
            f'<circle r="3.4" fill="#fff"><animateMotion dur="12s" begin="-{i * 4}s" '
            f'repeatCount="indefinite" path="{path}"/></circle>' for i in range(3)))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{total} contributions in the last 12 months, on {len(active)} active days">
<style>text{{font-family:"Segoe UI",Helvetica,Arial,sans-serif;fill:#aab8dc;font-size:18px}}.big{{font-size:92px;font-weight:800;fill:#f3f6ff;letter-spacing:-4px}}.t{{font-size:27px;font-weight:700;fill:#f3f6ff}}.v{{font-size:31px;font-weight:800;fill:#7cc4ff}}.glow{{fill:#2e86ff;opacity:.18;animation:g 3.2s ease-in-out infinite}}@keyframes g{{50%{{opacity:.55}}}}.wire{{fill:none;stroke:#2e5bb8;stroke-width:1.6;opacity:.75}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="{W}" height="{H}" rx="20" fill="#040814"/>
<text class="big" x="50" y="116">{total}</text>
<text class="t" x="{74 + 54 * len(str(total))}" y="78">contributions</text><text x="{74 + 54 * len(str(total))}" y="110">in the last 12 months</text>
<g text-anchor="end"><text class="v" x="{W - 260}" y="80">{len(active)}</text><text x="{W - 260}" y="110">active days</text><text class="v" x="{W - 62}" y="80">{days[best]}</text><text x="{W - 62}" y="110">in one day, {best_day:%b} {best_day.day}</text></g>
<g>{"".join(months)}</g><g fill="#15234d">{"".join(idle)}</g>{wire}{"".join(nodes)}
<text x="{LEFT - 6}" y="{H - 34}" font-size="16">Bigger, brighter neurons mean more contributions that day.</text>
</svg>
'''


if __name__ == "__main__":
    with open("contributions.svg", "w") as f:
        f.write(draw(load()))
