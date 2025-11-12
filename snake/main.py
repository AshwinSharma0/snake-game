# main.py — Snake Pro (Fast Start, 3 Modes, No Sound)
import pygame, random, sys, time, math
from collections import deque

# ---------- Config ----------
CELL = 24
COLS, ROWS = 26, 18
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL
BASE_FPS = 12
RENDER_FPS = 60

WHITE = (245, 245, 245)
BG_TOP = (10, 14, 22)
BG_BOTTOM = (26, 36, 54)
GRID_LINE = (28, 32, 44)
SNAKE_COLOR = (90, 230, 110)

FOOD_COLORS = {
    "pink":   (255, 120, 180),  # lose
    "red":    (255, 70, 70),    # speed up
    "green":  (70, 230, 120),   # slow
    "yellow": (255, 215, 70),   # freeze
}

FONT_NAME = None
FOOD_LIFETIME = 10.0

# ---------- Helpers ----------
def grid_to_pixel_xy(pos): x, y = pos; return x * CELL, y * CELL
def grid_center_px(pos): x, y = grid_to_pixel_xy(pos); return x + CELL//2, y + CELL//2
def random_empty(snake_body, walls):
    s, w = set(snake_body), set(walls)
    while True:
        p = (random.randrange(COLS), random.randrange(ROWS))
        if p not in s and p not in w: return p

