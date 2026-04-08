import pygame
import sys
import random
import os

WIDTH, HEIGHT = 800, 600
FPS = 60

FLOOR_COLOR = (40, 40, 40)
TABLE_COLOR = (139, 69, 19)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
CYAN = (0, 255, 255)
ORANGE = (255, 140, 0)
YELLOW = (255, 255, 0)

pygame.init()
pygame.mixer.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Si Oyen Nakal")
clock = pygame.time.Clock()
font_large = pygame.font.SysFont(None, 72)
font_small = pygame.font.SysFont(None, 32)

TABLE_DRAW_X, TABLE_DRAW_Y = 150, 100
TABLE_WIDTH, TABLE_HEIGHT = 500, 400
PLAY_AREA_RECT = pygame.Rect(TABLE_DRAW_X, TABLE_DRAW_Y, TABLE_WIDTH, TABLE_HEIGHT - 40)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HS_FILE = os.path.join(BASE_DIR, "highscore.txt")

def load_highscore():
    try:
        if os.path.exists(HS_FILE):
            with open(HS_FILE, "r") as f:
                return int(f.read())
    except:
        pass
    return 0

def save_highscore(new_score):
    try:
        with open(HS_FILE, "w") as f:
            f.write(str(new_score))
    except:
        pass

def get_asset_path(name):
    locations = [
        os.path.join(BASE_DIR, name),
        os.path.join(BASE_DIR, "assets", name),
        os.path.join(BASE_DIR, "assets", "img", name),
        os.path.join(BASE_DIR, "assets", "sfx", name)
    ]
    for loc in locations:
        if os.path.exists(loc): return loc
    return locations[0]

def load_image(name, size, fallback_color):
    try:
        path = get_asset_path(name)
        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(image, size)
    except:
        surf = pygame.Surface(size); surf.fill(fallback_color); return surf

def load_sfx(name, vol):
    try:
        path = get_asset_path(name)
        s = pygame.mixer.Sound(path); s.set_volume(vol); return s
    except: return None

IMG_KUCING = load_image("sprite.png", (60, 60), ORANGE)
IMG_PIRING = load_image("piring.png", (45, 45), (200, 200, 200))
IMG_VAS = load_image("vas.png", (60, 90), (255, 215, 0))
IMG_SAPU = load_image("sapu.png", (160, 55), (128, 0, 128))
IMG_WELCOME = load_image("welcome_screen.png", (WIDTH, HEIGHT), (20, 20, 20))
IMG_LANTAI = load_image("lantai.png", (WIDTH, HEIGHT), FLOOR_COLOR)
IMG_MEJA = load_image("meja.png", (TABLE_WIDTH, TABLE_HEIGHT), TABLE_COLOR)

SFX_CLICK = load_sfx("click.mp3", 0.2)
SFX_SCREECH = load_sfx("cat_screech.mp3", 0.4)
SFX_MENANG = load_sfx("menang.mp3", 0.15)
SFX_PIRING = load_sfx("piring_pecah.mp3", 0.5)
SFX_VAS = load_sfx("vas_pecah.mp3", 0.25)

try:
    pygame.mixer.music.load(get_asset_path("bgm.mp3"))
    pygame.mixer.music.set_volume(0.5); pygame.mixer.music.play(-1)
except: pass

class Entitas(pygame.sprite.Sprite):
    def __init__(self, x, y, image):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=(x, y))

