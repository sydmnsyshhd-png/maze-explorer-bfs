# Maze Explorer - Breadth-First Search (BFS)

AI course team project.

## What it does

Solves a 2-D grid maze level by level to find the shortest unweighted path, and
visualises both the visited cells and the final route. Every edge costs the same,
so BFS returns the shortest path.

## Tools

- Python
- A queue-based BFS
- Pygame for the visualisation

## Problem formulation

- **State**: a (row, column) cell in a 2-D grid maze.
- **Actions**: moves into open neighbouring cells.
- **Goal**: the exit.
- **Cost**: every step costs 1.

## Key steps

1. Generate a 2-D grid maze.
2. Define the start and the goal.
3. Implement BFS with a queue.
4. Track parent nodes for path reconstruction.
5. Visualise the search in Pygame.

## How to run

You need Python 3.8 or newer.

1. Install the only dependency:

   ```
   pip install -r requirements.txt
   ```

2. Start the app from the folder that holds the code:

   ```
   cd "GDF Maze Explorer"
   python main.py
   ```

3. Use the buttons:

   - **Generate** builds a new random maze and moves the start and goal to it.
   - **Solve** runs BFS and animates the search: visited cells fill in the
     order BFS expands them, the frontier stays a different colour, and the
     shortest path is drawn at the end as one continuous line in the accent
     colour, which changes on every Generate.
   - **Start** / **Goal** let you move the two markers.
   - **Clear** clears the search result, **Reset** returns to an empty grid.
   - Left click draws a wall, right click erases one.

4. Run the evaluation cases without opening a window (execution time, nodes
   expanded, whether a path exists and its length):

   ```
   python main.py --eval
   ```

   or, from the same folder, `python visualization.py`.

5. Run the BFS tests:

   ```
   cd BFS
   python test_bfs.py
   ```

   The script prints each case and exits non-zero if one of them fails, so it
   works as a regression test as well as a demo.

Options for `main.py`: `--no-animation` shows the answer without animating the
search, `--speed 2` animates twice as fast, and `--seed 3` makes **Generate**
repeatable.

