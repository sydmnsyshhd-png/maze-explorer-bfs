


from bfs import bfs

# ========== TEST 1: Solvable Maze ==========
print("TEST 1: Solvable Maze")

grid = [
    [0, 0, 1, 0, 0],
    [1, 0, 1, 0, 1],
    [0, 0, 0, 0, 0],
    [0, 1, 1, 1, 0],
    [0, 0, 0, 0, 0]
]

start = (0, 0)
goal = (4, 4)

result = bfs(grid, start, goal)

print("Found:", result["found"])
print("Path:", result["path"])
print("Nodes Expanded:", result["nodes_expanded"])
print()


# ========== TEST 2: Unsolvable Maze ==========
print("TEST 2: Unsolvable Maze")

grid = [
    [0, 1, 0],
    [1, 1, 1],
    [0, 1, 0]
]

start = (0, 0)
goal = (2, 2)

result = bfs(grid, start, goal)

print("Found:", result["found"])
print("Path:", result["path"])
print("Nodes Expanded:", result["nodes_expanded"])
print()


# ========== TEST 3: Start Equals Goal ==========
print("TEST 3: Start Equals Goal")

grid = [
    [0, 0],
    [0, 0]
]

start = (0, 0)
goal = (0, 0)

result = bfs(grid, start, goal)

print("Found:", result["found"])
print("Path:", result["path"])
print("Nodes Expanded:", result["nodes_expanded"])
