
# Maze Explorer - Breadth-First Search (BFS)

AI course team project.

![The Maze Explorer window on a generated 21 x 31 maze](maze-explorer.png)

## What it does

Solves a 2-D grid maze level by level to find the shortest unweighted path, and
visualises both the visited cells and the final route. Every edge costs the same,
so BFS returns the shortest path.

The window opens on a generated maze and can switch to a board you draw
yourself; the generated maze is view-only, the drawn one takes your walls.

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

3. Use the toolbar. The window opens on a generated maze, so **Solve** works
   straight away.

   - **Solve** runs BFS and animates the search: cells fill in the order BFS
     expands them, the frontier stays a different colour, and the shortest
     path is drawn at the end as one continuous line in the accent colour,
     which changes on every Generate.
   - **Generate** builds a new random maze and switches back to it.
   - **Reset** clears the result and leaves the board as it is, ready for
     another Solve.
   - **Board: Generated maze / Draw your own** switches between the maze the
     generator made and a board you build yourself.

   The generated maze is view-only: a click or a drag on it changes nothing.

   On your own board the drawing tools appear in the same bar. **Wall** is the
   default: left click draws a wall, right click erases one, and dragging draws
   a run of them. **Start** and **Goal** place a marker, then the tool goes back
   to Wall. **Clear board** empties the board, and its outer frame stays closed
   so the search cannot walk round the outside. Solve works the same way on
   both boards.

   The strip under the board reports the search in plain numbers: the steps in
   the shortest path, the cells BFS visited, and how long it took.

4. Run the evaluation cases without opening a window (execution time, nodes
   expanded, whether a path exists and its length):

   ```
   python main.py --eval
   ```

   or, from the same folder, `python visualization.py`.

5. Run the tests, from the folder that holds the code:

   ```
   cd BFS
   python test_bfs.py
   python test_maze.py
   ```

   `test_bfs.py` checks the search on three fixed mazes: a solvable one, one
   whose exit is walled in, and one where the start is the exit. `test_maze.py`
   checks the generator and the validator: sixty generated mazes over six grid
   sizes are all valid, closed and solvable, the shortest path is compared
   against a second independent search, and the validator is fed malformed
   mazes to make sure it rejects them. Both scripts print every case and exit
   non-zero if one of them fails, so they work as regression tests as well as
   demos.

Options for `main.py`: `--no-animation` shows the answer without animating the
search, `--speed 2` animates twice as fast, and `--seed 3` makes **Generate**
repeatable.

