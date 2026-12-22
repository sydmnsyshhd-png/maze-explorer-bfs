
import os
import sys

# The search lives next to this file; make it importable from any folder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bfs import bfs


def check(condition, message):
    """Fail the test with a readable message instead of a bare assert."""
    if not condition:
        raise AssertionError(message)


def check_path(grid, start, goal, path):
    """A path is correct when it starts at start, ends at goal and steps
    through open cells one square at a time."""
    check(path[0] == start, "path starts at %s, expected %s" % (path[0], start))
    check(path[-1] == goal, "path ends at %s, expected %s" % (path[-1], goal))

    for row, col in path:
        check(grid[row][col] == 0, "path walks through a wall at %s" % ((row, col),))

    for first, second in zip(path, path[1:]):
        distance = abs(first[0] - second[0]) + abs(first[1] - second[1])
        check(distance == 1, "path jumps from %s to %s" % (first, second))


def run_test(title, grid, start, goal):
    """Run one case and print what this script always printed."""
    print(title)

    result = bfs(grid, start, goal)

    print("Found:", result["found"])
    print("Path:", result["path"])
    print("Nodes Expanded:", result["nodes_expanded"])
    print()

    return result


# ========== TEST 1: Solvable Maze ==========
def test_solvable_maze():
    grid = [
        [0, 0, 1, 0, 0],
        [1, 0, 1, 0, 1],
        [0, 0, 0, 0, 0],
        [0, 1, 1, 1, 0],
        [0, 0, 0, 0, 0]
    ]

    start = (0, 0)
    goal = (4, 4)

    result = run_test("TEST 1: Solvable Maze", grid, start, goal)

    check(result["found"] is True, "the maze is solvable, expected found=True")
    # 9 cells = 8 moves, and BFS must return the shortest route.
    check(len(result["path"]) == 9,
          "expected the shortest path to be 9 cells, got %d" % len(result["path"]))
    check_path(grid, start, goal, result["path"])
    check(result["nodes_expanded"] == 16,
          "expected 16 expanded nodes, got %d" % result["nodes_expanded"])
    check(result["visited_order"][0] == start,
          "the search must start at the start cell")
    check(len(result["visited_order"]) == len(set(result["visited_order"])),
          "no cell may be expanded twice")


# ========== TEST 2: Unsolvable Maze ==========
def test_unsolvable_maze():
    grid = [
        [0, 1, 0],
        [1, 1, 1],
        [0, 1, 0]
    ]

    start = (0, 0)
    goal = (2, 2)

    result = run_test("TEST 2: Unsolvable Maze", grid, start, goal)

    check(result["found"] is False, "the goal is walled off, expected found=False")
    check(result["path"] == [], "no path may be returned when there is none")
    check(result["nodes_expanded"] == 1,
          "only the start can be expanded, got %d" % result["nodes_expanded"])
    check(result["visited_order"] == [start],
          "only the start can be visited, got %s" % (result["visited_order"],))


# ========== TEST 3: Start Equals Goal ==========
def test_start_equals_goal():
    grid = [
        [0, 0],
        [0, 0]
    ]

    start = (0, 0)
    goal = (0, 0)

    result = run_test("TEST 3: Start Equals Goal", grid, start, goal)

    check(result["found"] is True, "start is the goal, expected found=True")
    check(result["path"] == [start],
          "the path is the single start cell, got %s" % (result["path"],))
    check(result["nodes_expanded"] == 0,
          "the goal is dequeued at once, so nothing is expanded, got %d"
          % result["nodes_expanded"])


def main():
    tests = [test_solvable_maze, test_unsolvable_maze, test_start_equals_goal]

    for test in tests:
        test()

    print("All %d tests passed." % len(tests))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as error:
        print("FAILED:", error)
        sys.exit(1)
