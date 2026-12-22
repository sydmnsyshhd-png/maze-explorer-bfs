
"""Maze Explorer - the pygame window.

The window is a small tool, not a poster: one flat page, one framed board, a
toolbar that says which action is primary, a board bar that says whose maze is
on screen, and a status strip under the board that reports the search in plain
numbers.

Nothing here decides anything about the maze or the search. The generator is
called through ``on_generate`` and the search through ``on_solve``, exactly as
before; this module only paints and handles input.

Two modes, one control. A generated maze is what the app opens on, and it is
view-only: no click or drag changes a wall, the start or the goal. The board bar
switches to a board of your own, and only there do the drawing tools appear
(Wall, Start, Goal); Generate goes back to a generated maze.

Colour rule: every state colour (wall, visited, frontier, start, goal) is
fixed. The accent, which the route and the explorer wear, is the only colour
that cycles, and Generate advances it.
"""

import math
import random
import sys

import pygame

# ===== Layout =====
ROWS, COLS = 21, 31          # grid size
CELL = 24                    # cell size in pixels

MARGIN = 24                  # the one left edge everything shares
HEADER_H = 64                # title band
TOOLBAR_H = 48               # action row: Solve, Generate, Reset
TOOLS_H = 44                 # board bar: the mode switch and the drawing tools
GAP = 16                     # air between the board bar and the board
BAR = HEADER_H + TOOLBAR_H + TOOLS_H + GAP        # first grid row on screen

BOARD_W, BOARD_H = COLS * CELL, ROWS * CELL
STRIP_H = 50                 # status strip under the board
BOTTOM_PAD = 16

WIDTH = BOARD_W + 2 * MARGIN
HEIGHT = BAR + BOARD_H + STRIP_H + BOTTOM_PAD

BTN_H = 34
BTN_RADIUS = 8
SEG_W = 62                   # one segment of the Wall / Start / Goal control
STAT_RADIUS = 4.0

# ===== Palette =====
BG_TOP = (248, 246, 252)     # page, top
BG_BOTTOM = (231, 236, 246)  # page, bottom
PAGE = (245, 246, 250)       # flat fallback for the page
PANEL = (255, 255, 255)      # the board
INK = (28, 38, 54)           # headings and primary text
INK_SOFT = (72, 86, 104)     # secondary text
MUTED = (110, 122, 138)      # labels, units
BORDER = (222, 227, 236)     # hairlines and button edges
GRID_LINE = (238, 241, 247)  # the cell grid inside the board

WALL = (38, 44, 70)          # the maze
VISITED = (191, 204, 232)    # cells the search expanded
FRONTIER = (226, 132, 52)    # cells the search will expand next
START = (30, 148, 114)
GOAL = (196, 66, 92)

BTN_FILL = (255, 255, 255)
BTN_BORDER = (205, 212, 226)
BTN_HOVER = (246, 248, 253)
TRACK = (238, 241, 247)      # the track behind a segmented control
HOVER_CELL = (240, 244, 252)  # the cell under the mouse, drawing mode only
TEXT_LIGHT = (255, 255, 255)

# The accent only dresses the route and the explorer. Generate advances it.
ACCENTS = (
    {"name": "Blue", "path": (62, 110, 208)},
    {"name": "Red", "path": (198, 68, 84)},
    {"name": "Purple", "path": (132, 84, 208)},
)
ACCENT_START = 2             # opens on the approved purple

FONT_STACK = "segoeui,calibri,quicksand,ubuntu,dejavusans,arial"

# Soft colour clouds behind the board, as (x, y, radius, colour, peak alpha).
BLOBS = (
    (0.04, -0.04, 380, (255, 232, 220), 90),
    (1.00, 0.02, 330, (206, 208, 250), 80),
    (0.46, 1.06, 420, (212, 240, 234), 60),
)


def lerp(a, b, t):
    """Blend two colours, t from 0 to 1."""
    return (int(round(a[0] + (b[0] - a[0]) * t)),
            int(round(a[1] + (b[1] - a[1]) * t)),
            int(round(a[2] + (b[2] - a[2]) * t)))


