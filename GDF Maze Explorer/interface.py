"""Maze Explorer - the pygame window.

The window is drawn like a calm little puzzle app rather than a spreadsheet of
cells: a soft gradient page, one deep board card, and the maze itself painted
as one continuous dark mass instead of a field of separate blocks. The search
spreads as a pale fog, the frontier shows up as small warm sparks, and the
answer is a single glowing ribbon with the explorer hexagon gliding at its
head.

Nothing here decides anything about the maze or the search. The generator is
called through ``on_generate`` and the search through ``on_solve``, exactly as
before; this module only paints.
"""

import math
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
HEADER_H = 58                # title band
TOOLBAR_H = 50               # button row
STATUS_H = 46                # status line: its own band, with air below it
                             # before the board card starts
BOTTOM_PAD = 22              # space under the board
BAR = HEADER_H + TOOLBAR_H + STATUS_H   # أول صف في الـ grid

WIDTH = COLS * CELL + 2 * MARGIN
HEIGHT = BAR + ROWS * CELL + BOTTOM_PAD

CARD_PAD = 12                # the board card around the grid
CARD_RADIUS = 22
BTN_RADIUS = 19
BTN_H = 38

WALL_R = 7                   # how round the maze walls are
RIBBON_W = 9                 # the width of the route line

# ===== Palette =====
# Quiet and slightly cool: a lavender page that settles into a soft blue, one
# white card holding a deep indigo board. Every colour keeps the meaning it
# had before: walls are dark, visited is blue, the frontier is warm, the route
# is violet, start is green and goal is red.
BG_TOP = (245, 241, 251)     # page, top
BG_BOTTOM = (215, 227, 246)  # page, bottom
PAGE = (240, 242, 248)       # flat fallback for the page
CARD = (255, 255, 255)       # the card the board sits on
CARD_TOP = (255, 255, 255)   # card gradient, top
CARD_BOTTOM = (248, 248, 255)  # card gradient, bottom
PANEL = (255, 255, 255)      # open cell
DOT = (223, 229, 240)        # faint dot in an open cell
INK = (38, 50, 65)           # headings
INK_SOFT = (88, 102, 118)    # button labels
MUTED = (151, 160, 172)      # secondary text
GRID_LINE = (237, 241, 246)  # unused hairline colour, kept for compatibility
WALL = (46, 52, 82)          # the maze itself
WALL_EDGE = (66, 74, 112)    # kept from the first version
VISITED = (206, 214, 240)    # the fog the search leaves behind
FRONTIER = (242, 154, 116)   # the sparks at the edge of the fog
PATH = (139, 88, 214)        # the route
PATH_EDGE = (190, 152, 248)  # the light running along the route
HEAD = (138, 76, 206)        # the explorer hexagon
HEAD_LIGHT = (176, 122, 240)  # its glossy face
HEAD_EDGE = (214, 182, 252)  # its outline
HEAD_GLOW = (166, 112, 240)  # the halo around it
HEAD_FACE_TOP = (202, 160, 252)   # the top of the gloss gradient
HEAD_FACE_BOTTOM = (110, 60, 178)  # the bottom of it
HEAD_RIM = (126, 80, 196)         # the token's edge
START = (84, 174, 146)
GOAL = (223, 122, 138)
TEXT_LIGHT = (255, 255, 255)
SUBTLE = (196, 206, 218)
SHADOW = (206, 212, 222)

BORDER = (226, 231, 238)
BORDER_HOVER = (184, 176, 232)
BTN = (255, 255, 255)
BTN_HOVER = (249, 247, 255)
BTN_DOWN = (238, 243, 249)
BTN_ACTIVE = (223, 242, 236)
START_TINT = (223, 242, 236)
START_DEEP = (32, 118, 94)
GOAL_TINT = (250, 229, 233)
GOAL_DEEP = (176, 74, 92)

