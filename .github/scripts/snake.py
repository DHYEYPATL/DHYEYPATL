"""Draw the contribution graph with a snake that roams it without eating anything."""
import heapq, json, os, urllib.request

ROWS, STEP, SIZE, LENGTH, SPEED = 7, 21, 17, 6, 0.14
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
FILL = ["#1b2334", "#0e4429", "#006d32", "#26a641", "#39d353"]
BODY = ["#f472b6", "#d77fe0", "#a78bfa", "#7aa9f7", "#4cc0f2", "#22d3ee"]
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def fetch(user, token):
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar"
             "{weeks{contributionDays{weekday contributionLevel}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {(x, d["weekday"]): LEVELS.index(d["contributionLevel"])
            for x, week in enumerate(weeks) for d in week["contributionDays"]}


def route(grid, start, heading, goal):
    """Cheapest path to goal: contributed cells cost more, and no U-turns."""
    queue, seen = [(0, start, heading, [])], set()
    while queue:
        cost, cell, head, path = heapq.heappop(queue)
        if cell == goal and path:
            return path, head
        if (cell, head) in seen:
            continue
        seen.add((cell, head))
        for i, (dx, dy) in enumerate(DIRS):
            if head is not None and i == head ^ 1:
                continue
            nxt = (cell[0] + dx, cell[1] + dy)
            if nxt in grid:
                step = 1 + (25 if grid[nxt] else 0) + (0.3 if i != head else 0)
                heapq.heappush(queue, (cost + step, nxt, i, path + [nxt]))
    raise ValueError(f"no route to {goal}")


def loop(grid):
    """Closed tour: left to right, then back again along different rows."""
    width = max(x for x, _ in grid) + 1
    out = list(range(4, width - 1, 7))
    stops = [(x, 1 if i % 2 == 0 else 5) for i, x in enumerate(out)]
    stops += [(x - 3, 5 if i % 2 == 0 else 1) for i, x in reversed(list(enumerate(out)))]
    points = []
    for x, y in stops:  # snap each stop to the nearest empty cell
        near = [c for c in grid if abs(c[0] - x) <= 2]
        points.append(min(near, key=lambda c: (grid[c] > 0, abs(c[0] - x) + abs(c[1] - y))))
    cell, head, path = points[-1], None, []
    for goal in points + points[:1]:
        if goal != cell:
            leg, head = route(grid, cell, head, goal)
            path += leg
            cell = goal
    first = path.index(points[0])
    last = len(path) - 1 - path[::-1].index(points[0])
    return path[first:last]


def render(grid):
    path = loop(grid)
    n, dur = len(path), len(path) * SPEED
    width = (max(x for x, _ in grid) + 1) * STEP
    w, h, left = 1200, ROWS * STEP + 36, (1200 - width + STEP - SIZE) / 2

    def pos(c):
        return f"translate({c[0] * STEP}px,{c[1] * STEP}px)"

    frames = "".join(f"{i * 100 / n:.3f}%{{transform:{pos(c)}}}" for i, c in enumerate(path))
    frames += f"100%{{transform:{pos(path[0])}}}"
    cells = "".join(f'<rect x="{x * STEP}" y="{y * STEP}" width="{SIZE}" height="{SIZE}" rx="4" fill="{FILL[v]}"/>'
                    for (x, y), v in sorted(grid.items()))
    snake = ""
    for k in reversed(range(LENGTH)):
        inset = 1 + k * 0.7
        start = path[-k % n]
        eyes = ('<circle cx="6" cy="7" r="2" fill="#0b0f19"/><circle cx="11" cy="7" r="2" fill="#0b0f19"/>'
                if k == 0 else "")
        snake += (f'<g style="transform:{pos(start)};animation:m {dur:.2f}s linear {-(dur - k * SPEED) % dur:.3f}s infinite">'
                  f'<rect x="{inset}" y="{inset}" width="{SIZE - 2 * inset}" height="{SIZE - 2 * inset}" rx="5" '
                  f'fill="{BODY[k]}" fill-opacity="{0.95 - k * 0.08:.2f}"/>{eyes}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>@keyframes m{{{frames}}}</style><rect width="{w}" height="{h}" rx="18" fill="#0b0f19"/>'
            f'<g transform="translate({left},20)">{cells}{snake}</g></svg>')


if __name__ == "__main__":
    grid = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    os.makedirs("dist", exist_ok=True)
    with open("dist/snake.svg", "w") as f:
        f.write(render(grid))
