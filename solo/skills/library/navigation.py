"""Grid planning with fully specified tie-breaking, so the same map always gives the same path."""

from __future__ import annotations

import heapq
import math

from ..core import skill
from ..mathx import integer, num, nums, obj, require

MAX_CELLS = 1_000_000

GRID = {"type": "array", "minItems": 1, "maxItems": 2000,
        "items": {"type": "string", "maxLength": 2000},
        "description": "occupancy rows, top row first; '.' free, '#' occupied (any char but '.' is occupied)"}


def _parse(grid):
    h, w = len(grid), len(grid[0])
    require(all(len(r) == w for r in grid), "invalid_args", "all grid rows must have the same length")
    require(h * w <= MAX_CELLS, "invalid_args", f"grid larger than {MAX_CELLS} cells")
    return h, w


@skill("inflate_obstacles", category="navigation",
       description="Grow every occupied cell by a radius (in cells, Euclidean) so a robot of that radius can be "
                   "planned as a point.",
       params=obj({"grid": GRID, "radius": integer("inflation radius, cells", minimum=0, maximum=50)},
                  ["grid", "radius"]))
def inflate_obstacles(grid, radius):
    h, w = _parse(grid)
    offs = [(dy, dx) for dy in range(-radius, radius + 1) for dx in range(-radius, radius + 1)
            if dy * dy + dx * dx <= radius * radius]
    out = [list(r) for r in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] != ".":
                for dy, dx in offs:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and out[yy][xx] == ".":
                        out[yy][xx] = "+"
    return {"grid": ["".join(r) for r in out]}


@skill("astar_grid", category="navigation",
       description="A* shortest path on a 2D occupancy grid (4- or 8-connected, no corner cutting). Ties are "
                   "broken by (f, h, row, col), so equal-cost maps always return the same path. Optionally "
                   "returns world coordinates from a resolution and origin.",
       params=obj({"grid": GRID, "start": nums("[row, col]", 2, 2), "goal": nums("[row, col]", 2, 2),
                   "connectivity": {"type": "integer", "enum": [4, 8], "default": 8},
                   "max_expansions": integer("search budget", minimum=1, maximum=MAX_CELLS, default=200000),
                   "resolution": num("meters per cell", exclusiveMinimum=0),
                   "origin": nums("world [x, y] of the centre of cell [0, 0]; rows grow along -y", 2, 2)},
                  ["grid", "start", "goal"]),
       examples=({"grid": ["....", ".##.", "...."], "start": [0, 0], "goal": [2, 3]},))
def astar_grid(grid, start, goal, connectivity, max_expansions, resolution=None, origin=None):
    h, w = _parse(grid)
    s, g = (int(start[0]), int(start[1])), (int(goal[0]), int(goal[1]))
    for name, (r, c) in (("start", s), ("goal", g)):
        require(0 <= r < h and 0 <= c < w, "invalid_args", f"{name} is outside the grid")
        require(grid[r][c] == ".", "blocked", f"{name} cell is occupied")
    moves = [(-1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (1, 0, 1.0)]
    if connectivity == 8:
        d = math.sqrt(2.0)
        moves += [(-1, -1, d), (-1, 1, d), (1, -1, d), (1, 1, d)]

    def heur(r, c):
        dr, dc = abs(r - g[0]), abs(c - g[1])
        if connectivity == 4:
            return float(dr + dc)
        return (math.sqrt(2.0) - 1.0) * min(dr, dc) + max(dr, dc)

    g_cost = {s: 0.0}
    parent = {s: None}
    heap = [(heur(*s), heur(*s), s[0], s[1])]
    closed = set()
    expansions = 0
    while heap:
        _, _, r, c = heapq.heappop(heap)
        if (r, c) in closed:
            continue
        if (r, c) == g:
            break
        closed.add((r, c))
        expansions += 1
        require(expansions <= max_expansions, "budget_exceeded", f"no path within {max_expansions} expansions")
        for dr, dc, cost in moves:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < h and 0 <= nc < w) or grid[nr][nc] != "." or (nr, nc) in closed:
                continue
            if dr and dc and (grid[r][nc] != "." or grid[nr][c] != "."):
                continue  # no corner cutting
            ng = g_cost[(r, c)] + cost
            if ng < g_cost.get((nr, nc), math.inf) - 1e-12:
                g_cost[(nr, nc)] = ng
                parent[(nr, nc)] = (r, c)
                hh = heur(nr, nc)
                heapq.heappush(heap, (ng + hh, hh, nr, nc))
    require(g in parent, "no_path", "goal is not reachable from start")
    path = []
    node = g
    while node is not None:
        path.append([node[0], node[1]])
        node = parent[node]
    path.reverse()
    out = {"path": path, "cost": g_cost[g], "expansions": expansions}
    if resolution is not None:
        ox, oy = origin or [0.0, 0.0]
        out["path_world"] = [[ox + c * resolution, oy - r * resolution] for r, c in path]
        out["length_m"] = g_cost[g] * resolution
    return out