# Names kept from the first version so nothing that imports them breaks.
# ===== Accents =====
# The route and the explorer share one accent colour. Every press of Generate
# moves to the next accent, in this order, and the legend follows it.
# Each accent carries the route, the light core inside it, the glow, the two
# ends of the explorer's gloss gradient, its rim, and the mark beside the title.
ACCENTS = (
    {   # blue
        "name": "Blue",
        "path": (74, 118, 214),
        "edge": (176, 206, 250),
        "glow": (118, 166, 244),
        "face_top": (178, 212, 252),
        "face_bottom": (36, 82, 172),
        "rim": (70, 114, 198),
        "mark": (96, 146, 232),
        "mark_light": (168, 204, 250),
        "mark_edge": (208, 228, 255),
    },
    {   # red
        "name": "Red",
        "path": (206, 74, 84),
        "edge": (252, 182, 172),
        "glow": (244, 126, 118),
        "face_top": (250, 182, 172),
        "face_bottom": (142, 32, 44),
        "rim": (168, 54, 60),
        "mark": (216, 92, 100),
        "mark_light": (250, 176, 168),
        "mark_edge": (255, 216, 208),
    },
    {   # purple - the one she approved, so the window opens on it
        "name": "Purple",
        "path": (139, 88, 214),
        "edge": (190, 152, 248),
        "glow": (166, 112, 240),
        "face_top": (202, 160, 252),
        "face_bottom": (110, 60, 178),
        "rim": (126, 80, 196),
        "mark": HEAD,
        "mark_light": HEAD_LIGHT,
        "mark_edge": HEAD_EDGE,
    },
)
ACCENT_START = 2             # open on the approved purple

WHITE = PANEL
BLACK = WALL
GRAY = GRID_LINE
GREEN, RED = START, GOAL
LIGHT_BLUE, YELLOW, BLUE = VISITED, PATH, BTN

FONT_STACK = "segoeui,calibri,quicksand,ubuntu,dejavusans,arial"

