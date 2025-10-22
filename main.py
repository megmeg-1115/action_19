# action_19/main.py
import math
import random
import pygame
from pygame.locals import QUIT, KEYDOWN, KEYUP, K_ESCAPE, K_SPACE, K_UP, K_DOWN, K_s, K_r

# -----------------------
# Basic Config
# -----------------------
WIDTH, HEIGHT = 560, 360
FPS = 60

GROUND_Y = HEIGHT - 80
INIT_SPEED = 5.5
SPEED_INC = 0.0009
GRAVITY = 0.7
JUMP_VELOCITY = -13.2
SLIDE_TIME = 22
INVINCIBLE_TIME = 60

# カラー（パステル）
SKY_TOP = (220, 240, 255)
SKY_BOTTOM = (245, 250, 255)
CLOUD = (255, 255, 255)  # 背景の雲は白に戻す
PASTEL_PINK = (255, 180, 210)
PASTEL_MINT = (180, 245, 220)
PASTEL_YELLOW = (255, 235, 150)
PASTEL_LILAC = (205, 190, 255)
PASTEL_BLUE = (170, 210, 255)
INK = (40, 45, 60)

# -----------------------
# Helpers
# -----------------------
def draw_vertical_gradient(surf, top_color, bottom_color):
    h = surf.get_height()
    for y in range(h):
        t = y / (h - 1)
        r = int(top_color[0]*(1-t) + bottom_color[0]*t)
        g = int(top_color[1]*(1-t) + bottom_color[1]*t)
        b = int(top_color[2]*(1-t) + bottom_color[2]*t)
        pygame.draw.line(surf, (r, g, b), (0, y), (surf.get_width(), y))

def draw_cloud(surf, x, y, scale=1.0, color=CLOUD):
    radii = [20, 28, 24, 18, 22]
    offsets = [(-30, 0), (-10, -10), (15, -5), (35, 0), (0, 10)]
    for (ox, oy), r in zip(offsets, radii):
        pygame.draw.circle(surf, color, (int(x+ox*scale), int(y+oy*scale)), int(r*scale))

