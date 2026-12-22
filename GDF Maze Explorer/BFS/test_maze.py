
import os
import random
import sys

# maze.py sits one folder up, bfs.py sits next to this file.
HERE = os.path.dirname(os.path.abspath(__file__))
for _path in (os.path.dirname(HERE), HERE):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from bfs import bfs
from maze import generate_random_maze, get_default_maze, validate_maze


def check(condition, message):
    """Fail the test with a readable message instead of a bare assert."""
    if not condition:
        raise AssertionError(message)


def check_border_is_solid(grid):
    """The outer ring must stay wall, so a search cannot walk round the rim."""
    rows, cols = len(grid), len(grid[0])
    for col in range(cols):
        check(grid[0][col] == 1, "top border is open at (0, %d)" % col)
        check(grid[rows - 1][col] == 1,
              "bottom border is open at (%d, %d)" % (rows - 1, col))
    for row in range(rows):
        check(grid[row][0] == 1, "left border is open at (%d, 0)" % row)
        check(grid[row][cols - 1] == 1,
              "right border is open at (%d, %d)" % (row, cols - 1))


def check_path(grid, start, goal, path):
    """A path is correct when it starts at start, ends at goal and steps
    through open cells one square at a time."""
    check(path[0] == start, "path starts at %s, expected %s" % (path[0], start))
    check(path[-1] == goal, "path ends at %s, expected %s" % (path[-1], goal))
    for row, col in path:
        check(grid[row][col] == 0,
              "path walks through a wall at %s" % ((row, col),))
    for first, second in zip(path, path[1:]):
        distance = abs(first[0] - second[0]) + abs(first[1] - second[1])
        check(distance == 1, "path jumps from %s to %s" % (first, second))


def shortest_distance(grid, start, goal):
    """An independent breadth-first search, used only to check the real one.

    Deliberately written a different way (a list as the queue, a distance
    table instead of a parent table) so a mistake in bfs.py cannot hide here.
    """
    distances = {start: 0}
    queue = [start]
    for cell in queue:
        row, col = cell
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            neighbour = (row + dr, col + dc)
            inside = (0 <= neighbour[0] < len(grid)
                      and 0 <= neighbour[1] < len(grid[0]))
            if not inside or grid[neighbour[0]][neighbour[1]] == 1:
                continue
            if neighbour not in distances:
                distances[neighbour] = distances[cell] + 1
                queue.append(neighbour)
    return distances.get(goal)


# ========== TEST 1: The fixed 5 x 5 maze ==========
def test_default_maze():
    print("TEST 1: Default 5 x 5 maze")

    grid, start, goal = get_default_maze()

    check(validate_maze(grid, start, goal), "the default maze must be valid")
    result = bfs(grid, start, goal)
    check(result["found"] is True, "the default maze is solvable")
    check_path(grid, start, goal, result["path"])
    check(len(result["path"]) == 5,
          "the shortest path is 5 cells, got %d" % len(result["path"]))
    print("  path cells:", len(result["path"]))
    print()


# ========== TEST 2: Every generated maze is valid and solvable ==========
def test_generated_mazes_are_solvable():
    print("TEST 2: Generated mazes are valid and solvable")

    sizes = [(5, 5), (7, 9), (15, 15), (21, 31), (21, 30), (22, 31)]
    checked = 0

    for rows, cols in sizes:
        for seed in range(10):
            grid, start, goal = generate_random_maze(
                rows, cols, rng=random.Random(seed))

            check(len(grid) == rows and len(grid[0]) == cols,
                  "%dx%d came back as %dx%d" % (rows, cols, len(grid),
                                                len(grid[0])))
            check(validate_maze(grid, start, goal),
                  "%dx%d seed %d is not a valid maze" % (rows, cols, seed))
            check_border_is_solid(grid)
            check(grid[start[0]][start[1]] == 0,
                  "%dx%d seed %d puts the start on a wall" % (rows, cols, seed))
            check(grid[goal[0]][goal[1]] == 0,
                  "%dx%d seed %d puts the goal on a wall" % (rows, cols, seed))

            result = bfs(grid, start, goal)
            check(result["found"] is True,
                  "%dx%d seed %d has no path, the generator must always "
                  "produce a solvable maze" % (rows, cols, seed))
            check_path(grid, start, goal, result["path"])
            checked += 1

    print("  %d generated mazes checked, all valid and solvable" % checked)
    print()


# ========== TEST 3: BFS returns the shortest path ==========
def test_shortest_path_matches_reference():
    print("TEST 3: BFS returns the shortest path")

    for seed in range(5):
        grid, start, goal = generate_random_maze(15, 15, rng=random.Random(seed))

        result = bfs(grid, start, goal)
        expected = shortest_distance(grid, start, goal)
        moves = len(result["path"]) - 1

        check(expected is not None, "seed %d has no path" % seed)
        check(moves == expected,
              "seed %d: BFS used %d moves, the shortest is %d"
              % (seed, moves, expected))

    print("  5 mazes: BFS length equals the reference distance every time")
    print()


# ========== TEST 4: The validator rejects malformed mazes ==========
def test_validator_rejects_bad_input():
    print("TEST 4: The validator rejects malformed mazes")

    bad = [
        ("empty grid", [], (0, 0), (0, 0)),
        ("ragged grid", [[0, 0], [0]], (0, 0), (1, 0)),
        ("not only 0 and 1", [[0, 2], [0, 0]], (0, 0), (1, 1)),
        ("start on a wall", [[1, 0], [0, 0]], (0, 0), (1, 1)),
        ("goal on a wall", [[0, 1], [0, 0]], (0, 0), (0, 1)),
        ("start outside the grid", [[0, 0], [0, 0]], (5, 5), (1, 1)),
        ("goal outside the grid", [[0, 0], [0, 0]], (0, 0), (-1, 0)),
        ("start is not a pair", [[0, 0], [0, 0]], 0, (1, 1)),
    ]

    for name, grid, start, goal in bad:
        check(validate_maze(grid, start, goal) is False,
              "the validator accepted a maze with: %s" % name)

    good = [[0, 0], [0, 0]]
    check(validate_maze(good, (0, 0), (1, 1)) is True,
          "the validator rejected a maze that is fine")

    print("  %d malformed mazes rejected, a good one accepted" % len(bad))
    print()


def main():
    tests = [
        test_default_maze,
        test_generated_mazes_are_solvable,
        test_shortest_path_matches_reference,
        test_validator_rejects_bad_input,
    ]

    for test in tests:
        test()

    print("All %d generator tests passed." % len(tests))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as error:
        print("FAILED:", error)
        sys.exit(1)