# ---------- Wall Patterns ----------
def generate_pattern_walls(level="hard", return_name=False):
    """Generate wall patterns by difficulty."""
    walls, name = set(), None

    if level == "easy":  # no walls
        name = "none"
        return (name, set()) if return_name else set()

    elif level == "medium":  # simple shapes
        name = random.choice(["border", "cross", "islands"])
    else:  # hard
        name = random.choice(["border", "maze", "zigzag", "diamond", "cross", "islands"])

    if name == "border":
        for x in range(COLS): walls.add((x, 0)); walls.add((x, ROWS - 1))
        for y in range(ROWS): walls.add((0, y)); walls.add((COLS - 1, y))

    elif name == "maze":
        for y in range(2, ROWS - 2, 3):
            gap = random.randrange(1, COLS-1)
            for x in range(1, COLS - 1):
                if x != gap: walls.add((x, y))

    elif name == "zigzag":
        for i in range(3, ROWS - 3):
            walls.add((((i * 2)) % COLS, i))
            walls.add((((i * 2) + 1) % COLS, i))

    elif name == "diamond":
        cx, cy = COLS // 2, ROWS // 2
        for r in range(3, min(COLS, ROWS)//3):
            for dx in range(-r, r + 1):
                dy = r - abs(dx)
                walls.add((cx + dx, cy + dy))
                walls.add((cx + dx, cy - dy))

    elif name == "cross":
        cx, cy = COLS // 2, ROWS // 2
        for x in range(COLS):
            if abs(x - cx) % 3 == 0: walls.add((x, cy))
        for y in range(ROWS):
            if abs(y - cy) % 3 == 0: walls.add((cx, y))

    elif name == "islands":
        for _ in range(6 if level == "medium" else 10):
            cx, cy = random.randrange(2, COLS - 2), random.randrange(2, ROWS - 2)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if random.random() < 0.8: walls.add((cx + dx, cy + dy))

    # clear spawn zone
    cx, cy = COLS // 2, ROWS // 2
    for x in range(cx - 2, cx + 3):
        for y in range(cy - 2, cy + 3):
            walls.discard((x, y))

    return (name, walls) if return_name else walls

# ---------- Particles ----------
class Particle:
    __slots__ = ("x","y","vx","vy","life","max_life","color","radius")
    def __init__(self, x, y, color):
        ang = random.uniform(0, math.tau)
        spd = random.uniform(60, 140)
        self.vx, self.vy = math.cos(ang)*spd, math.sin(ang)*spd
        self.x, self.y = x, y
        self.max_life = random.uniform(0.35, 0.6)
        self.life = self.max_life
        self.color, self.radius = color, random.randint(2, 4)
    def update(self, dt):
        self.x += self.vx*dt; self.y += self.vy*dt
        self.vx *= (1 - 2.5*dt); self.vy *= (1 - 2.5*dt)
        self.vy += 30 * dt; self.life -= dt
    def draw(self, screen):
        if self.life <= 0: return
        alpha = int(255 * (self.life / self.max_life))
        s = pygame.Surface((self.radius*2, self.radius*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (self.radius, self.radius), self.radius)
        screen.blit(s, (self.x - self.radius, self.y - self.radius))

# ---------- Snake ----------
class Snake:
    def __init__(self):
        mid = (COLS // 2, ROWS // 2)
        self.body = deque([mid, (mid[0]-1, mid[1]), (mid[0]-2, mid[1])])
        self.dir = (1, 0); self.grow = 0
    def head(self): return self.body[0]
    def set_dir(self, d):
        if (d[0] == -self.dir[0] and d[1] == -self.dir[1]): return
        self.dir = d
    def step(self):
        hx, hy = self.head(); dx, dy = self.dir
        new = ((hx + dx) % COLS, (hy + dy) % ROWS)
        self.body.appendleft(new)
        if self.grow > 0: self.grow -= 1
        else: self.body.pop()
    def collides_self(self): return list(self.body).count(self.head()) > 1

# ---------- Game ----------
class Game:
    def __init__(self, screen, level="hard"):
        self.screen, self.clock, self.level = screen, pygame.time.Clock(), level
        self.bg_surface = self.make_background()
        self.reset()

    def make_background(self):
        bg = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            r = int(BG_TOP[0]*(1-t) + BG_BOTTOM[0]*t)
            g = int(BG_TOP[1]*(1-t) + BG_BOTTOM[1]*t)
            b = int(BG_TOP[2]*(1-t) + BG_BOTTOM[2]*t)
            pygame.draw.line(bg, (r,g,b), (0,y), (WIDTH,y))
        for x in range(0, WIDTH, CELL): pygame.draw.line(bg, GRID_LINE, (x,0),(x,HEIGHT))
        for y in range(0, HEIGHT, CELL): pygame.draw.line(bg, GRID_LINE, (0,y),(WIDTH,y))
        return bg

    def reset(self):
        self.pattern_name, self.walls = generate_pattern_walls(self.level, return_name=True)
        print(f"🧱 New pattern ({self.level}): {self.pattern_name}")
        self.snake = Snake()
        self.score, self.speed_mod, self.power_ends, self.freeze_until = 0, 1.0, 0.0, 0.0
        self.prev_body = list(self.snake.body)
        self.last_move_ms = pygame.time.get_ticks()
        self.particles, self.head_trail = [], deque(maxlen=14)
        self.food = random_empty(self.snake.body, self.walls)
        self.food_type = random.choice(list(FOOD_COLORS.keys()))
        self.food_spawn_time = time.time()
        self.running, self.game_over = True, False
        self.show_pattern_until = time.time() + 1.5

    def respawn_food(self):
        self.food = random_empty(self.snake.body, self.walls)
        self.food_type = random.choice(list(FOOD_COLORS.keys()))
        self.food_spawn_time = time.time()

    def eat_food(self):
        ftype = self.food_type
        fx, fy = grid_center_px(self.food)
        for _ in range(22): self.particles.append(Particle(fx, fy, FOOD_COLORS[ftype]))
        if ftype == "pink": self.running = False; self.game_over = True; return
        elif ftype == "red": self.speed_mod = 1.9; self.power_ends = time.time() + 4
        elif ftype == "green": self.speed_mod = 0.6; self.power_ends = time.time() + 4
        elif ftype == "yellow": self.freeze_until = time.time() + 3
        self.score += 10; self.snake.grow += 2; self.respawn_food()

    def update(self, dt):
        for p in self.particles: p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        if self.power_ends and time.time() > self.power_ends: self.speed_mod, self.power_ends = 1.0, 0
        if time.time() - self.food_spawn_time > FOOD_LIFETIME: self.respawn_food()
        if time.time() < self.freeze_until:
            self.head_trail.append(grid_center_px(self.snake.head())); return

        step_interval_ms = int(1000 / (BASE_FPS * self.speed_mod))
        now = pygame.time.get_ticks()
        if now - self.last_move_ms >= step_interval_ms:
            self.prev_body = list(self.snake.body)
            self.snake.step(); self.last_move_ms = now
            if self.snake.head() == self.food: self.eat_food()
            if self.snake.collides_self() or self.snake.head() in self.walls:
                self.running, self.game_over = False, True
        self.head_trail.append(grid_center_px(self.snake.head()))

    def draw_particles(self):
        for p in self.particles: p.draw(self.screen)

    def draw(self):
        self.screen.blit(self.bg_surface, (0,0))
        self.draw_walls(); self.draw_food(); self.draw_snake()
        self.draw_particles(); self.draw_hud()

    def draw_food(self):
        fx, fy = grid_to_pixel_xy(self.food)
        fcol = FOOD_COLORS[self.food_type]
        pygame.draw.circle(self.screen, fcol, (fx + CELL//2, fy + CELL//2), CELL//2 - 3)
        remain = FOOD_LIFETIME - (time.time() - self.food_spawn_time)
        if remain > 0:
            frac = remain / FOOD_LIFETIME
            inner_r = max(1, int((CELL//2 - 4) * (1 - frac)))
            pygame.draw.circle(self.screen, (0,0,0), (fx + CELL//2, fy + CELL//2), inner_r)

    def draw_snake(self):
        n = len(self.head_trail)
        for i, pos in enumerate(self.head_trail):
            alpha = int(40 * (i / max(1, n)))
            s = pygame.Surface((12,12), pygame.SRCALPHA)
            pygame.draw.circle(s, (120,255,150,alpha), (6,6), 6)
            self.screen.blit(s, (pos[0]-6,pos[1]-6))
        for i, seg in enumerate(self.snake.body):
            x, y = grid_to_pixel_xy(seg)
            shade = 0.9 ** (i/2)
            col = (int(SNAKE_COLOR[0]*shade), int(SNAKE_COLOR[1]*shade), int(SNAKE_COLOR[2]*shade))
            pygame.draw.rect(self.screen, col, (x+1,y+1,CELL-2,CELL-2), border_radius=10)

    def draw_walls(self):
        if not self.walls: return
        bright = (180,200,255)
        for (x,y) in self.walls:
            px, py = grid_to_pixel_xy((x,y))
            pygame.draw.rect(self.screen, bright, (px+1,py+1,CELL-2,CELL-2), border_radius=6)

    def draw_hud(self):
        f = pygame.font.Font(FONT_NAME, 20)
        self.screen.blit(f.render(f"Score: {self.score}", True, WHITE), (10,8))
        self.screen.blit(f.render(f"Mode: {self.level}", True, WHITE), (10,30))
        remain = int(max(0, FOOD_LIFETIME - (time.time() - self.food_spawn_time)))
        self.screen.blit(f.render(f"Food: {remain}s", True, WHITE), (WIDTH//2-40,8))
        if time.time() < self.show_pattern_until:
            pf = pygame.font.Font(FONT_NAME, 28)
            txt = pf.render(self.pattern_name.upper(), True, (180,220,255))
            self.screen.blit(txt, txt.get_rect(center=(WIDTH//2, HEIGHT//2 - 90)))
        if self.game_over:
            of = pygame.font.Font(FONT_NAME, 48)
            surf = of.render("GAME OVER", True, (240,80,80))
            rect = surf.get_rect(center=(WIDTH//2, HEIGHT//2))
            self.screen.blit(surf, rect)
            tip = f.render("Press R to restart or ESC for menu", True, WHITE)
            self.screen.blit(tip, tip.get_rect(center=(WIDTH//2, HEIGHT//2 + 40)))

# ---------- Main ----------
def main():
    pygame.display.init(); pygame.font.init()
    _ = pygame.font.Font(FONT_NAME, 20); _ = pygame.font.Font(FONT_NAME, 40)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake Pro 🐍 — 3 Modes, No Sound")

    in_menu, select_mode = True, True
    chosen_level = "hard"
    title_font, small_font = pygame.font.Font(FONT_NAME, 40), pygame.font.Font(FONT_NAME, 20)
    game = None

    while True:
        if select_mode:
            screen.fill((15,20,32))
            title = title_font.render("Select Mode", True, (180,220,255))
            opts = [
                ("1. Easy", "No walls — open play"),
                ("2. Medium", "Simple walls — balanced"),
                ("3. Hard", "Complex random patterns"),
            ]
            screen.blit(title, title.get_rect(center=(WIDTH//2, HEIGHT//2 - 80)))
            for i,(name,desc) in enumerate(opts):
                t = small_font.render(name, True, WHITE)
                d = small_font.render(desc, True, (200,200,200))
                screen.blit(t, (WIDTH//2 - 100, HEIGHT//2 - 20 + i*40))
                screen.blit(d, (WIDTH//2 - 100, HEIGHT//2 - 2 + i*40 + 20))
            pygame.display.flip()

            for e in pygame.event.get():
                if e.type == pygame.QUIT: pygame.quit(); sys.exit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_1: chosen_level="easy"; select_mode=False; game=Game(screen,"easy")
                    elif e.key == pygame.K_2: chosen_level="medium"; select_mode=False; game=Game(screen,"medium")
                    elif e.key == pygame.K_3: chosen_level="hard"; select_mode=False; game=Game(screen,"hard")
                    elif e.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()
            continue

        dt = game.clock.tick(RENDER_FPS)/1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP,pygame.K_w): game.snake.set_dir((0,-1))
                elif e.key in (pygame.K_DOWN,pygame.K_s): game.snake.set_dir((0,1))
                elif e.key in (pygame.K_LEFT,pygame.K_a): game.snake.set_dir((-1,0))
                elif e.key in (pygame.K_RIGHT,pygame.K_d): game.snake.set_dir((1,0))
                elif e.key == pygame.K_ESCAPE: select_mode=True
                elif e.key == pygame.K_r: game.reset()

        if game.running: game.update(dt)
        game.draw(); pygame.display.flip()

if __name__ == "__main__":
    main()