def draw_heart(surf, x, y, size=10, color=(240, 80, 120)):
    t = size
    pygame.draw.circle(surf, color, (x - t//3, y - t//3), t//3)
    pygame.draw.circle(surf, color, (x + t//3, y - t//3), t//3)
    pts = [(x - t//2, y - t//5), (x, y + t//2), (x + t//2, y - t//5)]
    pygame.draw.polygon(surf, color, pts)

# -----------------------
# Player
# -----------------------
class Player:
    def __init__(self):
        self.w_run, self.h_run = 42, 56
        self.w_slide, self.h_slide = 56, 34
        self.x = 90
        self.y = GROUND_Y - self.h_run
        self.vy = 0.0
        self.is_ground = True
        self.is_sliding = False
        self.slide_timer = 0
        self.coins = 0
        self.lives = 3
        self.invincible = 0
        self.anim_t = 0.0
        # ダブルジャンプ
        self.max_jumps = 2
        self.jumps_used = 0

    def rect(self):
        if self.is_sliding:
            return pygame.Rect(self.x, self.y + (self.h_run - self.h_slide), self.w_slide, self.h_slide)
        return pygame.Rect(self.x, self.y, self.w_run, self.h_run)

    def jump(self):
        if self.jumps_used < self.max_jumps and not self.is_sliding:
            self.vy = JUMP_VELOCITY
            self.is_ground = False
            self.jumps_used += 1

    def start_slide(self):
        if self.is_ground and not self.is_sliding:
            self.is_sliding = True
            self.slide_timer = SLIDE_TIME

    def end_slide(self):
        self.is_sliding = False
        self.slide_timer = 0

    def land(self, new_y):
        h = self.h_slide if self.is_sliding else self.h_run
        self.y = new_y - h
        self.vy = 0
        self.is_ground = True
        self.jumps_used = 0

    def update(self):
        self.vy += GRAVITY
        self.y += self.vy
        if self.is_sliding:
            if self.slide_timer > 0:
                self.slide_timer -= 1
            else:
                self.end_slide()
        if self.invincible > 0:
            self.invincible -= 1
        self.anim_t += 0.12

    def handle_ground_collision(self):
        h = self.h_slide if self.is_sliding else self.h_run
        if self.y + h >= GROUND_Y:
            self.land(GROUND_Y)
        else:
            self.is_ground = False

    def draw(self, surf):
        c1, c2 = PASTEL_PINK, PASTEL_LILAC
        mix = (math.sin(self.anim_t) + 1) * 0.5
        color = (
            int(c1[0]*(1-mix) + c2[0]*mix),
            int(c1[1]*(1-mix) + c2[1]*mix),
            int(c1[2]*(1-mix) + c2[2]*mix),
        )
        r = self.rect()
        if self.invincible > 0 and (self.invincible // 5) % 2 == 0:
            return
        pygame.draw.rect(surf, color, r, border_radius=8)
        pygame.draw.circle(surf, INK, (r.x + r.w - 12, r.y + (12 if not self.is_sliding else 8)), 2)
        pygame.draw.rect(surf, PASTEL_MINT, (r.x+4, r.y+r.h-8, r.w-8, 6), border_radius=3)

# -----------------------
# Items / Enemies / Obstacles
# -----------------------
class Coin:
    def __init__(self, x, y):
        self.x = x; self.y = y; self.r = 10
        self.rect = pygame.Rect(self.x - self.r, self.y - self.r, self.r*2, self.r*2)
        self.t = random.random() * math.tau
    def update(self, speed):
        self.x -= speed
        self.rect.x = int(self.x - self.r)
        self.t += 0.25
    def draw(self, surf):
        glow = 2 + int(2*math.sin(self.t))
        pygame.draw.circle(surf, PASTEL_YELLOW, (int(self.x), int(self.y)), self.r)
        pygame.draw.circle(surf, (255, 255, 210), (int(self.x-3), int(self.y-3)), max(1, self.r - glow))

# 敵雲：spike（地上）は既存色、float（浮遊）だけ明るい紫に
class Enemy:
    def __init__(self, x, y, kind="spike"):
        self.x = x; self.y = y; self.kind = kind
        self.w, self.h = (36, 40) if kind == "spike" else (40, 28)
        self.rect = pygame.Rect(self.x, self.y, self.w, self.h)
        self.t = random.random() * math.tau
    def update(self, speed):
        self.x -= speed
        if self.kind == "float":
            self.t += 0.1
            self.y += math.sin(self.t) * 0.6
        self.rect.x = int(self.x); self.rect.y = int(self.y)
    def draw(self, surf):
        cloud_rect = pygame.Rect(int(self.x), int(self.y), self.w, self.h)
        if self.kind == "spike":
            pygame.draw.ellipse(surf, (150, 120, 200), cloud_rect)  # 既存の青紫
            for i in range(4):
                px = cloud_rect.x + 6 + i*7
                pygame.draw.polygon(surf, (100, 60, 160),
                                    [(px, cloud_rect.y), (px+6, cloud_rect.y), (px+3, cloud_rect.y-8)])
        else:
            # 浮遊する敵雲だけ紫をはっきり
            pygame.draw.ellipse(surf, (190, 140, 255), cloud_rect)   # 明るい紫
            bolt = [(cloud_rect.centerx-3, cloud_rect.y+6),
                    (cloud_rect.centerx+2, cloud_rect.y+10),
                    (cloud_rect.centerx-1, cloud_rect.y+18),
                    (cloud_rect.centerx+4, cloud_rect.y+16)]
            pygame.draw.lines(surf, (255, 250, 230), False, bolt, 2)  # 稲妻は白寄り

# 回復アイテム（大きめ）
class HeartItem:
    def __init__(self, x, y):
        self.x = x; self.y = y
        self.size = 16  # 表示サイズを拡大
        self.rect = pygame.Rect(self.x - 12, self.y - 12, 24, 24)  # 当たり判定も広め
        self.t = 0.0
    def update(self, speed):
        self.x -= speed
        self.rect.x = int(self.x - 12)
        self.t += 0.2
    def draw(self, surf):
        c = (255, 120 + int(40 * math.sin(self.t)), 160)
        draw_heart(surf, int(self.x), int(self.y), size=self.size, color=c)

# 乗れる雲
class Platform:
    def __init__(self, x, y, w=90, h=14):
        self.x = x; self.y = y; self.w = w; self.h = h
        self.rect = pygame.Rect(self.x, self.y, self.w, self.h)
    def update(self, speed):
        self.x -= speed
        self.rect.x = int(self.x)
    def draw(self, surf):
        base = pygame.Rect(int(self.x), int(self.y), self.w, self.h)
        pygame.draw.ellipse(surf, (240, 248, 255), base.inflate(20, 16))
        pygame.draw.ellipse(surf, (220, 236, 250), base.inflate(6, 0))

# スライドでくぐる低い天井（当たりは薄い帯のみ）
class Ceiling:
    def __init__(self, x, gap_bottom_y, thickness=18, span=120):
        self.x = x; self.span = span; self.thickness = thickness; self.gap_bottom_y = gap_bottom_y
        top = self.gap_bottom_y - self.thickness
        self.rect = pygame.Rect(self.x, top, self.span, self.thickness)
    def update(self, speed):
        self.x -= speed
        top = self.gap_bottom_y - self.thickness
        self.rect.x = int(self.x); self.rect.y = int(top)
    def draw(self, surf):
        top = self.gap_bottom_y - self.thickness
        for i in range(5):
            w = self.span - i*14
            x = int(self.x + i*7)
            pygame.draw.ellipse(surf, (230, 240, 255), (x, top - 10, w, self.thickness + 20))

# -----------------------
# Spawners
# -----------------------
def spawn_coin_row(objs, base_x, base_y=None):
    n = random.randint(3, 5)
    if base_y is None:
        base_y = GROUND_Y - random.randint(40, 70)
    dx = random.randint(24, 30)
    for i in range(n):
        objs.append(Coin(base_x + i*dx, base_y + int(10*math.sin(i))))

def spawn_enemy(enemies, base_x):
    if random.random() < 0.55:
        enemies.append(Enemy(base_x, GROUND_Y - 34, "spike"))
    else:
        enemies.append(Enemy(base_x, GROUND_Y - random.randint(110, 160), "float"))

def spawn_platform(platforms, coins, base_x):
    w = random.choice([80, 90, 110])
    y = GROUND_Y - random.randint(90, 160)
    p = Platform(base_x, y, w=w)
    platforms.append(p)
    if random.random() < 0.5:
        start_x = base_x + 16
        n = max(3, w // 24)
        for i in range(n):
            coins.append(Coin(start_x + i*20, y - 14))

def spawn_ceiling(ceilings, base_x):
    gap_bottom_y = GROUND_Y - 42  # スライドで通れる高さ
    span = random.randint(110, 150)
    th = random.randint(14, 20)
    ceilings.append(Ceiling(base_x, gap_bottom_y, thickness=th, span=span))

def spawn_heart(hearts, base_x):
    y = GROUND_Y - random.randint(60, 140)
    hearts.append(HeartItem(base_x, y))

# -----------------------
# Parallax background（背景は白雲のみ）
# -----------------------
class Parallax:
    def __init__(self):
        self.layers = []
        for ratio, count, scale in [(0.3, 5, 1.8), (0.5, 6, 1.2), (0.8, 7, 0.9)]:
            clouds = [[random.randint(0, WIDTH), random.randint(30, GROUND_Y - 120), scale] for _ in range(count)]
            self.layers.append([ratio, clouds])
    def update(self, base_speed):
        for ratio, clouds in self.layers:
            sp = base_speed * ratio
            for c in clouds:
                c[0] -= sp
                if c[0] < -80:
                    c[0] = WIDTH + random.randint(10, 120)
                    c[1] = random.randint(30, GROUND_Y - 120)
    def draw(self, surf):
        for ratio, clouds in self.layers:
            for x, y, s in clouds:
                draw_cloud(surf, x, y, s, color=CLOUD)  # すべて白

# -----------------------
# Game
# -----------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Cloud Coin Runner")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 22)
    bigfont = pygame.font.SysFont(None, 40)

    player = Player()
    coins, enemies, platforms, ceilings, hearts = [], [], [], [], []
    parallax = Parallax()

    speed = INIT_SPEED
    distance = 0.0
    state = "TITLE"  # TITLE / PLAY / GAMEOVER
    timers = {"coin": 0, "enemy": 0, "platform": 0, "ceiling": 0, "heart": 0}
    slide_hold = False

    def reset():
        nonlocal player, coins, enemies, platforms, ceilings, hearts
        nonlocal speed, distance, state
        player = Player()
        coins.clear(); enemies.clear(); platforms.clear(); ceilings.clear(); hearts.clear()
        parallax.__init__()
        speed = INIT_SPEED
        distance = 0.0
        for k in timers: timers[k] = 0
        state = "PLAY"

    bg = pygame.Surface((WIDTH, HEIGHT))
    draw_vertical_gradient(bg, SKY_TOP, SKY_BOTTOM)

    running = True
    while running:
        clock.tick(FPS)

        # --- Input ---
        for e in pygame.event.get():
            if e.type == QUIT:
                running = False
            elif e.type == KEYDOWN:
                if e.key == K_ESCAPE:
                    running = False
                if state == "TITLE":
                    if e.key in (K_SPACE, K_UP): reset()
                elif state == "PLAY":
                    if e.key in (K_SPACE, K_UP): player.jump()
                    if e.key in (K_DOWN, K_s):
                        slide_hold = True
                        player.start_slide()
                elif state == "GAMEOVER":
                    if e.key == K_r: reset()
            elif e.type == KEYUP:
                if e.key in (K_DOWN, K_s):
                    slide_hold = False
                    player.end_slide()

        # --- Update ---
        if state == "PLAY":
            base_speed = speed
            speed += SPEED_INC
            distance += base_speed / 12.0

            parallax.update(base_speed * 0.6)
            player.update()
            if slide_hold and player.is_ground:
                player.start_slide()

            # timers
            for k in timers: timers[k] += 1
            if timers["coin"] > random.randint(45, 80):
                spawn_coin_row(coins, WIDTH + 20)
                timers["coin"] = 0
            if timers["enemy"] > random.randint(80, 130):
                spawn_enemy(enemies, WIDTH + 10)
                timers["enemy"] = 0
            if timers["platform"] > random.randint(120, 180):
                spawn_platform(platforms, coins, WIDTH + 40)
                timers["platform"] = 0
            if timers["ceiling"] > random.randint(160, 220):
                spawn_ceiling(ceilings, WIDTH + 20)
                timers["ceiling"] = 0
            if timers["heart"] > random.randint(400, 600):  # たまに出る程度
                spawn_heart(hearts, WIDTH + 20)
                timers["heart"] = 0

            # move & cull
            for lst in (coins, enemies, platforms, ceilings, hearts):
                for obj in lst[:]:
                    obj.update(base_speed)
                    if getattr(obj, "x", -999) < -120:
                        lst.remove(obj)

            # coin pickup
            for c in coins[:]:
                if c.rect.colliderect(player.rect()):
                    player.coins += 1
                    coins.remove(c)

            # heart pickup
            for h in hearts[:]:
                if h.rect.colliderect(player.rect()):
                    if player.lives < 3:
                        player.lives += 1
                    hearts.remove(h)

            # enemies hit
            for en in enemies[:]:
                if en.rect.colliderect(player.rect()) and player.invincible == 0:
                    player.lives -= 1
                    player.invincible = INVINCIBLE_TIME
                    if player.lives <= 0:
                        state = "GAMEOVER"

            # land on platforms / ground
            if player.vy >= 0:
                r = player.rect()
                feet_prev = r.bottom - player.vy
                landed = False
                for p in platforms:
                    if r.right > p.rect.left and r.left < p.rect.right and feet_prev <= p.rect.top <= r.bottom:
                        player.land(p.rect.top)
                        landed = True
                        break
                if not landed:
                    player.handle_ground_collision()
            else:
                player.handle_ground_collision()

            # ceiling hit (slideで回避)
            for c in ceilings:
                if c.rect.colliderect(player.rect()) and not player.is_sliding and player.invincible == 0:
                    player.lives -= 1
                    player.invincible = INVINCIBLE_TIME
                    if player.lives <= 0:
                        state = "GAMEOVER"

        # --- Draw ---
        screen.blit(bg, (0, 0))
        parallax.draw(screen)

        # 雲の床
        for i in range(7):
            x = (i * 90) - (int(distance) % 90)
            pygame.draw.ellipse(screen, PASTEL_BLUE, (x, GROUND_Y-10, 120, 40))
            pygame.draw.ellipse(screen, PASTEL_MINT, (x+30, GROUND_Y-18, 120, 46))

        if state == "TITLE":
            title = bigfont.render("CLOUD COIN RUNNER", True, INK)
            tip1 = font.render("Space/Up: Jump (Double)  |  Down/S: Slide", True, INK)
            tip2 = font.render("Jump on clouds, slide under arches, grab hearts!", True, INK)
            tip3 = font.render("Press Space to Start", True, INK)
            screen.blit(title, (WIDTH//2 - title.get_width()//2, 86))
            screen.blit(tip1, (WIDTH//2 - tip1.get_width()//2, 148))
            screen.blit(tip2, (WIDTH//2 - tip2.get_width()//2, 172))
            screen.blit(tip3, (WIDTH//2 - tip3.get_width()//2, 198))
        else:
            for c in ceilings: c.draw(screen)
            for p in platforms: p.draw(screen)
            for c in coins: c.draw(screen)
            for e in enemies: e.draw(screen)
            for h in hearts: h.draw(screen)
            player.draw(screen)

            # UI
            ui_y = 10
            for i in range(player.lives):
                draw_heart(screen, 16 + i*18, ui_y + 10, size=12)
            coin_txt = font.render(f"★{player.coins}", True, INK)
            dist_txt = font.render(f"Dist:{int(distance)}", True, INK)
            screen.blit(coin_txt, (WIDTH - 130, 8))
            screen.blit(dist_txt, (WIDTH - 70, 8))

            if state == "GAMEOVER":
                over = bigfont.render("GAME OVER", True, (210, 70, 90))
                tip = font.render("Press R to Restart", True, INK)
                screen.blit(over, (WIDTH//2 - over.get_width()//2, 120))
                screen.blit(tip, (WIDTH//2 - tip.get_width()//2, 170))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
