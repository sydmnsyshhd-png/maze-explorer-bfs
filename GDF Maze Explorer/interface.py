import random
import sys
import pygame

# ===== الخطوة 1: الإعدادات =====
ROWS, COLS = 21, 31          # عدد الصفوف والأعمدة
CELL = 26                    # حجم الخلية بالبكسل

# The window is laid out in three bands above the grid: a title band, the
# button toolbar and the status line. BAR is where the grid starts, so the
# rest of the project (visualization.py) keeps working without knowing the
# new layout.
MARGIN = 26                  # space between the window edge and the content
HEADER_H = 50                # title band
TOOLBAR_H = 46               # button row
STATUS_H = 28                # status line under the buttons
BOTTOM_PAD = 18              # space under the grid
BAR = HEADER_H + TOOLBAR_H + STATUS_H   # أول صف في الـ grid

WIDTH = COLS * CELL + 2 * MARGIN
HEIGHT = BAR + ROWS * CELL + BOTTOM_PAD

# ===== Palette =====
# One deliberate set of colours, kept muted so the window reads as a piece of
# academic software rather than a game. Every colour keeps the meaning it had
# before: start is green, goal is red, walls are dark, visited is blue, the
# frontier is amber and the shortest path is yellow.
INK = (28, 42, 58)           # title band, wall mass, grid frame
INK_SOFT = (72, 88, 106)     # secondary text on light background
PAGE = (241, 238, 231)       # window background
PANEL = (255, 255, 255)      # open cell
GRID_LINE = (214, 209, 197)  # the thin line between cells
WALL = (35, 48, 63)
VISITED = (198, 214, 232)
FRONTIER = (224, 146, 60)
PATH = (247, 197, 63)
START = (46, 125, 90)
GOAL = (176, 58, 58)
TEXT_LIGHT = (247, 245, 240)
SUBTLE = (169, 183, 198)
MUTED = (138, 133, 120)
SHADOW = (224, 220, 210)

BTN = (44, 62, 84)
BTN_HOVER = (62, 86, 114)
BTN_DOWN = (30, 43, 59)
BTN_ACTIVE = (46, 125, 90)

# Names kept from the first version so nothing that imports them breaks.
WHITE = PANEL
BLACK = WALL
GRAY = GRID_LINE
GREEN, RED = START, GOAL
LIGHT_BLUE, YELLOW, BLUE = VISITED, PATH, BTN


def cell_rect(row, col):
    """The screen rectangle of one grid cell. Everything that draws a cell
    (this module and visualization.py) goes through here."""
    return pygame.Rect(MARGIN + col * CELL, BAR + row * CELL, CELL, CELL)


