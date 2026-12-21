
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


def generate_random_maze(rows=15, cols=15):
    if rows < 1 or cols < 1:
        raise ValueError("Rows and columns must be positive")

    grid = []

    for row in range(rows):
        current_row = []

        for col in range(cols):
            if random.random() < 0.28:
                current_row.append(1)
            else:
                current_row.append(0)

        grid.append(current_row)

    start = (0, 0)
    goal = (rows - 1, cols - 1)

    row = 0
    col = 0

    while row < rows - 1 or col < cols - 1:
        grid[row][col] = 0

        if row == rows - 1:
            col += 1
        elif col == cols - 1:
            row += 1
        elif random.choice([True, False]):
            row += 1
        else:
            col += 1

    grid[start[0]][start[1]] = 0
    grid[goal[0]][goal[1]] = 0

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