def cell_rect(row, col):
    """The screen rectangle of one grid cell. Everything that draws a cell
    (this module and visualization.py) goes through here."""
    return pygame.Rect(MARGIN + col * CELL, BAR + row * CELL, CELL, CELL)


def radial(size, colour, peak):
    """A soft round blob: opaque in the middle, fading to nothing at the rim."""
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    centre = (size - 1) / 2.0
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - centre, y - centre) / centre
            if d >= 1.0:
                continue
            alpha = int(peak * (1.0 - d) ** 1.5)
            if alpha:
                surface.set_at((x, y), (colour[0], colour[1], colour[2], alpha))
    return surface


class Interface:
    def __init__(self, on_generate=None, on_solve=None):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Maze Explorer")
        self.title_font = pygame.font.SysFont(FONT_STACK, 20, bold=True)
        self.subtitle_font = pygame.font.SysFont(FONT_STACK, 11)
        self.button_font = pygame.font.SysFont(FONT_STACK, 13)
        self.body_font = pygame.font.SysFont(FONT_STACK, 12)
        self.label_font = pygame.font.SysFont(FONT_STACK, 11)
        self.stat_font = pygame.font.SysFont(FONT_STACK, 14, bold=True)
        self.marker_font = pygame.font.SysFont(FONT_STACK, 10, bold=True)
        self.clock = pygame.time.Clock()
        self.on_generate = on_generate
        self.on_solve = on_solve
        self.hover = None                # button under the mouse
        self.pressed = None
        self.hand_cursor = False
        self.grid = [[0] * COLS for _ in range(ROWS)]
        self.start, self.goal = (1, 1), (ROWS - 2, COLS - 2)
        self.clear_path()
        self.accent_index = ACCENT_START
        self.accent = ACCENTS[self.accent_index]
        self.mode = "generated"          # generated / draw
        self.tool = "wall"               # wall / start / goal, drawing mode only
        self.paint = 1                   # 1 draws a wall, 0 erases
        self.hover_cell = None           # grid cell under the mouse
        self.boards = {"generated": None, "draw": None}
        self.buttons = self.make_buttons()
        self.background = self.make_background()
        self._glows = {}
        self._walls = None
        self._wall_key = None
        # The window always opens on a real maze: a blank board would be a
        # dead end for anyone who never finds the drawing mode.
        self.start_new_maze()

    # ===== state =====
    def reset(self):
        """Drop the result and leave the board exactly as it is."""
        self.clear_path()
        self.message = "Ready \u00b7 press Solve"

    def store_board(self):
        """Remember the board of the mode being left, so coming back finds it."""
        self.boards[self.mode] = {
            "grid": self.grid, "start": self.start, "goal": self.goal}

    def blank_board(self):
        """An empty board of your own, framed by a solid border so the search
        cannot walk round the outside of whatever gets drawn on it."""
        grid = [[0] * COLS for _ in range(ROWS)]
        self.close_border(grid)
        return {"grid": grid, "start": (1, 1), "goal": (ROWS - 2, COLS - 2)}

    def switch_mode(self, mode):
        """Move between the generated maze and the board you draw yourself."""
        if mode == self.mode:
            return
        self.store_board()
        self.mode = mode
        if mode == "generated" and self.boards.get("generated") is None:
            self.start_new_maze()
            return
        board = self.boards.get(mode)
        if board is None:
            board = self.blank_board()
        self.boards[mode] = board
        self.grid = board["grid"]
        self.start, self.goal = board["start"], board["goal"]
        self.clear_path()
        if mode == "draw":
            self.message = "Drawing mode \u00b7 pick a tool and click the board"
        else:
            self.message = "Generated maze \u00b7 press Solve"

    def clear_board(self):
        """Empty the board you draw on and put the markers back in the corners."""
        board = self.blank_board()
        self.grid = board["grid"]
        self.start, self.goal = board["start"], board["goal"]
        self.tool = "wall"
        self.clear_path()
        self.message = "Empty board \u00b7 draw walls, then press Solve"

    def set_accent(self, index):
        self.accent_index = index % len(ACCENTS)
        self.accent = ACCENTS[self.accent_index]

    def clear_path(self):
        self.visited, self.path = set(), []
        self.stats = {"steps": None, "visited": None, "time_ms": None}
        self.message = "Ready \u00b7 press Solve"

    def set_stats(self, result, elapsed=None):
        """Numbers for the strip under the board. Called by visualization.py."""
        if not result:
            self.stats = {"steps": None, "visited": None, "time_ms": None}
            return
        path = result.get("path") or []
        seconds = result.get("elapsed", elapsed) or 0.0
        self.stats = {
            "steps": max(0, len(path) - 1) if result.get("found") else None,
            # Count the cells the search visited, the same cells the board
            # paints, so the strip and the picture always agree. The goal is
            # never expanded, so nodes_expanded is one lower than this.
            "visited": len(result.get("visited_order") or []),
            "time_ms": seconds * 1000.0,
        }

    def start_new_maze(self, advance_accent=False):
        """Put a real generated maze on the board and switch to it."""
        if advance_accent:
            self.set_accent(self.accent_index + 1)
        if self.mode != "generated":
            self.store_board()
        self.mode = "generated"
        self.clear_path()
        if self.on_generate:
            self.grid = self.on_generate(ROWS, COLS)
        else:
            self.grid = [[int(random.random() < 0.25) for _ in range(COLS)]
                         for _ in range(ROWS)]
            self.close_border(self.grid)
        for r, c in (self.start, self.goal):
            self.grid[r][c] = 0
        self.boards["generated"] = {"grid": self.grid, "start": self.start,
                                    "goal": self.goal}
        self.message = "New maze \u00b7 press Solve"

    def close_border(self, grid):
        """Make the outer ring solid wall so a search cannot walk round the rim."""
        rows, cols = len(grid), len(grid[0])
        for r in range(rows):
            for c in range(cols):
                if r in (0, rows - 1) or c in (0, cols - 1):
                    grid[r][c] = 1
        return grid

    # ===== art =====
    def make_background(self):
        surface = pygame.Surface((WIDTH, HEIGHT)).convert()
        for y in range(HEIGHT):
            t = (y / max(1, HEIGHT - 1)) ** 0.9
            pygame.draw.line(surface, lerp(BG_TOP, BG_BOTTOM, t), (0, y), (WIDTH, y))
        for fx, fy, radius, colour, peak in BLOBS:
            blob = radial(48, colour, peak)
            blob = pygame.transform.smoothscale(blob, (radius * 2, radius * 2))
            surface.blit(blob, (int(fx * WIDTH) - radius, int(fy * HEIGHT) - radius))
        return surface

    def halo(self, size, colour, peak):
        key = (size, colour, peak)
        cached = self._glows.get(key)
        if cached is None:
            cached = radial(24, colour, peak)
            cached = pygame.transform.smoothscale(cached, (size, size))
            self._glows[key] = cached
        return cached

    def hexagon(self, centre, radius):
        points = []
        for i in range(6):
            angle = math.radians(60 * i - 90)
            points.append((centre[0] + radius * math.cos(angle),
                           centre[1] + radius * math.sin(angle)))
        return points

    # ===== header =====
    def draw_header(self):
        # The explorer is the mark: a small hexagon beside the name.
        mark = (MARGIN + 9, 25)
        pygame.draw.polygon(self.screen, WALL, self.hexagon(mark, 9))
        pygame.draw.polygon(self.screen, (108, 118, 168), self.hexagon(
            (mark[0] - 0.5, mark[1] - 0.6), 5))
        title = self.title_font.render("Maze Explorer", True, INK)
        self.screen.blit(title, (MARGIN + 26, 10))
        subtitle = self.subtitle_font.render("Breadth-first search", True, MUTED)
        self.screen.blit(subtitle, (MARGIN + 26, 36))
        self.draw_legend()

    def draw_legend(self):
        items = [("Wall", WALL), ("Visited", VISITED), ("Frontier", FRONTIER),
                 ("Route", self.accent["path"]), ("Start", START), ("Goal", GOAL)]
        dot = 7
        gap = 14
        labels = [self.label_font.render(text, True, INK_SOFT) for text, _ in items]
        width = sum(dot + 5 + label.get_width() for label in labels) + gap * (len(items) - 1)
        right = WIDTH - MARGIN
        x = right - width
        for (text, colour), label in zip(items, labels):
            centre = (x + dot // 2, 26)
            pygame.draw.circle(self.screen, colour, centre, dot // 2)
            self.screen.blit(label, (x + dot + 5, centre[1] - label.get_height() // 2))
            x += dot + 5 + label.get_width() + gap

    # ===== toolbar =====
    def make_buttons(self):
        """Two actions on the left, one quiet utility on the right."""
        y = HEADER_H + 7
        buttons = {}
        buttons["Solve"] = pygame.Rect(MARGIN, y, 104, BTN_H)
        buttons["Generate"] = pygame.Rect(MARGIN + 112, y, 116, BTN_H)
        reset = self.button_font.size("Reset")[0] + 24
        buttons["Reset"] = pygame.Rect(WIDTH - MARGIN - reset, y, reset, BTN_H)
        return buttons

    def board_bar(self):
        """Rects in the board bar: the mode switch, and the drawing tools that
        exist only while the board is yours to draw on."""
        y = HEADER_H + TOOLBAR_H + 5
        rects = {}
        x = MARGIN + 12 + self.label_font.size("Board")[0] + 10
        for name in ("Generated maze", "Draw your own"):
            width = self.button_font.size(name)[0] + 28
            rects[name] = pygame.Rect(x, y, width, BTN_H)
            x += width
        if self.mode == "draw":
            x += 18
            for name in ("Wall", "Start", "Goal"):
                rects[name] = pygame.Rect(x, y, SEG_W, BTN_H)
                x += SEG_W
            width = self.button_font.size("Clear board")[0] + 24
            rects["Clear board"] = pygame.Rect(
                WIDTH - MARGIN - 12 - width, y, width, BTN_H)
        return rects

    def button_at(self, pos):
        for rects in (self.buttons, self.board_bar()):
            for name, rect in rects.items():
                if rect.collidepoint(pos):
                    return name
        return None

    def draw_buttons(self):
        self.draw_primary("Solve", self.buttons["Solve"])
        self.draw_outline("Generate", self.buttons["Generate"])
        self.draw_text_button("Reset", self.buttons["Reset"])

    def draw_primary(self, name, rect):
        """The one filled button: the action the app exists for."""
        hovered = self.hover == name
        body = rect.move(0, 1 if self.pressed == name else 0)
        fill = lerp(WALL, (58, 66, 100), 1.0 if hovered else 0.0)
        pygame.draw.rect(self.screen, fill, body, border_radius=BTN_RADIUS)
        label = self.button_font.render(name, True, TEXT_LIGHT)
        self.screen.blit(label, label.get_rect(center=body.center))

    def draw_outline(self, name, rect):
        hovered = self.hover == name
        body = rect.move(0, 1 if self.pressed == name else 0)
        pygame.draw.rect(self.screen, BTN_HOVER if hovered else BTN_FILL, body,
                         border_radius=BTN_RADIUS)
        pygame.draw.rect(self.screen, BTN_BORDER, body, 1, border_radius=BTN_RADIUS)
        label = self.button_font.render(name, True, INK)
        self.screen.blit(label, label.get_rect(center=body.center))

    def draw_text_button(self, name, rect):
        if self.hover == name:
            pygame.draw.rect(self.screen, BTN_HOVER, rect, border_radius=BTN_RADIUS)
        label = self.button_font.render(name, True, INK_SOFT)
        self.screen.blit(label, label.get_rect(center=rect.center))

    # ===== board bar =====
    def draw_board_bar(self):
        """One bar that names the board on screen and, in drawing mode only,
        holds the tools that belong to it."""
        bar = pygame.Rect(MARGIN, HEADER_H + TOOLBAR_H, WIDTH - 2 * MARGIN, TOOLS_H)
        pygame.draw.rect(self.screen, PANEL, bar, border_radius=BTN_RADIUS)
        pygame.draw.rect(self.screen, BORDER, bar, 1, border_radius=BTN_RADIUS)
        label = self.label_font.render("Board", True, MUTED)
        self.screen.blit(label, label.get_rect(midleft=(MARGIN + 12, bar.centery)))

        rects = self.board_bar()
        active = "Draw your own" if self.mode == "draw" else "Generated maze"
        first, last = rects["Generated maze"], rects["Draw your own"]
        track = pygame.Rect(first.x, first.y, last.right - first.x, BTN_H)
        pygame.draw.rect(self.screen, TRACK, track, border_radius=BTN_RADIUS)
        for name in ("Generated maze", "Draw your own"):
            self.draw_segment(rects[name], name, name == active)

        if self.mode == "draw":
            first = rects["Wall"]
            track = pygame.Rect(first.x, first.y, SEG_W * 3, BTN_H)
            pygame.draw.rect(self.screen, TRACK, track, border_radius=BTN_RADIUS)
            for name in ("Wall", "Start", "Goal"):
                self.draw_segment(rects[name], name, self.tool == name.lower())
            self.draw_text_button("Clear board", rects["Clear board"])
        else:
            note = self.label_font.render(
                "View only \u00b7 clicks on this board change nothing", True, MUTED)
            self.screen.blit(note, note.get_rect(
                midright=(WIDTH - MARGIN - 12, bar.centery)))

    def draw_segment(self, rect, name, active):
        """One segment of a segmented control: white when it is the current one."""
        body = rect.inflate(-4, -4)
        if active:
            pygame.draw.rect(self.screen, BTN_FILL, body, border_radius=BTN_RADIUS - 3)
            pygame.draw.rect(self.screen, BTN_BORDER, body, 1,
                             border_radius=BTN_RADIUS - 3)
        elif self.hover == name:
            pygame.draw.rect(self.screen, (250, 251, 254), body,
                             border_radius=BTN_RADIUS - 3)
        label = self.button_font.render(name, True, INK if active else INK_SOFT)
        self.screen.blit(label, label.get_rect(center=body.center))

    # ===== status strip =====
    def draw_strip(self):
        top = BAR + BOARD_H + 8
        pygame.draw.line(self.screen, BORDER, (MARGIN, top - 2),
                         (WIDTH - MARGIN, top - 2))
        message = self.body_font.render(self.message, True, INK_SOFT)
        self.screen.blit(message, (MARGIN, top + 16))
        self.draw_stats(top)

    def _stat_text(self, key):
        value = self.stats.get(key)
        if value is None:
            return "\u2014"
        if key == "time_ms":
            if value < 1.0:
                return "under 1 ms"
            return "%.1f ms" % value
        return "%d" % value

    def draw_stats(self, top):
        groups = (("Steps", "steps"), ("Visited", "visited"), ("Time", "time_ms"))
        rendered = [(self.label_font.render(label, True, MUTED),
                     self.stat_font.render(self._stat_text(key), True,
                                           INK if self.stats.get(key) is not None else MUTED))
                    for label, key in groups]
        sep = 26
        total = sum(label.get_width() + 6 + value.get_width()
                    for label, value in rendered)
        total += sep * (len(rendered) - 1)
        x = WIDTH - MARGIN - total
        baseline = top + 14
        for index, (label, value) in enumerate(rendered):
            self.screen.blit(label, (x, baseline + 5))
            self.screen.blit(value, (x + label.get_width() + 6, baseline))
            x += label.get_width() + 6 + value.get_width()
            if index < len(rendered) - 1:
                pygame.draw.line(self.screen, BORDER, (x + sep // 2, baseline + 1),
                                 (x + sep // 2, baseline + 21))
                x += sep

    # ===== board =====
    def wall_layer(self):
        """The maze as one flat shape: square cells, no gaps, no shadow.

        Rounded cells and per-wall shadows turned the maze into a set of tubes
        with grey halos in the corridors. Flat rectangles read as walls.
        """
        key = tuple(tuple(row) for row in self.grid)
        if self._wall_key == key and self._walls is not None:
            return self._walls
        surface = pygame.Surface((BOARD_W, BOARD_H), pygame.SRCALPHA)
        for row in range(ROWS):
            for col in range(COLS):
                if self.grid[row][col] == 1:
                    pygame.draw.rect(surface, WALL, (col * CELL, row * CELL, CELL, CELL))
        self._walls, self._wall_key = surface, key
        return surface

    def draw_grid(self):
        board = pygame.Rect(MARGIN, BAR, BOARD_W, BOARD_H)
        pygame.draw.rect(self.screen, PANEL, board)

        # The cell grid: a hairline on every cell edge, under the walls.
        for col in range(1, COLS):
            x = MARGIN + col * CELL
            pygame.draw.line(self.screen, GRID_LINE, (x, BAR), (x, BAR + BOARD_H))
        for row in range(1, ROWS):
            y = BAR + row * CELL
            pygame.draw.line(self.screen, GRID_LINE, (MARGIN, y), (MARGIN + BOARD_W, y))

        # The cell under the mouse is marked only where a click does something.
        if self.mode == "draw" and self.hover_cell is not None:
            hover = cell_rect(*self.hover_cell)
            pygame.draw.rect(self.screen, HOVER_CELL, hover)
            pygame.draw.rect(self.screen, (168, 180, 204), hover, 1)

        # Visited cells: one crisp square per cell, so the search reads as cells.
        # Cells the route runs through are left plain, so the line stays clean.
        on_route = set(self.path)
        for row, col in self.visited:
            if (row, col) in (self.start, self.goal) or (row, col) in on_route:
                continue
            pygame.draw.rect(self.screen, VISITED,
                             cell_rect(row, col).inflate(-6, -6), border_radius=3)

        self.screen.blit(self.wall_layer(), board.topleft)
        self.draw_route()
        self.draw_markers()
        self.draw_head()
        pygame.draw.rect(self.screen, BORDER, board, 1)

    def draw_route(self):
        """The answer: one solid line through the cell centres."""
        if not self.path:
            return
        colour = self.accent["path"]
        points = [cell_rect(row, col).center for row, col in self.path]
        if len(points) > 1:
            pygame.draw.lines(self.screen, colour, False, points, 6)
        # Round only the two ends. Discs on the corners left a nub on the
        # inside edge; a plain polyline turns in exact right angles.
        for point in (points[0], points[-1]):
            pygame.draw.circle(self.screen, colour, point, 3)

    def draw_markers(self):
        """Start is a filled mint disc, goal a rose ring until the explorer lands."""
        arrived = bool(self.path) and self.path[-1] == self.goal
        if self.start is not None:
            centre = cell_rect(*self.start).center
            pygame.draw.circle(self.screen, START, centre, 9)
            label = self.marker_font.render("S", True, TEXT_LIGHT)
            self.screen.blit(label, label.get_rect(center=centre))
        if self.goal is not None:
            centre = cell_rect(*self.goal).center
            if arrived:
                pygame.draw.circle(self.screen, GOAL, centre, 10)
                self.draw_check(centre, TEXT_LIGHT)
            else:
                pygame.draw.circle(self.screen, PANEL, centre, 9)
                pygame.draw.circle(self.screen, GOAL, centre, 9, 3)
                label = self.marker_font.render("G", True, GOAL)
                self.screen.blit(label, label.get_rect(center=centre))

    def draw_check(self, centre, colour):
        x, y = centre
        pygame.draw.lines(self.screen, colour, False,
                          [(x - 4, y), (x - 1, y + 3), (x + 4, y - 4)], 2)

    def draw_head(self):
        """The explorer: a small solid token at the front of the route."""
        if not self.path or self.path[-1] == self.goal:
            return
        centre = cell_rect(*self.path[-1]).center
        pygame.draw.circle(self.screen, PANEL, centre, 8)
        pygame.draw.circle(self.screen, self.accent["path"], centre, 6)

    def draw_frontier(self, surface, cells):
        """The frontier: one solid amber dot per cell the search will expand."""
        target = surface if surface is not None else self.screen
        for row, col in cells:
            if (row, col) in (self.start, self.goal):
                continue
            pygame.draw.circle(target, FRONTIER, cell_rect(row, col).center,
                               int(STAT_RADIUS))

    def draw(self):
        self.draw_background()
        self.draw_header()
        self.draw_buttons()
        self.draw_board_bar()
        self.draw_grid()
        self.draw_strip()
        pygame.display.flip()

    def draw_background(self):
        self.screen.blit(self.background, (0, 0))

    def draw_chrome(self):
        """Everything around the board, for visualization.py's frames."""
        self.draw_header()
        self.draw_buttons()
        self.draw_board_bar()
        self.draw_strip()

    # ===== input =====
    def get_cell(self, pos):
        x, y = pos
        r, c = (y - BAR) // CELL, (x - MARGIN) // CELL
        if y >= BAR and 0 <= r < ROWS and 0 <= c < COLS:
            return (r, c)
        return None

    def click_button(self, name):
        if name == "Generate":
            self.start_new_maze(advance_accent=True)
        elif name == "Solve":
            self.clear_path()
            if not self.on_solve:
                self.message = "The search is not connected"
            else:
                self.on_solve(self)
        elif name == "Reset":
            self.reset()
        elif name == "Generated maze":
            self.switch_mode("generated")
        elif name == "Draw your own":
            self.switch_mode("draw")
        elif name in ("Wall", "Start", "Goal"):
            self.tool = name.lower()
        elif name == "Clear board":
            self.clear_board()

    def edit_cell(self, cell):
        """Change one cell of the board you own. Drawing mode only."""
        if cell is None:
            return
        r, c = cell
        # The outer ring is the frame of the board and the two markers are
        # fixed points: none of them can be painted over.
        if r in (0, ROWS - 1) or c in (0, COLS - 1) or cell in (self.start, self.goal):
            return
        if self.tool == "wall":
            self.clear_path()
            self.grid[r][c] = self.paint
        else:
            other = self.goal if self.tool == "start" else self.start
            if cell == other:
                return
            self.clear_path()
            setattr(self, self.tool, cell)
            self.grid[r][c] = 0
            self.tool = "wall"      # one click places the marker, then back to walls
        self.message = "Drawing mode \u00b7 pick a tool and click the board"

    def set_hand_cursor(self, on):
        if on == self.hand_cursor:
            return
        try:
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_HAND if on else pygame.SYSTEM_CURSOR_ARROW)
            self.hand_cursor = on
        except pygame.error:
            pass

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            name = self.button_at(event.pos)
            if name:
                self.pressed = name
                self.click_button(name)
                return
            # A press on the board only counts on the board you drew yourself;
            # the generated maze stays read-only.
            if self.mode == "draw":
                self.paint = 1 if event.button == 1 else 0
                self.edit_cell(self.get_cell(event.pos))
        elif event.type == pygame.MOUSEBUTTONUP:
            self.pressed = None
        elif event.type == pygame.MOUSEMOTION:
            self.hover = self.button_at(event.pos)
            self.set_hand_cursor(self.hover is not None)
            if self.mode == "draw":
                self.hover_cell = None if self.hover else self.get_cell(event.pos)
                if self.tool == "wall" and (event.buttons[0] or event.buttons[2]):
                    self.paint = 1 if event.buttons[0] else 0
                    self.edit_cell(self.get_cell(event.pos))
            else:
                self.hover_cell = None

    # ===== loop =====
    def run(self):
        while True:
            for event in pygame.event.get():
                self.handle_event(event)
            self.draw()
            self.clock.tick(60)


if __name__ == "__main__":
    Interface().run()
