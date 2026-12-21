
import random


def get_default_maze():
    grid = [
        [0, 0, 1, 0, 0],
        [1, 0, 1, 0, 1],
        [0, 0, 0, 0, 0],
        [0, 1, 1, 1, 0],
        [0, 0, 0, 0, 0]
    ]

    start = (0, 0)
    goal = (4, 4)

    return grid, start, goal


def generate_random_maze(rows=15, cols=15, rng=None):
    """Carve a random maze with a recursive backtracker (depth-first search).

    The maze is built on a lattice of cells that sit on the odd coordinates,
    so the cells and the walls between them never overlap: every cell starts
    as a wall and the carve opens it. Each step walks to a cell two squares
    away and opens the square in between, which is the doorway, so the whole
    lattice ends up connected and every cell is reachable from every other.

    The start is the first cell of the lattice and the goal is the last one,
    so both are always open and there is always a path between them.

    Returns (grid, start, goal), like the rest of the project expects.
    """

    if rows < 1 or cols < 1:
        raise ValueError("Rows and columns must be positive")

    rng = rng or random

    cell_rows = list(range(1, rows, 2))
    cell_cols = list(range(1, cols, 2))

    # A grid thinner than three cells has no room for walls around a cell.
    if not cell_rows or not cell_cols:
        grid = [[0] * cols for _ in range(rows)]
        return grid, (0, 0), (rows - 1, cols - 1)

    grid = [[1] * cols for _ in range(rows)]

    start = (cell_rows[0], cell_cols[0])
    grid[start[0]][start[1]] = 0

    visited = {start}
    stack = [start]

    while stack:

        row, col = stack[-1]

        # The cells two squares away that have not been carved yet.
        options = []

        for dr, dc in ((-2, 0), (2, 0), (0, -2), (0, 2)):

            neighbour = (row + dr, col + dc)

            if (0 < neighbour[0] < rows
                    and 0 < neighbour[1] < cols
                    and neighbour not in visited):
                options.append((neighbour, dr, dc))

        # A dead end: back up and try the previous cell again.
        if not options:
            stack.pop()
            continue

        (next_row, next_col), dr, dc = rng.choice(options)

        # Open the next cell and the doorway between the two.
        grid[row + dr // 2][col + dc // 2] = 0
        grid[next_row][next_col] = 0

        visited.add((next_row, next_col))
        stack.append((next_row, next_col))

    goal = (cell_rows[-1], cell_cols[-1])

    return grid, start, goal

def validate_maze(grid, start, goal):
    if not grid or not grid[0]:
        return False

    rows = len(grid)
    cols = len(grid[0])

    if any(len(row) != cols for row in grid):
        return False

    for row in grid:
        for cell in row:
            if cell not in (0, 1):
                return False

    if not (
        isinstance(start, tuple)
        and len(start) == 2
        and isinstance(goal, tuple)
        and len(goal) == 2
    ):
        return False

    start_row, start_col = start
    goal_row, goal_col = goal

    if not all(isinstance(x, int) for x in start + goal):
        return False

    if not (0 <= start_row < rows and 0 <= start_col < cols):
        return False

    if not (0 <= goal_row < rows and 0 <= goal_col < cols):
        return False

    if grid[start_row][start_col] == 1:
        return False

    if grid[goal_row][goal_col] == 1:
        return False

    return True


def print_maze(grid, start, goal):
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            position = (row, col)

            if position == start:
                print("S", end=" ")
            elif position == goal:
                print("G", end=" ")
            elif grid[row][col] == 1:
                print("#", end=" ")
            else:
                print(".", end=" ")

        print()


if __name__ == "__main__":

    print("DEFAULT MAZE")

    grid, start, goal = get_default_maze()

    print("Valid:", validate_maze(grid, start, goal))
    print("Start:", start)
    print("Goal:", goal)
    print_maze(grid, start, goal)

    print("\nRANDOM MAZE")

    grid, start, goal = generate_random_maze()

    print("Start:", start)
    print("Goal:", goal)
    print("Valid:", validate_maze(grid, start, goal))
    print_maze(grid, start, goal)

    print("\nTEST DIFFERENT SIZES")

    for rows, cols in [(5, 5), (10, 10), (20, 15)]:

        grid, start, goal = generate_random_maze(rows, cols)

        print(f"\nMaze size: {rows} x {cols}")
        print("Valid:", validate_maze(grid, start, goal))
        print_maze(grid, start, goal)


