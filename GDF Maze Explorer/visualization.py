
"""Animation and evaluation layer for the Maze Explorer project.

The search lives in ``BFS/bfs.py`` and the window lives in ``interface.py``.
This module sits between the two and adds nothing to either:

* ``Visualizer`` replays a finished BFS result on the existing pygame window.
  Cells are coloured in the order BFS expanded them, the frontier (cells that
  were discovered but not expanded yet) stays visible while the search runs,
  and the shortest path is drawn once the search is over.
* ``run_evaluation`` runs the evaluation cases from the command line and
  prints execution time, nodes expanded, whether a solution exists and the
  path length. It opens no window.

Nothing here re-implements the search: the animation is built from the
``visited_order`` and ``path`` that ``bfs()`` already returns, plus
``get_neighbors`` from the same module. The frontier is derived exactly, not
guessed: in BFS every open neighbour of an expanded cell has been discovered,
so (open neighbours of the expanded cells) - (expanded cells) is the queue.
"""

import argparse
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BFS_DIR = os.path.join(HERE, "BFS")
for _path in (HERE, BFS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from bfs import bfs as bfs_search, get_neighbors  # noqa: E402
from maze import generate_random_maze  # noqa: E402

# Frontier colour. The palette itself lives in interface.py; this is only a
# fallback for an older interface.py that does not define it.
FRONTIER_COLOR = (224, 146, 60)

DEFAULT_FRAME_RATE = 60
DEFAULT_TARGET_FRAMES = 200      # the whole search takes about this many frames
DEFAULT_PATH_FRAMES = 30         # the final path is drawn over this many frames
DEFAULT_HOLD_MS = 800            # how long the finished picture stays before returning


def summary_text(result, elapsed=None):
    """One short line describing a finished search.

    The numbers live in the strip under the board (steps, cells visited, time),
    so this line only says what happened.
    """
    if result.get("found"):
        return "Solved \u00b7 the route is the shortest one"
    return "No path \u00b7 the goal is walled off"


class Visualizer:
    """Replays one BFS result on an existing ``interface.Interface`` window."""

    def __init__(self, interface, frame_rate=DEFAULT_FRAME_RATE,
                 target_frames=DEFAULT_TARGET_FRAMES,
                 path_frames=DEFAULT_PATH_FRAMES,
                 hold_ms=DEFAULT_HOLD_MS):
        self.iface = interface
        self.frame_rate = frame_rate
        self.target_frames = max(1, int(target_frames))
        self.path_frames = max(1, int(path_frames))
        self.hold_ms = hold_ms
        self.skipped = False
        self.quit_requested = False
        self._ui = None

    # ---------------------------------------------------------------- helpers
    @property
    def ui(self):
        """The interface module, for the geometry and colours it owns."""
        if self._ui is None:
            import interface as ui
            self._ui = ui
        return self._ui

    def _pump_events(self):
        """Keep the window alive during the animation. Returns False to stop."""
        import pygame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_requested = True
                return False
            if event.type == pygame.KEYDOWN:
                self.skipped = True          # any key: jump to the end
        return True

    def _paint(self, expanded, frontier, path):
        """Draw one frame: the interface's own window plus the frontier overlay."""
        import pygame
        ui = self.ui
        iface = self.iface
        iface.visited = set(expanded)
        iface.path = path
        draw_background = getattr(iface, "draw_background", None)
        if draw_background:
            draw_background()
        else:
            iface.screen.fill(getattr(ui, "PAGE", ui.WHITE))
        iface.draw_chrome()
        iface.draw_grid()
        draw_frontier = getattr(iface, "draw_frontier", None)
        if draw_frontier:
            # The interface draws the frontier itself, on top of the grid.
            draw_frontier(iface.screen, frontier)
        else:
            for row, col in frontier:
                # Same rectangle the grid draws, inset the same way, so the
                # frontier sits exactly on top of its cell.
                rect = ui.cell_rect(row, col).inflate(-2, -2)
                pygame.draw.rect(iface.screen, getattr(ui, "FRONTIER", FRONTIER_COLOR), rect)
        pygame.display.flip()

    # ----------------------------------------------------------------- public
    def animate(self, result, grid=None, elapsed=None):
        """Play the search, then the path. Returns the result unchanged."""
        grid = grid if grid is not None else self.iface.grid
        order = list(result.get("visited_order") or [])
        path = list(result.get("path") or [])
        found = bool(result.get("found"))
        goal = self.iface.goal
        iface = self.iface

        steps_per_frame = max(1, len(order) // self.target_frames)
        expanded = []
        seen = set()
        frontier = set()
        counter = 0

        iface.message = "Searching"
        iface.stats = {"steps": None, "visited": 0, "time_ms": None}
        self._paint(expanded, frontier, [])
        if not self._pump_events():
            return result

        for cell in order:
            expanded.append(cell)
            seen.add(cell)
            frontier.discard(cell)
            # The goal is never expanded: BFS stops when it is dequeued.
            if not (found and cell == goal):
                for neighbour in get_neighbors(cell, grid):
                    if neighbour not in seen and neighbour not in frontier:
                        frontier.add(neighbour)
            counter += 1
            if self.skipped:
                counter = steps_per_frame
            if counter >= steps_per_frame:
                counter = 0
                iface.stats["visited"] = len(expanded)
                self._paint(expanded, frontier, [])
                if self.frame_rate:
                    iface.clock.tick(self.frame_rate)
                if not self._pump_events():
                    return result

        iface.set_stats(result, elapsed)
        iface.message = summary_text(result, elapsed)
        self._paint(expanded, frontier, [])
        if not self._pump_events():
            return result

        # Draw the shortest path, if the search found one.
        if path:
            path_steps = max(1, len(path) // self.path_frames)
            for index in range(path_steps, len(path) + path_steps, path_steps):
                self._paint(expanded, set(), path[:min(index, len(path))])
                if self.frame_rate:
                    iface.clock.tick(self.frame_rate)
                if not self._pump_events():
                    return result
            self._paint(expanded, set(), path)

        if self.hold_ms:
            import pygame
            pygame.time.wait(int(self.hold_ms))
        return result


def animate_solution(interface, result, grid=None, elapsed=None, **options):
    """Convenience wrapper used by main.py."""
    return Visualizer(interface, **options).animate(result, grid=grid, elapsed=elapsed)


def show_result(interface, result, elapsed=None):
    """Show a finished search without animating it (``--no-animation``)."""
    interface.visited = set(result.get("visited_order") or [])
    interface.path = list(result.get("path") or [])
    interface.set_stats(result, elapsed)
    interface.message = summary_text(result, elapsed)
    return result


# ------------------------------------------------------------------ evaluation
def _case_from_bfs_test_1():
    grid = [
        [0, 0, 1, 0, 0],
        [1, 0, 1, 0, 1],
        [0, 0, 0, 0, 0],
        [0, 1, 1, 1, 0],
        [0, 0, 0, 0, 0],
    ]
    return grid, (0, 0), (4, 4)


def _case_from_bfs_test_2():
    grid = [
        [0, 1, 0],
        [1, 1, 1],
        [0, 1, 0],
    ]
    return grid, (0, 0), (2, 2)


def _case_from_bfs_test_3():
    return [[0, 0], [0, 0]], (0, 0), (0, 0)


def _sealed_case(rows, cols, seed):
    """A generated maze whose goal is walled in, so BFS must fail."""
    random.seed(seed)
    grid, start, goal = generate_random_maze(rows, cols)
    gr, gc = goal
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        r, c = gr + dr, gc + dc
        if 0 <= r < rows and 0 <= c < cols:
            grid[r][c] = 1
    grid[gr][gc] = 0
    return grid, start, goal


def build_cases(seed=7):
    """The evaluation cases: the three from test_bfs.py plus generated mazes."""
    cases = [
        ("test_bfs 1: solvable 5x5", *_case_from_bfs_test_1()),
        ("test_bfs 2: unsolvable 3x3", *_case_from_bfs_test_2()),
        ("test_bfs 3: start == goal", *_case_from_bfs_test_3()),
    ]
    for rows, cols in ((5, 5), (15, 15), (21, 31)):
        random.seed(seed)
        grid, start, goal = generate_random_maze(rows, cols)
        cases.append(("random %dx%d" % (rows, cols), grid, start, goal))
    cases.append(("random 21x31, sealed goal", *_sealed_case(21, 31, seed)))
    return cases


def _check_path(grid, start, goal, path):
    """A path is valid when it starts at start, ends at goal and only walks open cells."""
    if not path:
        return False
    if path[0] != start or path[-1] != goal:
        return False
    for row, col in path:
        if grid[row][col] != 0:
            return False
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return False
    return True


def run_evaluation(repeats=20, seed=7, out=None):
    """Run every evaluation case and print one row per case. No window."""
    out = out or sys.stdout
    rows = []
    header = "%-28s %-7s %-6s %-6s %-9s %-9s %s" % (
        "case", "grid", "found", "path", "expanded", "time(ms)", "path valid")
    print(header, file=out)
    print("-" * len(header), file=out)
    for name, grid, start, goal in build_cases(seed):
        timings = []
        result = None
        for _ in range(max(1, repeats)):
            started = time.perf_counter()
            result = bfs_search(grid, start, goal)
            timings.append(time.perf_counter() - started)
        mean_ms = sum(timings) / len(timings) * 1000.0
        best_ms = min(timings) * 1000.0
        valid = _check_path(grid, start, goal, result["path"]) if result["found"] else "-"
        rows.append({
            "case": name,
            "rows": len(grid),
            "cols": len(grid[0]),
            "found": result["found"],
            "path_length": len(result["path"]),
            "moves": max(0, len(result["path"]) - 1),
            "nodes_expanded": result["nodes_expanded"],
            "mean_ms": mean_ms,
            "best_ms": best_ms,
            "path_valid": valid,
        })
        print("%-28s %-7s %-6s %-6d %-9d %-9.3f %s" % (
            name,
            "%dx%d" % (len(grid), len(grid[0])),
            "yes" if result["found"] else "no",
            len(result["path"]),
            result["nodes_expanded"],
            mean_ms,
            valid,
        ), file=out)
    print("", file=out)
    print("time(ms) is the mean of %d runs of bfs() per case." % max(1, repeats), file=out)
    print("moves = path cells - 1: every step costs 1, so this is the BFS cost.", file=out)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Evaluate the BFS on the project's test cases and on generated mazes.")
    parser.add_argument("--repeats", type=int, default=20,
                        help="timed runs per case (default 20)")
    parser.add_argument("--seed", type=int, default=7,
                        help="seed for the generated mazes (default 7)")
    args = parser.parse_args(argv)
    run_evaluation(repeats=args.repeats, seed=args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
