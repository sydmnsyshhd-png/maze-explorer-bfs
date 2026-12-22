import random
import sys
import pygame

# ===== الخطوة 1: الإعدادات =====
ROWS, COLS = 21, 31          # عدد الصفوف والأعمدة
CELL = 26                    # حجم الخلية بالبكسل
BAR = 70                     # ارتفاع شريط الأزرار
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + BAR

WHITE, BLACK = (255, 255, 255), (30, 30, 30)
GRAY, GREEN, RED = (190, 190, 190), (40, 170, 90), (220, 60, 60)
LIGHT_BLUE, YELLOW, BLUE = (150, 200, 255), (255, 210, 60), (50, 90, 160)


class Interface:
    def __init__(self, on_generate=None, on_solve=None):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Maze Explorer - BFS")
        self.font = pygame.font.SysFont("arial", 18)
        self.clock = pygame.time.Clock()
        self.on_generate = on_generate   # دالة زميلك بتاع maze.py
        self.on_solve = on_solve         # دالة الـ BFS
        self.mode = "wall"               # wall أو start أو goal
        self.paint = 1                   # 1 ارسم حيطة، 0 امسح
        self.reset()
        self.buttons = self.make_buttons()

    # ===== الخطوة 2: الـ Grid (صفر = فاضي، واحد = حيطة) =====
    def reset(self):
        self.grid = [[0] * COLS for _ in range(ROWS)]
        self.start, self.goal = (1, 1), (ROWS - 2, COLS - 2)
        self.clear_path()

    def clear_path(self):
        self.visited, self.path = set(), []
        self.message = "Left: draw | Right: erase"

    # ===== الخطوة 3: رسم الخلايا =====
    def cell_color(self, cell):
        r, c = cell
        if cell == self.start:
            return GREEN
        if cell == self.goal:
            return RED
        if self.grid[r][c] == 1:
            return BLACK
        if cell in self.path:
            return YELLOW
        if cell in self.visited:
            return LIGHT_BLUE
        return WHITE

    def draw_grid(self):
        for r in range(ROWS):
            for c in range(COLS):
                rect = (c * CELL, r * CELL + BAR, CELL, CELL)
                pygame.draw.rect(self.screen, self.cell_color((r, c)), rect)
                pygame.draw.rect(self.screen, GRAY, rect, 1)

    # ===== الخطوة 4: الأزرار =====
    def make_buttons(self):
        names = ["Generate", "Solve", "Start", "Goal", "Clear", "Reset"]
        return {n: pygame.Rect(10 + i * 100, 8, 90, 32) for i, n in enumerate(names)}

    def draw_buttons(self):
        for name, rect in self.buttons.items():
            active = name.lower() == self.mode
            pygame.draw.rect(self.screen, GREEN if active else BLUE, rect, border_radius=8)
            text = self.font.render(name, True, WHITE)
            self.screen.blit(text, text.get_rect(center=rect.center))
        self.screen.blit(self.font.render(self.message, True, BLACK), (10, 46))

    def draw(self):
        self.screen.fill(WHITE)
        self.draw_buttons()
        self.draw_grid()
        pygame.display.flip()

    # ===== الخطوة 5: ضغطات المستخدم =====
    def get_cell(self, pos):
        x, y = pos
        r, c = (y - BAR) // CELL, x // CELL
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

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            for name, rect in self.buttons.items():
                if rect.collidepoint(event.pos):
                    self.click_button(name)
                    return
            self.paint = 1 if event.button == 1 else 0
            self.edit_cell(self.get_cell(event.pos))
        elif event.type == pygame.MOUSEMOTION and self.mode == "wall":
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