class Interface:
    def __init__(self, on_generate=None, on_solve=None):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Maze Explorer - BFS")
        self.font = pygame.font.SysFont("segoeui,arial,dejavusans", 18)
        self.title_font = pygame.font.SysFont("segoeui,arial,dejavusans", 20, bold=True)
        self.button_font = pygame.font.SysFont("segoeui,arial,dejavusans", 14, bold=True)
        self.status_font = pygame.font.SysFont("segoeui,arial,dejavusans", 14)
        self.small_font = pygame.font.SysFont("segoeui,arial,dejavusans", 11)
        self.marker_font = pygame.font.SysFont("segoeui,arial,dejavusans", 13, bold=True)
        self.clock = pygame.time.Clock()
        self.on_generate = on_generate   # دالة زميلك بتاع maze.py
        self.on_solve = on_solve         # دالة الـ BFS
        self.mode = "wall"               # wall أو start أو goal
        self.paint = 1                   # 1 ارسم حيطة، 0 امسح
        self.hover = None                # الزر اللي تحت الماوس
        self.pressed = None              # الزر اللي بيتضغط دلوقتي
        self.hand_cursor = False
        self.reset()
        self.buttons = self.make_buttons()

    # ===== الخطوة 2: الـ Grid (صفر = فاضي، واحد = حيطة) =====
    def reset(self):
        self.grid = [[0] * COLS for _ in range(ROWS)]
        self.start, self.goal = (1, 1), (ROWS - 2, COLS - 2)
        self.clear_path()

    def clear_path(self):
        self.visited, self.path = set(), []
        self.message = "Ready - draw walls, then press Solve"

    # ===== الخطوة 3: رسم الخلايا =====
    def cell_color(self, cell):
        r, c = cell
        if cell == self.start:
            return START
        if cell == self.goal:
            return GOAL
        if self.grid[r][c] == 1:
            return WALL
        if cell in self.path:
            return PATH
        if cell in self.visited:
            return VISITED
        return PANEL

    def draw_grid(self):
        grid_rect = pygame.Rect(MARGIN, BAR, COLS * CELL, ROWS * CELL)
        # A soft edge under the panel, then the line colour as the background:
        # the one-pixel gap left around every open cell is the grid line, so
        # the lines stay exactly one pixel wide at any cell size.
        pygame.draw.rect(self.screen, SHADOW, grid_rect.move(0, 2), border_radius=6)
        pygame.draw.rect(self.screen, GRID_LINE, grid_rect)
        for r in range(ROWS):
            for c in range(COLS):
                rect = cell_rect(r, c)
                if self.grid[r][c] == 1 and (r, c) not in (self.start, self.goal):
                    # Walls are drawn edge to edge so a run of them reads as
                    # one solid mass instead of a row of tiles.
                    pygame.draw.rect(self.screen, WALL, rect)
                else:
                    pygame.draw.rect(self.screen, self.cell_color((r, c)),
                                     rect.inflate(-2, -2))
        # Start and goal carry a letter so they stay readable on top of the
        # visited and path colours.
        for cell, letter in ((self.start, "S"), (self.goal, "G")):
            if cell is None:
                continue
            rect = cell_rect(*cell)
            label = self.marker_font.render(letter, True, TEXT_LIGHT)
            self.screen.blit(label, label.get_rect(center=rect.center))
        pygame.draw.rect(self.screen, INK, grid_rect, 2, border_radius=6)

    # ===== الخطوة 4: الشريط والأزرار =====
    def make_buttons(self):
        specs = [("Generate", 112), ("Solve", 96), ("Start", 88),
                 ("Goal", 84), ("Clear", 88), ("Reset", 88)]
        buttons = {}
        x = MARGIN
        for name, width in specs:
            buttons[name] = pygame.Rect(x, HEADER_H + 6, width, 34)
            x += width + 8
        return buttons

    def button_at(self, pos):
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return name
        return None

    def draw_header(self):
        pygame.draw.rect(self.screen, INK, (0, 0, WIDTH, HEADER_H))
        pygame.draw.rect(self.screen, PATH, (0, HEADER_H - 3, WIDTH, 3))
        title = self.title_font.render("Maze Explorer", True, TEXT_LIGHT)
        self.screen.blit(title, (MARGIN, 8))
        subtitle = self.small_font.render(
            "Breadth-First Search  |  shortest path on a 2-D grid", True, SUBTLE)
        self.screen.blit(subtitle, (MARGIN + 1, 31))
        self.draw_legend()

    def draw_legend(self):
        items = [("Wall", WALL), ("Visited", VISITED), ("Frontier", FRONTIER),
                 ("Path", PATH), ("Start", START), ("Goal", GOAL)]
        gap, swatch = 12, 10
        width = 0
        for label, _ in items:
            width += swatch + 5 + self.small_font.size(label)[0] + gap
        width -= gap
        # The swatches sit on a light pill so the dark wall colour reads the
        # same way here as it does on the grid.
        pill = pygame.Rect(WIDTH - MARGIN - width - 20, 12, width + 20, 26)
        pygame.draw.rect(self.screen, PAGE, pill, border_radius=13)
        x = pill.x + 10
        for label, colour in items:
            pygame.draw.rect(self.screen, colour, (x, 20, swatch, swatch), border_radius=2)
            pygame.draw.rect(self.screen, MUTED, (x, 20, swatch, swatch), 1, border_radius=2)
            text = self.small_font.render(label, True, INK_SOFT)
            self.screen.blit(text, (x + swatch + 5, 18))
            x += swatch + 5 + text.get_width() + gap

    def draw_buttons(self):
        for name, rect in self.buttons.items():
            active = name.lower() == self.mode
            if active:
                colour = BTN_ACTIVE
            elif self.pressed == name:
                colour = BTN_DOWN
            elif self.hover == name:
                colour = BTN_HOVER
            else:
                colour = BTN
            pygame.draw.rect(self.screen, colour, rect, border_radius=7)
            text = self.button_font.render(name, True, TEXT_LIGHT)
            self.screen.blit(text, text.get_rect(center=rect.center))
        hint = self.small_font.render(
            "Left drag: draw wall     Right drag: erase", True, MUTED)
        self.screen.blit(hint, hint.get_rect(
            midright=(WIDTH - MARGIN, HEADER_H + 6 + 17)))

    def draw_status(self):
        top = HEADER_H + TOOLBAR_H
        pygame.draw.line(self.screen, GRID_LINE,
                         (MARGIN, top + STATUS_H - 1),
                         (WIDTH - MARGIN, top + STATUS_H - 1), 1)
        message = self.status_font.render(self.message, True, INK)
        self.screen.blit(message, (MARGIN, top + 5))
        size = self.small_font.render(
            "%d x %d cells" % (ROWS, COLS), True, MUTED)
        self.screen.blit(size, size.get_rect(
            midright=(WIDTH - MARGIN, top + 12)))

    def draw_chrome(self):
        """Everything around the grid: title band, buttons and status line."""
        self.draw_header()
        self.draw_buttons()
        self.draw_status()

    def draw(self):
        self.screen.fill(PAGE)
        self.draw_chrome()
        self.draw_grid()
        pygame.display.flip()

    # ===== الخطوة 5: ضغطات المستخدم =====
    def get_cell(self, pos):
        x, y = pos
        r, c = (y - BAR) // CELL, (x - MARGIN) // CELL
        if y >= BAR and 0 <= r < ROWS and 0 <= c < COLS:
            return (r, c)
        return None

    def click_button(self, name):
        if name == "Generate":
            self.clear_path()
            if self.on_generate:
                self.grid = self.on_generate(ROWS, COLS)
            else:   # مؤقتًا لحد ما maze.py يخلص
                self.grid = [[int(random.random() < 0.25) for _ in range(COLS)]
                             for _ in range(ROWS)]
                self.close_border(self.grid)
            for r, c in (self.start, self.goal):
                self.grid[r][c] = 0
            self.message = "New maze - press Solve to search it"
        elif name == "Solve":
            self.clear_path()
            if not self.on_solve:
                self.message = "BFS is not connected yet"
            elif not any(1 in row for row in self.grid):
                # An empty grid has no maze in it: BFS would answer with a path
                # down the first column and along the last row, which looks like
                # an open border. Ask for a maze instead of drawing that.
                self.message = "Generate a maze first"
            else:
                self.on_solve(self)
        elif name in ("Start", "Goal"):
            self.mode = name.lower()
        elif name == "Clear":
            self.clear_path()
        elif name == "Reset":
            self.reset()
            self.mode = "wall"

    def close_border(self, grid):
        """Make the outer ring solid wall so a search cannot walk round the rim."""
        rows, cols = len(grid), len(grid[0])
        for r in range(rows):
            for c in range(cols):
                if r in (0, rows - 1) or c in (0, cols - 1):
                    grid[r][c] = 1
        return grid

    def edit_cell(self, cell):
        if cell is None or cell in (self.start, self.goal):
            return
        r, c = cell
        self.clear_path()
        if self.mode == "wall":
            self.grid[r][c] = self.paint
        else:
            setattr(self, self.mode, cell)   # self.start أو self.goal
            self.grid[r][c] = 0
            self.mode = "wall"

    def set_hand_cursor(self, on):
        """A hand over the buttons, the normal arrow everywhere else."""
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
            if self.mode == "wall":
                if event.buttons[0] or event.buttons[2]:   # سحب الماوس
                    self.paint = 1 if event.buttons[0] else 0
                    self.edit_cell(self.get_cell(event.pos))

    # ===== الخطوة 6: الحلقة الرئيسية =====
    def run(self):
        while True:
            for event in pygame.event.get():
                self.handle_event(event)
            self.draw()
            self.clock.tick(60)


if __name__ == "__main__":
    Interface().run()
