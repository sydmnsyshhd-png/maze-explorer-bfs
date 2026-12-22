"""Maze Explorer - program entry point.

The project is written in three parts and this file is what joins them:

* ``maze.py``        builds the maze            -> the Generate button
* ``BFS/bfs.py``     searches it                -> the Solve button
* ``interface.py``   the pygame window          -> the app itself
* ``visualization.py`` animates the search      -> used by Solve

The three parts keep their own signatures, so the small adapters below
translate between them instead of editing anyone else's file:

* ``interface.on_generate(rows, cols)`` expects a grid back, while
  ``maze.generate_random_maze(rows, cols)`` returns ``(grid, start, goal)``.
  The adapter hands the grid back and keeps the interface's start and goal in
  step with the maze that was just generated.
* ``interface.on_solve(interface)`` expects a callback that puts the answer on
  the window, while ``bfs(grid, start, goal)`` returns a result dict. The
  adapter runs the search, times it, and hands the result to visualization.py.

Run it:

    python main.py               open the window
    python main.py --eval        run the evaluation cases, no window
    python main.py --demo        generate + solve once, no window (for testing)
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

import interface as interface_module  # noqa: E402
import visualization  # noqa: E402
from bfs import bfs as bfs_search  # noqa: E402
from maze import generate_random_maze  # noqa: E402


# ------------------------------------------------------------------- adapters
def make_generate_callback(iface, seed=None):
    """Adapt maze.py's generator to what the interface expects from Generate."""

    def on_generate(rows, cols):
        if seed is not None:
            random.seed(seed)
        grid, start, goal = generate_random_maze(rows, cols)
        # The generator decides where the maze starts and ends, so the
        # interface has to move its markers to match, otherwise Solve would
        # search from a point the generator never used.
        iface.start, iface.goal = start, goal
        grid[start[0]][start[1]] = 0
        grid[goal[0]][goal[1]] = 0
        return grid

    return on_generate


def make_solve_callback(animate=True, visualizer_options=None):
    """Adapt bfs.py's result to what the interface expects from Solve."""

    def on_solve(iface):
        grid, start, goal = iface.grid, iface.start, iface.goal
        # A wall drawn on top of the markers would trap the search; the
        # interface already clears them after Generate, this keeps the same
        # guarantee when the grid was edited by hand.
        grid[start[0]][start[1]] = 0
        grid[goal[0]][goal[1]] = 0

        started = time.perf_counter()
        result = bfs_search(grid, start, goal)
        elapsed = time.perf_counter() - started
        result["elapsed"] = elapsed

        if animate:
            visualization.animate_solution(
                iface, result, grid=grid, elapsed=elapsed,
                **(visualizer_options or {}))
        else:
            visualization.show_result(iface, result, elapsed)
        return result

    return on_solve


def build_interface(animate=True, seed=None, visualizer_options=None):
    """Create the window with Generate and Solve already wired up."""
    iface = interface_module.Interface()
    iface.on_generate = make_generate_callback(iface, seed=seed)
    iface.on_solve = make_solve_callback(animate=animate,
                                         visualizer_options=visualizer_options)
    # The window opens on a maze that can be solved straight away, never on a
    # blank board. Reset still gives you an empty grid to draw on.
    iface.start_new_maze()
    return iface


# ---------------------------------------------------------------------- modes
def run_app(animate=True, seed=None, speed=1.0):
    """Open the window and run it."""
    speed = max(0.1, float(speed))
    options = {"target_frames": max(1, int(visualization.DEFAULT_TARGET_FRAMES / speed))}
    iface = build_interface(animate=animate, seed=seed, visualizer_options=options)
    iface.run()


def run_demo(animate=True, seed=None, rows=21, cols=31):
    """Generate, solve and animate once without a visible window."""
    options = {"target_frames": 20, "path_frames": 10, "hold_ms": 0}
    iface = build_interface(animate=animate, seed=seed, visualizer_options=options)
    iface.click_button("Generate")
    generated = (len(iface.grid), len(iface.grid[0]), iface.start, iface.goal)
    iface.click_button("Solve")

    print("grid: %dx%d" % (generated[0], generated[1]))
    print("start: %s  goal: %s" % (generated[2], generated[3]))
    print("start is open: %s  goal is open: %s" % (
        iface.grid[iface.start[0]][iface.start[1]] == 0,
        iface.grid[iface.goal[0]][iface.goal[1]] == 0))
    print("path cells: %d  visited: %d" % (len(iface.path), len(iface.visited)))
    print("message: %s" % iface.message)
    if iface.path:
        print("path starts at %s and ends at %s: %s" % (
            iface.path[0], iface.path[-1],
            iface.path[0] == iface.start and iface.path[-1] == iface.goal))
    return iface


def main(argv=None):
    parser = argparse.ArgumentParser(description="Maze Explorer - BFS on a grid maze.")
    parser.add_argument("--eval", action="store_true",
                        help="run the evaluation cases and exit (no window)")
    parser.add_argument("--demo", action="store_true",
                        help="generate and solve once, headless, then exit")
    parser.add_argument("--no-animation", action="store_true",
                        help="show the answer at once instead of animating the search")
    parser.add_argument("--speed", type=float, default=1.0,
                        help="animation speed multiplier (2 = twice as fast)")
    parser.add_argument("--seed", type=int, default=None,
                        help="seed for the maze generator (makes Generate repeatable)")
    parser.add_argument("--repeats", type=int, default=20,
                        help="timed runs per case with --eval (default 20)")
    args = parser.parse_args(argv)

    if args.eval:
        visualization.run_evaluation(repeats=args.repeats,
                                     seed=7 if args.seed is None else args.seed)
        return 0

    if args.demo:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        run_demo(animate=not args.no_animation, seed=args.seed)
        return 0

    run_app(animate=not args.no_animation, seed=args.seed, speed=args.speed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
