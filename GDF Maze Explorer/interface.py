
"""Maze Explorer - the pygame window.

The window is a small tool, not a poster: one flat page, one framed board, a
toolbar that says which action is primary, and a status strip under the board
that reports the search in plain numbers.

Nothing here decides anything about the maze or the search. The generator is
called through ``on_generate`` and the search through ``on_solve``, exactly as
before; this module only paints and handles input.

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
TOOLBAR_H = 48               # button row
GAP = 16                     # air between the toolbar and the board
BAR = HEADER_H + TOOLBAR_H + GAP        # first grid row on screen

BOARD_W, BOARD_H = COLS * CELL, ROWS * CELL
STRIP_H = 50                 # status strip under the board
BOTTOM_PAD = 16

WIDTH = BOARD_W + 2 * MARGIN
HEIGHT = BAR + BOARD_H + STRIP_H + BOTTOM_PAD

BTN_H = 34
BTN_RADIUS = 8
SEG_W = 68                   # one segment of the Wall / Start / Goal control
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
GRID_LINE = (238, 241, 247)  # the editor grid inside the board

WALL = (38, 44, 70)          # the maze
VISITED = (191, 204, 232)    # cells the search expanded
FRONTIER = (226, 132, 52)    # cells the search will expand next
START = (30, 148, 114)
GOAL = (196, 66, 92)

BTN_FILL = (255, 255, 255)
BTN_BORDER = (205, 212, 226)
BTN_HOVER = (246, 248, 253)
TRACK = (238, 241, 247)      # segmented control track
HOVER_CELL = (240, 244, 252)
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
        self.mode = "wall"               # wall / start / goal
        self.paint = 1                   # 1 draws a wall, 0 erases
        self.hover = None                # button under the mouse
        self.hover_cell = None           # grid cell under the mouse
        self.pressed = None
        self.hand_cursor = False
        self.reset()
        self.accent_index = ACCENT_START
        self.accent = ACCENTS[self.accent_index]
        self.buttons = self.make_buttons()
        self.background = self.make_background()
        self._glows = {}
        self._walls = None
        self._wall_key = None

    # ===== state =====
    def reset(self):
        """An empty board: every cell open, the markers in the corners."""
        self.grid = [[0] * COLS for _ in range(ROWS)]
        self.start, self.goal = (1, 1), (ROWS - 2, COLS - 2)
        self.clear_path()
        self.message = "Blank board \u00b7 draw walls, then press Solve"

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
        """Put a real maze on the board. The app opens on one of these."""
        if advance_accent:
            self.set_accent(self.accent_index + 1)
        self.clear_path()
        if self.on_generate:
            self.grid = self.on_generate(ROWS, COLS)
        else:
            self.grid = [[int(random.random() < 0.25) for _ in range(COLS)]
                         for _ in range(ROWS)]
            self.close_border(self.grid)
        for r, c in (self.start, self.goal):
            self.grid[r][c] = 0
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
        """Two actions, one tool control, two quiet utilities, one row."""
        y = HEADER_H + 7
        buttons = {}
        buttons["Solve"] = pygame.Rect(MARGIN, y, 104, BTN_H)
        buttons["Generate"] = pygame.Rect(MARGIN + 112, y, 116, BTN_H)
        seg_x = MARGIN + 112 + 116 + 16
        for i, name in enumerate(("Wall", "Start", "Goal")):
            buttons[name] = pygame.Rect(seg_x + i * SEG_W, y, SEG_W, BTN_H)
        reset = self.button_font.size("Reset")[0] + 24
        clear = self.button_font.size("Clear")[0] + 24
        buttons["Reset"] = pygame.Rect(WIDTH - MARGIN - reset, y, reset, BTN_H)
        buttons["Clear"] = pygame.Rect(WIDTH - MARGIN - reset - 8 - clear, y, clear, BTN_H)
        return buttons

    def button_at(self, pos):
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return name
        return None

    def draw_buttons(self):
        self.draw_primary("Solve", self.buttons["Solve"])
        self.draw_outline("Generate", self.buttons["Generate"])
        self.draw_segment()
        self.draw_text_button("Clear", self.buttons["Clear"])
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

    def draw_segment(self):
        """Wall / Start / Goal as one control, so the current tool is visible."""
        first = self.buttons["Wall"]
        track = pygame.Rect(first.x, first.y, SEG_W * 3, BTN_H)
        pygame.draw.rect(self.screen, TRACK, track, border_radius=BTN_RADIUS)
        for name in ("Wall", "Start", "Goal"):
            rect = self.buttons[name].inflate(-4, -4)
            active = self.mode == name.lower()
            if active:
                pygame.draw.rect(self.screen, BTN_FILL, rect, border_radius=BTN_RADIUS - 3)
                pygame.draw.rect(self.screen, BTN_BORDER, rect, 1,
                                 border_radius=BTN_RADIUS - 3)
            elif self.hover == name:
                pygame.draw.rect(self.screen, (250, 251, 254), rect,
                                 border_radius=BTN_RADIUS - 3)
            label = self.button_font.render(name, True, INK if active else INK_SOFT)
            self.screen.blit(label, label.get_rect(center=rect.center))

    def draw_text_button(self, name, rect):
        if self.hover == name:
            pygame.draw.rect(self.screen, BTN_HOVER, rect, border_radius=BTN_RADIUS)
        label = self.button_font.render(name, True, INK_SOFT)
        self.screen.blit(label, label.get_rect(center=rect.center))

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

        # The editor grid: a hairline on every cell edge, under the walls.
        for col in range(1, COLS):
            x = MARGIN + col * CELL
            pygame.draw.line(self.screen, GRID_LINE, (x, BAR), (x, BAR + BOARD_H))
        for row in range(1, ROWS):
            y = BAR + row * CELL
            pygame.draw.line(self.screen, GRID_LINE, (MARGIN, y), (MARGIN + BOARD_W, y))

        if self.hover_cell is not None:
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
        self.draw_grid()
        self.draw_strip()
        pygame.display.flip()

    def draw_background(self):
        self.screen.blit(self.background, (0, 0))

    def draw_chrome(self):
        """Everything around the board, for visualization.py's frames."""
        self.draw_header()
        self.draw_buttons()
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
        elif name in ("Wall", "Start", "Goal"):
            self.mode = name.lower()
        elif name == "Clear":
            self.clear_path()
            self.message = "Cleared \u00b7 press Solve to search again"
        elif name == "Reset":
            self.reset()

    def edit_cell(self, cell):
        if cell is None or cell in (self.start, self.goal):
            return
        r, c = cell
        self.clear_path()
        if self.mode == "wall":
            self.grid[r][c] = self.paint
        else:
            setattr(self, self.mode, cell)
            self.grid[r][c] = 0
            self.mode = "wall"          # one click places the marker, then back to walls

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
            self.paint = 1 if event.button == 1 else 0
            self.edit_cell(self.get_cell(event.pos))
        elif event.type == pygame.MOUSEBUTTONUP:
            self.pressed = None
        elif event.type == pygame.MOUSEMOTION:
            self.hover = self.button_at(event.pos)
            self.set_hand_cursor(self.hover is not None)
            self.hover_cell = self.get_cell(event.pos) if not self.hover else None
            if self.mode == "wall" and (event.buttons[0] or event.buttons[2]):
                self.paint = 1 if event.buttons[0] else 0
                self.edit_cell(self.get_cell(event.pos))

    # ===== loop =====
    def run(self):
        while True:
            for event in pygame.event.get():
                self.handle_event(event)
            self.draw()
            self.clock.tick(60)


if __name__ == "__main__":
    Interface().run()