class Kucing(Entitas):
    def __init__(self):
        super().__init__(WIDTH//2, HEIGHT//2, IMG_KUCING)
        self.base_speed = 6 

    def get_push_chain(self, dx, dy, barang_group):
        chain = []
        test_rect = self.rect.copy()
        test_rect.x += dx; test_rect.y += dy
        to_check = [b for b in barang_group if test_rect.colliderect(b.rect)]
        while to_check:
            b = to_check.pop(0)
            if b not in chain:
                chain.append(b)
                future_rect = b.rect.copy()
                future_rect.x += dx; future_rect.y += dy
                others = [o for o in barang_group if o != b and o not in chain and future_rect.colliderect(o.rect)]
                to_check.extend(others)
        return chain

    def update(self, barang_group):
        keys = pygame.key.get_pressed()
        dir_x, dir_y = 0, 0
        
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: dir_x = -1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dir_x = 1
        if keys[pygame.K_w] or keys[pygame.K_UP]: dir_y = -1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: dir_y = 1

        if dir_x != 0:
            chain_x = self.get_push_chain(dir_x * self.base_speed, 0, barang_group)
            cur_speed = self.base_speed
            for b in chain_x:
                if b.push_speed < cur_speed: cur_speed = b.push_speed
            dx = dir_x * cur_speed
            self.rect.x += dx
            for b in chain_x: b.rect.x += dx

        if dir_y != 0:
            chain_y = self.get_push_chain(0, dir_y * self.base_speed, barang_group)
            cur_speed = self.base_speed
            for b in chain_y:
                if b.push_speed < cur_speed: cur_speed = b.push_speed
            dy = dir_y * cur_speed
            self.rect.y += dy
            for b in chain_y: b.rect.y += dy
        self.rect.clamp_ip(PLAY_AREA_RECT)

class Barang(Entitas):
    def __init__(self, x, y, image, poin, push_speed, sound_type):
        super().__init__(x, y, image)
        self.poin, self.push_speed, self.sound_type = poin, push_speed, sound_type
    def update_barang(self):
        return not PLAY_AREA_RECT.collidepoint(self.rect.center)

class Piring(Barang):
    def __init__(self, x, y): super().__init__(x, y, IMG_PIRING, 10, 4, "piring")
class Vas(Barang):
    def __init__(self, x, y): super().__init__(x, y, IMG_VAS, 50, 3, "vas")

class Sapu(Entitas):
    def __init__(self, x, y, speed_x, speed_y):
        super().__init__(x, y, IMG_SAPU)
        self.vel_x, self.vel_y = speed_x, speed_y
    def update_sapu(self):
        self.rect.x += self.vel_x; self.rect.y += self.vel_y
        if self.rect.left <= 0: self.rect.left = 0; self.vel_x = abs(self.vel_x)
        elif self.rect.right >= WIDTH: self.rect.right = WIDTH; self.vel_x = -abs(self.vel_x)
        if self.rect.top <= 0: self.rect.top = 0; self.vel_y = abs(self.vel_y)
        elif self.rect.bottom >= HEIGHT: self.rect.bottom = HEIGHT; self.vel_y = -abs(self.vel_y)

def spawn_aman(kelas_barang, grup_barang, player):
    for _ in range(100):
        x = random.randint(PLAY_AREA_RECT.left + 25, PLAY_AREA_RECT.right - 25)
        y = random.randint(PLAY_AREA_RECT.top + 25, PLAY_AREA_RECT.bottom - 25)
        b = kelas_barang(x, y)
        if not b.rect.colliderect(player.rect) and not pygame.sprite.spritecollideany(b, grup_barang): return b 
    return kelas_barang(WIDTH//2, HEIGHT//2)

def reset_game(skor_bawaan=0, level=1):
    player = Kucing()
    all_sprites = pygame.sprite.Group(player)
    barang_group, sapu_group = pygame.sprite.Group(), pygame.sprite.Group()
    for _ in range(1 + level):
        p = spawn_aman(Piring, barang_group, player); barang_group.add(p); all_sprites.add(p)
    for _ in range(level):
        v = spawn_aman(Vas, barang_group, player); barang_group.add(v); all_sprites.add(v)
    
    side = random.choice(['top', 'bottom', 'left', 'right'])
    if side == 'top': sx, sy = random.randint(0, WIDTH), -60
    elif side == 'bottom': sx, sy = random.randint(0, WIDTH), HEIGHT + 60
    elif side == 'left': sx, sy = -170, random.randint(0, HEIGHT)
    else: sx, sy = WIDTH + 170, random.randint(0, HEIGHT)
    
    arah_x, arah_y = random.choice([-1, 1]), random.choice([-1, 1])
    speed_k = 3.5 + (level * 0.5)
    if speed_k > 13: speed_k = 13
    
    s = Sapu(sx, sy, arah_x * speed_k, arah_y * speed_k)
    sapu_group.add(s); all_sprites.add(s)
    return player, all_sprites, barang_group, sapu_group, skor_bawaan, level

current_level = 1
skor = 0
skor_awal_level = 0
nyawa = 3
highscore = load_highscore()
player, all_sprites, barang_group, sapu_group, skor, current_level = reset_game(0, 1)
show_menu, game_over, game_win, level_failed = True, False, False, False

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        if event.type == pygame.KEYDOWN:
            if show_menu and event.key == pygame.K_SPACE:
                if SFX_CLICK: SFX_CLICK.play(); show_menu = False
            elif level_failed and event.key == pygame.K_r:
                if SFX_CLICK: SFX_CLICK.play()
                level_failed = False
                player, all_sprites, barang_group, sapu_group, skor, current_level = reset_game(skor_awal_level, current_level)
            elif game_over and event.key == pygame.K_r:
                if SFX_CLICK: SFX_CLICK.play()
                current_level = 1
                skor = 0
                skor_awal_level = 0
                nyawa = 3
                player, all_sprites, barang_group, sapu_group, skor, current_level = reset_game(0, 1)
                game_over = False
            elif game_win and event.key == pygame.K_r:
                if SFX_CLICK: SFX_CLICK.play()
                current_level += 1
                skor_awal_level = skor
                player, all_sprites, barang_group, sapu_group, skor, current_level = reset_game(skor, current_level)
                game_win = False
            if event.key == pygame.K_q: pygame.quit(); sys.exit()

    if not show_menu and not game_over and not game_win and not level_failed:
        player.update(barang_group)
        for s in sapu_group: s.update_sapu()
        for b in list(barang_group):
            if b.update_barang():
                skor += b.poin
                if b.sound_type == "piring" and SFX_PIRING: SFX_PIRING.play()
                elif b.sound_type == "vas" and SFX_VAS: SFX_VAS.play()
                b.kill()
        
        if skor > highscore:
            highscore = skor
            save_highscore(highscore)

        if len(barang_group) == 0:
            if SFX_MENANG: SFX_MENANG.play(); game_win = True
        
        if pygame.sprite.spritecollide(player, sapu_group, False):
            if SFX_SCREECH: SFX_SCREECH.play()
            nyawa -= 1
            if nyawa > 0:
                level_failed = True
            else:
                game_over = True

    screen.blit(IMG_WELCOME if show_menu else IMG_LANTAI, (0, 0))
    if not show_menu:
        screen.blit(IMG_MEJA, (TABLE_DRAW_X, TABLE_DRAW_Y))
        all_sprites.draw(screen)
        
        ui_bg_left = pygame.Surface((180, 110)); ui_bg_left.set_alpha(150); ui_bg_left.fill((0, 0, 0))
        screen.blit(ui_bg_left, (10, 10))
        screen.blit(font_small.render(f"Skor: {skor}", True, WHITE), (20, 20))
        screen.blit(font_small.render(f"Level: {current_level}", True, CYAN), (20, 50))
        screen.blit(font_small.render(f"Nyawa: {nyawa}", True, RED), (20, 80))
        
        hs_txt = font_small.render(f"Highest: {highscore}", True, YELLOW)
        hs_bg_w = hs_txt.get_width() + 40
        ui_bg_right = pygame.Surface((hs_bg_w, 45)); ui_bg_right.set_alpha(150); ui_bg_right.fill((0, 0, 0))
        screen.blit(ui_bg_right, (WIDTH - hs_bg_w - 10, 10))
        screen.blit(hs_txt, (WIDTH - hs_bg_w + 10, 20))

        if game_over or game_win or level_failed:
            ov = pygame.Surface((WIDTH, HEIGHT)); ov.set_alpha(180); ov.fill((0, 0, 0))
            screen.blit(ov, (0, 0))
            
            if game_over:
                txt = "GAME OVER!"
                clr = RED
            elif level_failed:
                txt = "KUCING TERTANGKAP!"
                clr = ORANGE
            else:
                txt = "LEVEL CLEAR!"
                clr = GREEN
                
            msg = font_large.render(txt, True, clr)
            screen.blit(msg, msg.get_rect(center=(WIDTH//2, HEIGHT//2 - 50)))
            
            if game_win or game_over:
                score_msg = font_small.render(f"Final Score: {skor} | High Score: {highscore}", True, WHITE)
                screen.blit(score_msg, score_msg.get_rect(center=(WIDTH//2, HEIGHT//2 + 10)))
            elif level_failed:
                score_msg = font_small.render(f"Sisa Nyawa: {nyawa}", True, WHITE)
                screen.blit(score_msg, score_msg.get_rect(center=(WIDTH//2, HEIGHT//2 + 10)))
            
            if game_over:
                sub_txt = "Tekan 'R' untuk Main dari Awal | 'Q' untuk Keluar"
            elif level_failed:
                sub_txt = "Tekan 'R' untuk Ulang Level | 'Q' untuk Keluar"
            else:
                sub_txt = "Tekan 'R' untuk Lanjut | 'Q' untuk Keluar"
                
            sub = font_small.render(sub_txt, True, WHITE)
            screen.blit(sub, sub.get_rect(center=(WIDTH//2, HEIGHT//2 + 60)))

    pygame.display.flip()
    clock.tick(FPS)