# Soft colour clouds behind the card, as (x, y, radius, colour, peak alpha).
BLOBS = (
    (0.04, -0.04, 380, (255, 226, 212), 150),
    (1.00, 0.02, 330, (198, 198, 250), 140),
    (0.46, 1.06, 420, (206, 240, 232), 110),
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


def tracked(font, text, colour, spacing=0.0):
    """Render text with a little space between the letters."""
    if spacing <= 0:
        return font.render(text, True, colour)
    widths = [font.size(ch)[0] for ch in text]
    total = sum(widths) + spacing * max(0, len(text) - 1)
    surface = pygame.Surface((int(math.ceil(total)) + 2, font.get_height() + 2),
                             pygame.SRCALPHA)
    x = 0.0
    for ch, width in zip(text, widths):
        if ch != " ":
            surface.blit(font.render(ch, True, colour), (int(x), 1))
        x += width + spacing
    return surface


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
        self.font = pygame.font.SysFont(FONT_STACK, 15)
        self.title_font = pygame.font.SysFont(FONT_STACK, 25)
        self.subtitle_font = pygame.font.SysFont(FONT_STACK, 11)
        self.button_font = pygame.font.SysFont(FONT_STACK, 12)
        self.status_font = pygame.font.SysFont(FONT_STACK, 12)
        self.small_font = pygame.font.SysFont(FONT_STACK, 10)
        self.marker_font = pygame.font.SysFont(FONT_STACK, 11, bold=True)
        self.clock = pygame.time.Clock()
        self.on_generate = on_generate   # دالة زميلك بتاع maze.py
        self.on_solve = on_solve         # دالة الـ BFS
        self.mode = "wall"               # wall أو start أو goal
        self.paint = 1                   # 1 ارسم حيطة، 0 امسح
        self.hover = None                # الزر اللي تحت الماوس
        self.pressed = None              # الزر اللي بيتضغط دلوقتي
        self.hand_cursor = False
        self.reset()
        # The accent the route and the explorer wear; Generate advances it.
        self.accent_index = ACCENT_START
        self.accent = ACCENTS[self.accent_index]
        self.buttons = self.make_buttons()
        self.hover_t = {name: 0.0 for name in self.buttons}   # smooth hover blend

        # Everything that never changes is built once and reused: the page
        # gradient, the board card, the soft shadows and the glows.
        self.fx = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._shadows = {}
        self._glows = {}
        self.background = self.make_background()
        self.card = self.make_card()
        self._wall_key = None
        self._walls = None
        self._wall_shadow = None
        self.tile_dot = self.make_dot()

    # ===== الخطوة 2: الـ Grid (صفر = فاضي، واحد = حيطة) =====
    def reset(self):
        self.grid = [[0] * COLS for _ in range(ROWS)]
        self.start, self.goal = (1, 1), (ROWS - 2, COLS - 2)
        self.clear_path()

    def set_accent(self, index):
        """Wear one accent. The sprites are painted per accent, so the cached
        ones are dropped and rebuilt in the new colour."""
        self.accent_index = index % len(ACCENTS)
        self.accent = ACCENTS[self.accent_index]
        glows = getattr(self, "_glows", None)
        if glows is not None:
            glows.clear()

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

    # ---------------------------------------------------------- cached art
    def make_background(self):
        """The page: a soft vertical gradient with a few colour clouds."""
        surface = pygame.Surface((WIDTH, HEIGHT)).convert()
        for y in range(HEIGHT):
            t = (y / max(1, HEIGHT - 1)) ** 0.9
            pygame.draw.line(surface, lerp(BG_TOP, BG_BOTTOM, t), (0, y), (WIDTH, y))
        for fx, fy, radius, colour, peak in BLOBS:
            blob = radial(56, colour, peak)
            blob = pygame.transform.smoothscale(blob, (radius * 2, radius * 2))
            surface.blit(blob, (int(fx * WIDTH) - radius, int(fy * HEIGHT) - radius))
        return surface

    def make_card(self):
        """The board card: a soft white gradient, rounded, with a hairline rim."""
        size = (COLS * CELL + 2 * CARD_PAD, ROWS * CELL + 2 * CARD_PAD)
        surface = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(size[1]):
            t = y / max(1, size[1] - 1)
            pygame.draw.line(surface, lerp(CARD_TOP, CARD_BOTTOM, t), (0, y), (size[0], y))
        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, size[0], size[1]),
                         border_radius=CARD_RADIUS)
        surface.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        pygame.draw.rect(surface, (255, 255, 255, 255), (0, 0, size[0], size[1]), 1,
                         border_radius=CARD_RADIUS)
        return surface

    def make_dot(self):
        surface = pygame.Surface((4, 4), pygame.SRCALPHA)
        pygame.draw.circle(surface, DOT, (2, 2), 1)
        return surface

    def halo(self, size, colour, peak):
        """A cached soft round glow, used behind the explorer and the sparks."""
        key = (size, colour, peak)
        cached = self._glows.get(key)
        if cached is None:
            cached = radial(28, colour, peak)
            cached = pygame.transform.smoothscale(cached, (size, size))
            self._glows[key] = cached
        return cached

    def sprite(self, key, size, paint):
        """Draw a small piece of art four times too big, then scale it down.

        pygame draws hard edges, so a hexagon or a disc drawn at its real size
        looks jagged. Drawing it big and shrinking it is what gives the head
        and the markers their smooth, glossy outline.
        """
        cached = self._glows.get(key)
        if cached is not None:
            return cached
        scale = 4
        big = pygame.Surface((size * scale, size * scale), pygame.SRCALPHA)
        paint(big, size * scale, scale)
        cached = pygame.transform.smoothscale(big, (size, size))
        self._glows[key] = cached
        return cached

    def head_sprite(self, radius, on_goal=False):
        """The explorer: a glossy violet hexagon.

        The gloss is a vertical gradient masked into the hexagon, plus one
        small highlight, so the token looks polished instead of flat.
        """
        size = int(radius * 2 + 4)
        accent = self.accent

        def paint(surface, full, scale):
            c = full / 2.0
            body = self.hexagon((c, c), radius * scale)
            grad = pygame.Surface((full, full), pygame.SRCALPHA)
            for y in range(full):
                t = min(1.0, (y / max(1.0, full - 1.0)) * 1.25)
                pygame.draw.line(grad, lerp(accent["face_top"],
                                            accent["face_bottom"], t),
                                 (0, y), (full, y))
            mask = pygame.Surface((full, full), pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), body)
            grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(grad, (0, 0))
            # A soft highlight near the top left. It is blitted, not drawn:
            # pygame.draw would replace the pixels' alpha instead of blending.
            size = int(radius * 0.95 * scale)
            shine = pygame.transform.smoothscale(radial(24, (255, 255, 255), 150),
                                                 (size, size))
            surface.blit(shine, shine.get_rect(
                center=(int(c - radius * 0.22 * scale),
                        int(c - radius * 0.36 * scale))))
            pygame.draw.polygon(surface, accent["rim"], body,
                                max(1, int(1.0 * scale)))

        return self.sprite(("head", self.accent_index, radius, on_goal),
                           size, paint)

    def disc_sprite(self, radius, colour, rim=None, rim_width=2):
        """A filled circle with an optional white rim, drawn smooth."""
        size = int(radius * 2 + 4)

        def paint(surface, full, scale):
            c = int(full / 2.0)
            pygame.draw.circle(surface, colour, (c, c), int(radius * scale))
            if rim is not None:
                pygame.draw.circle(surface, rim, (c, c), int(radius * scale),
                                   int(rim_width * scale))

        return self.sprite(("disc", radius, colour, rim, rim_width), size, paint)

    def ring_sprite(self, radius, colour, width):
        """A hollow ring, drawn smooth."""
        size = int(radius * 2 + 6)

        def paint(surface, full, scale):
            c = int(full / 2.0)
            pygame.draw.circle(surface, colour, (c, c), int(radius * scale),
                               int(width * scale))

        return self.sprite(("ring", radius, colour, width), size, paint)

    def shadow(self, size, radius, spread, alpha):
        """A soft drop shadow: a stack of rounded layers, cached per size."""
        key = (size, radius, spread, alpha)
        cached = self._shadows.get(key)
        if cached is not None:
            return cached
        w, h = size
        surface = pygame.Surface((w + 2 * spread, h + 2 * spread), pygame.SRCALPHA)
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for i in range(spread, 0, -1):
            layer.fill((0, 0, 0, 0))
            pygame.draw.rect(layer, (96, 88, 142, alpha),
                             (spread - i, spread - i + 3, w + 2 * i, h + 2 * i),
                             border_radius=radius + i)
            surface.blit(layer, (0, 0))
        self._shadows[key] = surface
        return surface

    def draw_shadow(self, rect, radius=14, spread=12, alpha=6, dy=0):
        shadow = self.shadow((rect.width, rect.height), radius, spread, alpha)
        self.screen.blit(shadow, (rect.x - spread, rect.y - spread + dy))

    # ------------------------------------------------------------ the walls
    def wall_layer(self):
        """The maze as one shape: every wall cell rounded, then the seams
        between neighbouring walls filled in, so the board reads as a single
        carved mass instead of a field of separate blocks."""
        key = tuple(tuple(row) for row in self.grid)
        if self._wall_key == key and self._walls is not None:
            return self._walls
        w, h = COLS * CELL, ROWS * CELL
        surface = pygame.Surface((w, h), pygame.SRCALPHA)
        grid = self.grid
        r = WALL_R
        for row in range(ROWS):
            for col in range(COLS):
                if grid[row][col] == 1:
                    pygame.draw.rect(surface, WALL,
                                     (col * CELL, row * CELL, CELL, CELL),
                                     border_radius=r)
        for row in range(ROWS):
            for col in range(COLS - 1):
                if grid[row][col] == 1 and grid[row][col + 1] == 1:
                    pygame.draw.rect(surface, WALL,
                                     ((col + 1) * CELL - r, row * CELL, 2 * r, CELL))
        for row in range(ROWS - 1):
            for col in range(COLS):
                if grid[row][col] == 1 and grid[row + 1][col] == 1:
                    pygame.draw.rect(surface, WALL,
                                     (col * CELL, (row + 1) * CELL - r, CELL, 2 * r))

        # A soft shadow under the mass gives the board its depth. The blur is
        # a downscale / upscale, which is cheap and reads as a real shadow.
        small = pygame.transform.smoothscale(
            surface, (max(1, w // 4), max(1, h // 4)))
        blurred = pygame.transform.smoothscale(small, (w, h))
        blurred.fill((70, 70, 104, 130), special_flags=pygame.BLEND_RGBA_MULT)

        self._walls, self._wall_shadow, self._wall_key = surface, blurred, key
        return surface

    def fog_layer(self):
        """The cells the search has expanded, as a pale fog rather than tiles.

        It is drawn at a quarter of the size and scaled back up, which both
        softens the edges and keeps the cost of a full search animation low.
        """
        if not self.visited:
            return None
        w, h = COLS * CELL, ROWS * CELL
        sw, sh = max(1, w // 4), max(1, h // 4)
        small = pygame.Surface((sw, sh), pygame.SRCALPHA)
        step = CELL / 4.0
        size = int(math.ceil(step))
        colour = (VISITED[0], VISITED[1], VISITED[2], 205)
        for row, col in self.visited:
            pygame.draw.rect(small, colour,
                             (int(col * step), int(row * step), size, size))
        return pygame.transform.smoothscale(small, (w, h))

    # ------------------------------------------------------------- the page
    def draw_background(self):
        self.screen.blit(self.background, (0, 0))

    def hexagon(self, centre, radius):
        """The six corners of a pointy-top hexagon."""
        points = []
        for i in range(6):
            angle = math.radians(60 * i - 90)
            points.append((centre[0] + radius * math.cos(angle),
                           centre[1] + radius * math.sin(angle)))
        return points

    # ------------------------------------------------------------ the header
    def draw_header(self):
        # The explorer itself is the mark: a small hexagon beside the name.
        mark = (MARGIN + 10, 26)
        accent = self.accent
        pygame.draw.polygon(self.screen, accent["mark"], self.hexagon(mark, 11))
        pygame.draw.polygon(self.screen, accent["mark_light"],
                            self.hexagon((mark[0] - 0.6, mark[1] - 0.8), 7))
        pygame.draw.polygon(self.screen, accent["mark_edge"],
                            self.hexagon(mark, 11), 1)
        x = MARGIN + 28
        title = tracked(self.title_font, "Maze Explorer", INK, 0.4)
        self.screen.blit(title, (x, 12))
        # No letter spacing here: at 11 px the gaps between capitals opened
        # up enough that "BREADTH" read as "BREATH".
        subtitle = tracked(self.subtitle_font,
                           "BREADTH-FIRST SEARCH   ·   SHORTEST PATH ON A 2-D GRID",
                           MUTED, 0.0)
        self.screen.blit(subtitle, (x + 1, 41))
        self.draw_legend()

    def draw_legend(self):
        items = [("Wall", WALL), ("Visited", VISITED), ("Frontier", FRONTIER),
                 ("Path", self.accent["path"]), ("Start", START), ("Goal", GOAL)]
        gap, dot = 16, 7
        labels = [tracked(self.small_font, label, INK_SOFT, 0.5) for label, _ in items]
        width = sum(dot + 6 + label.get_width() for label in labels) + gap * (len(items) - 1)
        height = 26
        pill = pygame.Rect(WIDTH - MARGIN - width - 24, 16, width + 24, height)
        fx = self.fx
        fx.fill((0, 0, 0, 0))
        pygame.draw.rect(fx, (255, 255, 255, 170), pill, border_radius=height // 2)
        pygame.draw.rect(fx, (255, 255, 255, 220), pill, 1, border_radius=height // 2)
        self.screen.blit(fx, (0, 0))
        x = pill.x + 12
        for (label, colour), surface in zip(items, labels):
            centre = (x + dot // 2, pill.centery)
            pygame.draw.circle(self.screen, colour, centre, dot // 2)
            self.screen.blit(surface, (x + dot + 6, pill.centery - surface.get_height() // 2 + 1))
            x += dot + 6 + surface.get_width() + gap

    # ----------------------------------------------------------- the buttons
    def make_buttons(self):
        specs = [("Generate", 116), ("Solve", 92), ("Start", 88),
                 ("Goal", 84), ("Clear", 88), ("Reset", 88)]
        buttons = {}
        x = MARGIN
        for name, width in specs:
            buttons[name] = pygame.Rect(x, HEADER_H + 7, width, BTN_H)
            x += width + 9
        return buttons

    def button_at(self, pos):
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return name
        return None

    def draw_buttons(self):
        for name, rect in self.buttons.items():
            active = name.lower() == self.mode
            hovered = self.hover == name
            pressed = self.pressed == name
            # The hover state eases in and out instead of snapping.
            blend = self.hover_t.get(name, 0.0)
            blend += ((1.0 if hovered else 0.0) - blend) * 0.3
            self.hover_t[name] = blend
            lift = int(round(-blend)) + (1 if pressed else 0)
            body = rect.move(0, lift)
            if active:
                if name == "Start":
                    fill, border, label_colour = START_TINT, START, START_DEEP
                else:
                    fill, border, label_colour = GOAL_TINT, GOAL, GOAL_DEEP
            elif pressed:
                fill, border, label_colour = BTN_DOWN, BORDER, INK
            else:
                fill = lerp(BTN, BTN_HOVER, blend)
                border = lerp(BORDER, BORDER_HOVER, blend)
                label_colour = lerp(INK_SOFT, INK, blend)
            if not pressed:
                self.draw_shadow(body, radius=BTN_RADIUS, spread=10,
                                 alpha=5 + int(3 * blend), dy=2)
            pygame.draw.rect(self.screen, fill, body, border_radius=BTN_RADIUS)
            pygame.draw.rect(self.screen, border, body, 1, border_radius=BTN_RADIUS)
            label = tracked(self.button_font, name, label_colour, 0.5)
            self.screen.blit(label, label.get_rect(center=body.center))

        hint = tracked(self.small_font, "Drag to draw   ·   right-drag to erase", MUTED, 0.4)
        self.screen.blit(hint, hint.get_rect(
            midright=(WIDTH - MARGIN, HEADER_H + 7 + BTN_H // 2 - 1)))

    def draw_status(self):
        # The status line gets its own band between the buttons and the board,
        # with room underneath for the card's shadow.
        top = HEADER_H + TOOLBAR_H + 7
        message = self.status_font.render(self.message, True, INK)
        message_rect = message.get_rect(topleft=(MARGIN + 1, top))
        self.screen.blit(message, message_rect)
        size = tracked(self.small_font, "%d × %d CELLS" % (ROWS, COLS), MUTED, 0.6)
        self.screen.blit(size, size.get_rect(
            midright=(WIDTH - MARGIN - 2, message_rect.centery)))

    def draw_chrome(self):
        """Everything around the board: title band, buttons and status line."""
        self.draw_header()
        self.draw_buttons()
        self.draw_status()

    # ------------------------------------------------------------- the board
    def draw_grid(self):
        board = pygame.Rect(MARGIN, BAR, COLS * CELL, ROWS * CELL)
        self.draw_shadow(board.inflate(CARD_PAD * 2, CARD_PAD * 2),
                         radius=CARD_RADIUS, spread=26, alpha=13, dy=8)
        self.screen.blit(self.card, (board.x - CARD_PAD, board.y - CARD_PAD))

        fog = self.fog_layer()
        if fog is not None:
            self.screen.blit(fog, board.topleft)

        walls = self.wall_layer()
        self.screen.blit(self._wall_shadow, (board.x + 1, board.y + 3))
        self.screen.blit(walls, board.topleft)

        for row in range(ROWS):
            for col in range(COLS):
                if self.grid[row][col] == 1:
                    continue
                if (row, col) in self.visited or (row, col) in (self.start, self.goal):
                    continue
                self.screen.blit(self.tile_dot,
                                 self.tile_dot.get_rect(center=cell_rect(row, col).center))

        self.draw_route()
        self.draw_markers()
        self.draw_head()

    def draw_markers(self):
        """Start is a filled mint disc, goal is a rose ring the explorer can
        land inside."""
        if self.start is not None:
            centre = cell_rect(*self.start).center
            disc = self.disc_sprite(10, START, (255, 255, 255), 2)
            self.screen.blit(disc, disc.get_rect(center=centre))
            label = self.marker_font.render("S", True, (255, 255, 255))
            self.screen.blit(label, label.get_rect(center=centre))
        if self.goal is not None:
            centre = cell_rect(*self.goal).center
            fx = self.fx
            fx.fill((0, 0, 0, 0))
            pygame.draw.circle(fx, (GOAL[0], GOAL[1], GOAL[2], 46), centre, 11)
            self.screen.blit(fx, (0, 0))
            # A white halo under the ring keeps the goal readable when the
            # route running into it is red or blue.
            halo_ring = self.ring_sprite(12, (255, 255, 255), 6)
            self.screen.blit(halo_ring, halo_ring.get_rect(center=centre))
            ring = self.ring_sprite(12, GOAL, 3)
            self.screen.blit(ring, ring.get_rect(center=centre))
            label = self.marker_font.render("G", True, GOAL_DEEP)
            self.screen.blit(label, label.get_rect(center=centre))

    def draw_route(self):
        """The answer: one continuous ribbon through the cell centres, with a
        light core, rounded ends and a glow that follows the head."""
        if not self.path:
            return
        points = [cell_rect(row, col).center for row, col in self.path]
        accent = self.accent

        fx = self.fx
        fx.fill((0, 0, 0, 0))
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 700.0)
        glow = self.halo(int(52 + 10 * pulse), accent["glow"], 120)
        fx.blit(glow, glow.get_rect(center=points[-1]))
        for point in points[-5:-1]:
            trail_glow = self.halo(30, accent["glow"], 55)
            fx.blit(trail_glow, trail_glow.get_rect(center=point))
        self.screen.blit(fx, (0, 0))

        if len(points) > 1:
            pygame.draw.lines(self.screen, accent["path"], False, points, RIBBON_W)
        for point in points:
            pygame.draw.circle(self.screen, accent["path"], point, RIBBON_W // 2)
        if len(points) > 1:
            pygame.draw.lines(self.screen, accent["edge"], False, points, 2)
        for point in points:
            pygame.draw.circle(self.screen, accent["edge"], point, 1)

    def draw_head(self):
        """The explorer: a glossy violet hexagon at the front of the ribbon."""
        if not self.path:
            return
        head = self.path[-1]
        on_goal = head == self.goal
        centre = cell_rect(*head).center
        radius = 10 if on_goal else 11
        fx = self.fx
        fx.fill((0, 0, 0, 0))
        # A slow breath on the halo: the explorer looks alive, not switched on.
        pulse = math.sin(pygame.time.get_ticks() / 620.0)
        glow = self.halo(64 + int(4 * pulse), self.accent["glow"], 255)
        fx.blit(glow, glow.get_rect(center=centre))
        shade = self.halo(38, (74, 64, 116), 95)
        fx.blit(shade, shade.get_rect(center=(centre[0], centre[1] + 4)))
        self.screen.blit(fx, (0, 0))
        if on_goal:
            # The goal keeps its rose: the token lands on a soft rose disc so
            # the arrival still reads as the goal, not as a lost marker.
            pad = self.disc_sprite(12, (GOAL[0], GOAL[1], GOAL[2], 110))
            self.screen.blit(pad, pad.get_rect(center=centre))
        head_sprite = self.head_sprite(radius, on_goal)
        self.screen.blit(head_sprite, head_sprite.get_rect(center=centre))

    def draw_frontier(self, surface, cells):
        """The frontier: small warm sparks where the search will go next."""
        target = surface if surface is not None else self.screen
        for row, col in cells:
            if (row, col) in (self.start, self.goal):
                continue
            centre = cell_rect(row, col).center
            glow = self.halo(18, FRONTIER, 70)
            target.blit(glow, glow.get_rect(center=centre))
            dot = self.disc_sprite(3, FRONTIER)
            target.blit(dot, dot.get_rect(center=centre))

    def draw(self):
        self.draw_background()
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
            # A new maze comes with a new accent: blue, then red, then purple.
            self.set_accent(self.accent_index + 1)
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
