
from collections import deque
def get_neighbors(position, grid):

    row, col = position

    directions = [
        (-1, 0),  # Up
        (1, 0),   # Down
        (0, -1),  # Left
        (0, 1)    # Right
    ]

    neighbors = []

    for dr, dc in directions:

        new_row = row + dr
        new_col = col + dc

        # Check grid boundaries
        if (0 <= new_row < len(grid)
                and 0 <= new_col < len(grid[0])):

            # Check if the cell is open
            if grid[new_row][new_col] == 0:

                neighbors.append((new_row, new_col))

    return neighbors

def bfs(grid, start, goal):

    # 1. Initialize the queue
    queue = deque([start])

    # 2. Mark the start as visited
    visited = {start}

    # 3. Store the parent of each cell
    parent = {start: None}

    # 4. Store the exploration order
    visited_order = []

    # 5. Count expanded nodes
    nodes_expanded = 0

    # 6. Start searching
    while queue:

        current = queue.popleft()

        visited_order.append(current)

        # Check if we reached the goal
        if current == goal:
            break

        nodes_expanded += 1

        # Explore neighboring cells
        for neighbor in get_neighbors(current, grid):

            if neighbor not in visited:

                visited.add(neighbor)

                parent[neighbor] = current

                queue.append(neighbor)

    # 7. Reconstruct the path
    path = []

    if goal in visited:

        current = goal

        while current is not None:

            path.append(current)

            current = parent[current]

        path.reverse()

    # 8. Return the results
    return {
        "found": goal in visited,
        "path": path,
        "visited_order": visited_order,
        "nodes_expanded": nodes_expanded
    }