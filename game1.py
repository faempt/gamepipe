import pygame
import sys
import random
import json
import os
import math

# ==========================================
# 1. UI & COLORS (ธีม Modern Pastel & 3D)
# ==========================================
WHITE = (255, 255, 255)
BLACK = (30, 40, 50)             
DARK_GRAY = (200, 215, 230)      
PIPE_BASE = (130, 145, 160)      # สีท่อหลัก
PIPE_BORDER = (100, 115, 130)    # ขอบเงาท่อ
PIPE_HIGHLIGHT = (160, 175, 190) # แสงสะท้อนบนท่อ

BLUE = (110, 180, 245)           
WATER_BLUE = (60, 160, 255)      
WATER_LIGHT = (140, 210, 255)    # สีแสงสะท้อนของน้ำ
GREEN = (110, 210, 140)          
RED = (255, 120, 140)            
BG_COLOR = (170, 210, 240)       
BOARD_BG = (250, 252, 255)       
BOARD_SHADOW = (140, 180, 215)   
GOLD = (240, 180, 50)            
TEXT_COLOR = (60, 90, 110)      
TILE_BORDER = (230, 240, 250)    

HOVER_BLUE = (140, 200, 255)
HOVER_GREEN = (140, 230, 170)
HOVER_RED = (255, 150, 170)

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

_fonts = {}
def get_font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.SysFont("arial", size, bold=True)
    return _fonts[size]

# ==========================================
# 2. PARTICLES & EFFECTS (แอนิเมชันพื้นหลัง)
# ==========================================
class Particle:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.radius = random.randint(2, 6)
        self.speed = random.uniform(0.5, 2.0)
        self.wobble_speed = random.uniform(0.01, 0.05)
        self.wobble_amount = random.uniform(10, 30)
        self.seed = random.uniform(0, math.pi * 2)

    def update(self):
        self.y -= self.speed
        if self.y < -10:
            self.y = SCREEN_HEIGHT + 10
            self.x = random.randint(0, SCREEN_WIDTH)
        
    def draw(self, surface):
        # สร้างฟองอากาศโปร่งแสง
        wobble_x = self.x + math.sin(pygame.time.get_ticks() * self.wobble_speed + self.seed) * self.wobble_amount
        pygame.draw.circle(surface, (255, 255, 255, 100), (int(wobble_x), int(self.y)), self.radius)
        # วงกลมหลอกๆ เพื่อให้ดูเหมือนมีแสงสะท้อนบนฟองอากาศ
        pygame.draw.circle(surface, WHITE, (int(wobble_x - 1), int(self.y - 1)), self.radius // 2)

# ==========================================
# 3. GUI ELEMENTS (ปุ่ม 3D)
# ==========================================
class Button:
    def __init__(self, x, y, width, height, text, color, hover_color, text_color=WHITE):
        self.rect = pygame.Rect(x, y, width, height)
        self.shadow_rect = pygame.Rect(x, y + 5, width, height) # เงา 3D ด้านล่าง
        self.text = text
        self.base_color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.click_offset = 0

    def draw(self, surface):
        self.click_offset = 3 if self.is_hovered else 0
        current_rect = pygame.Rect(self.rect.x, self.rect.y + self.click_offset, self.rect.width, self.rect.height)
        
        # วาดเงา 3D ด้านล่าง
        pygame.draw.rect(surface, (max(0, self.base_color[0]-50), max(0, self.base_color[1]-50), max(0, self.base_color[2]-50)), self.shadow_rect, border_radius=15)
        
        # วาดตัวปุ่ม
        color = self.hover_color if self.is_hovered else self.base_color
        pygame.draw.rect(surface, color, current_rect, border_radius=15)
        
        # แสงสะท้อนด้านบนของปุ่ม (Highlight)
        highlight_rect = pygame.Rect(current_rect.x + 5, current_rect.y + 3, current_rect.width - 10, 5)
        pygame.draw.rect(surface, (255, 255, 255, 100), highlight_rect, border_radius=5)
        pygame.draw.rect(surface, WHITE, current_rect, 2, border_radius=15)
        
        font = get_font(30)
        if self.rect.height <= 50: font = get_font(22)
        
        # วาดข้อความพร้อมเงาข้อความ
        text_surf_shadow = font.render(self.text, True, (0, 0, 0))
        text_rect_shadow = text_surf_shadow.get_rect(center=(current_rect.centerx + 1, current_rect.centery + 1))
        surface.blit(text_surf_shadow, text_rect_shadow)
        
        text_surf = font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=current_rect.center)
        surface.blit(text_surf, text_rect)

    def check_hover(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.is_hovered:
                return True
        return False

def draw_text(surface, text, size, x, y, color=TEXT_COLOR, align="center", shadow=False):
    font = get_font(size)
    if shadow:
        shadow_surf = font.render(text, True, BOARD_SHADOW)
        shadow_rect = shadow_surf.get_rect()
        if align == "center": shadow_rect.center = (x + 2, y + 2)
        elif align == "topleft": shadow_rect.topleft = (x + 2, y + 2)
        surface.blit(shadow_surf, shadow_rect)

    text_surf = font.render(text, True, color)
    text_rect = text_surf.get_rect()
    if align == "center": text_rect.center = (x, y)
    elif align == "topleft": text_rect.topleft = (x, y)
    surface.blit(text_surf, text_rect)

# ==========================================
# 4. TILE LOGIC (ท่อ 3D มีไฟกะพริบ)
# ==========================================
class Tile:
    TYPES = {
        "straight": [True, False, True, False],
        "curve": [True, True, False, False],
        "cross": [True, True, True, True],
        "source": [False, True, False, False],
        "goal": [False, False, False, True],
        "blocked": [False, False, False, False]
    }

    def __init__(self, tile_type):
        self.type = tile_type
        self.rotation = 0
        self.base_connections = self.TYPES[tile_type].copy()
        self.is_filled = False

    def rotate(self):
        if self.type not in ["source", "goal", "blocked"]:
            self.rotation = (self.rotation + 1) % 4

    def get_connections(self):
        conns = self.base_connections
        return [conns[(i - self.rotation) % 4] for i in range(4)]

    def draw(self, surface, x, y, size):
        center_x, center_y = x + size // 2, y + size // 2
        pipe_width = size // 2.5
        inner_width = pipe_width * 0.6
        
        time_tick = pygame.time.get_ticks()

        # วาดสิ่งกีดขวาง (กล่องเหล็ก)
        if self.type == "blocked":
            block_rect = pygame.Rect(x + 10, y + 10, size - 20, size - 20)
            pygame.draw.rect(surface, DARK_GRAY, block_rect, border_radius=8)
            pygame.draw.rect(surface, WHITE, (x+12, y+12, size-24, 6), border_radius=3) # แสงเงา
            pygame.draw.line(surface, RED, (x+16, y+16), (x+size-16, y+size-16), 5)
            pygame.draw.line(surface, RED, (x+size-16, y+16), (x+16, y+size-16), 5)
            return

        conns = self.get_connections()
        
        # === PASS 1: วาดท่อฐาน (ขอบสีเข้มสร้างมิติ) ===
        if self.type not in ["source", "goal"]:
            # ตรงกลาง
            if any(conns): pygame.draw.circle(surface, PIPE_BORDER, (center_x, center_y), pipe_width//2)
            # แขนท่อ
            if conns[0]: pygame.draw.rect(surface, PIPE_BORDER, (center_x - pipe_width//2, y, pipe_width, size//2))
            if conns[1]: pygame.draw.rect(surface, PIPE_BORDER, (center_x, center_y - pipe_width//2, size//2, pipe_width))
            if conns[2]: pygame.draw.rect(surface, PIPE_BORDER, (center_x - pipe_width//2, center_y, pipe_width, size//2))
            if conns[3]: pygame.draw.rect(surface, PIPE_BORDER, (x, center_y - pipe_width//2, size//2, pipe_width))

            # === PASS 2: วาดสีท่อด้านใน ===
            inner_pipe = pipe_width - 4
            if any(conns): pygame.draw.circle(surface, PIPE_BASE, (center_x, center_y), inner_pipe//2)
            if conns[0]: pygame.draw.rect(surface, PIPE_BASE, (center_x - inner_pipe//2, y, inner_pipe, size//2))
            if conns[1]: pygame.draw.rect(surface, PIPE_BASE, (center_x, center_y - inner_pipe//2, size//2, inner_pipe))
            if conns[2]: pygame.draw.rect(surface, PIPE_BASE, (center_x - inner_pipe//2, center_y, inner_pipe, size//2))
            if conns[3]: pygame.draw.rect(surface, PIPE_BASE, (x, center_y - inner_pipe//2, size//2, inner_pipe))

        # === PASS 3: วาดน้ำไหล (ถ้ามี) ===
        if self.is_filled:
            water_w = inner_width
            pulse = math.sin(time_tick * 0.005) * 2 # เอฟเฟกต์น้ำเต้นตุบๆ
            water_w += pulse

            if self.type not in ["source", "goal"]:
                if any(conns): pygame.draw.circle(surface, WATER_BLUE, (center_x, center_y), water_w//2)
                if conns[0]: pygame.draw.rect(surface, WATER_BLUE, (center_x - water_w//2, y, water_w, size//2))
                if conns[1]: pygame.draw.rect(surface, WATER_BLUE, (center_x, center_y - water_w//2, size//2, water_w))
                if conns[2]: pygame.draw.rect(surface, WATER_BLUE, (center_x - water_w//2, center_y, water_w, size//2))
                if conns[3]: pygame.draw.rect(surface, WATER_BLUE, (x, center_y - water_w//2, size//2, water_w))

                # เอฟเฟกต์แสงสะท้อนบนน้ำวิ่งๆ
                offset = (time_tick // 20) % size
                if conns[0] or conns[2]: # แนวตั้ง
                    pygame.draw.line(surface, WATER_LIGHT, (center_x, y + offset), (center_x, y + offset + 10), 3)
                if conns[1] or conns[3]: # แนวนอน
                    pygame.draw.line(surface, WATER_LIGHT, (x + offset, center_y), (x + offset + 10, center_y), 3)

        # === PASS 4: Source & Goal (เรืองแสง) ===
        if self.type == "source":
            glow_radius = size//3 + math.sin(time_tick * 0.005) * 4
            pygame.draw.circle(surface, HOVER_GREEN, (center_x, center_y), glow_radius)
            pygame.draw.circle(surface, GREEN, (center_x, center_y), size//3.5)
            pygame.draw.circle(surface, WHITE, (center_x, center_y), size//3.5, 3)
            pygame.draw.circle(surface, WHITE, (center_x - 4, center_y - 4), 4) # เงาสะท้อนไฟ
        elif self.type == "goal":
            glow_radius = size//3 + math.sin(time_tick * 0.005) * 4
            pygame.draw.circle(surface, HOVER_RED, (center_x, center_y), glow_radius)
            pygame.draw.circle(surface, RED, (center_x, center_y), size//3.5)
            pygame.draw.circle(surface, WHITE, (center_x, center_y), size//3.5, 3)
            pygame.draw.circle(surface, WHITE, (center_x - 4, center_y - 4), 4)

# ==========================================
# 5. GRID & ALGORITHM
# ==========================================
class Grid:
    def __init__(self, difficulty, score):
        if difficulty == "EASY": self.rows, self.cols, self.num_blocks = 5, 5, min(2 + score // 3, 5)
        elif difficulty == "NORMAL": self.rows, self.cols, self.num_blocks = min(6 + score // 5, 7), min(6 + score // 5, 7), min(5 + score // 2, 10)
        else: self.rows, self.cols, self.num_blocks = 8, 8, min(10 + score, 18)
            
        self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]
        self.source_pos = (random.randint(0, self.rows - 1), 0)
        self.goal_pos = (random.randint(0, self.rows - 1), self.cols - 1)
        self.generate_random_board()

    def generate_random_board(self):
        for r in range(self.rows):
            for c in range(self.cols):
                self.grid[r][c] = Tile("straight")

        path = self._generate_solvable_path()
        for i in range(1, len(path) - 1):
            prev_r, prev_c = path[i-1]
            curr_r, curr_c = path[i]
            next_r, next_c = path[i+1]
            if (prev_r - curr_r == 0 and next_r - curr_r == 0) or (prev_c - curr_c == 0 and next_c - curr_c == 0):
                self.grid[curr_r][curr_c] = Tile("straight")
            else:
                self.grid[curr_r][curr_c] = Tile("curve")

        path_set = set(path)
        blocks_placed = 0
        for r in range(self.rows):
            for c in range(self.cols):
                if (r, c) not in path_set:
                    if blocks_placed < self.num_blocks and random.random() < 0.3:
                        self.grid[r][c] = Tile("blocked")
                        blocks_placed += 1
                    else:
                        self.grid[r][c] = Tile(random.choice(["straight", "curve", "cross"]))
                
                if (r, c) != self.source_pos and (r, c) != self.goal_pos:
                    for _ in range(random.randint(0, 3)): self.grid[r][c].rotate()

        sr, sc = self.source_pos
        gr, gc = self.goal_pos
        
        source_tile = Tile("source")
        nr, nc = path[1]
        if nr < sr: source_tile.rotation = 3
        elif nr > sr: source_tile.rotation = 1
        elif nc > sc: source_tile.rotation = 0
        
        goal_tile = Tile("goal")
        pr, pc = path[-2]
        if pr < gr: goal_tile.rotation = 1
        elif pr > gr: goal_tile.rotation = 3
        elif pc < gc: goal_tile.rotation = 0

        self.grid[sr][sc] = source_tile
        self.grid[gr][gc] = goal_tile

    def _generate_solvable_path(self):
        max_attempts = 1000
        attempts = 0
        while attempts < max_attempts:
            attempts += 1
            path = [self.source_pos]
            curr = self.source_pos
            visited = set([self.source_pos])
            stuck = False
            
            while curr != self.goal_pos:
                r, c = curr
                neighbors = []
                if r > 0: neighbors.append((r-1, c))
                if r < self.rows - 1: neighbors.append((r+1, c))
                if c < self.cols - 1: neighbors.append((r, c+1))
                
                valid_neighbors = [n for n in neighbors if n not in visited]
                if not valid_neighbors:
                    stuck = True; break
                    
                if (r, c+1) in valid_neighbors and random.random() < 0.6: next_pos = (r, c+1)
                else: next_pos = random.choice(valid_neighbors)
                    
                path.append(next_pos)
                visited.add(next_pos)
                curr = next_pos
            
            if not stuck: return path 
                
        # Fallback (เส้นตรงธรรมดา)
        fallback_path = []
        r, c = self.source_pos
        gr, gc = self.goal_pos
        while c < gc: fallback_path.append((r, c)); c += 1
        while r < gr: fallback_path.append((r, c)); r += 1
        while r > gr: fallback_path.append((r, c)); r -= 1
        fallback_path.append(self.goal_pos)
        return fallback_path

    def clear_water(self):
        for r in range(self.rows):
            for c in range(self.cols):
                self.grid[r][c].is_filled = False

    def handle_click(self, mouse_pos, offset_x, offset_y, tile_size):
        mx, my = mouse_pos
        c = (mx - offset_x) // tile_size
        r = (my - offset_y) // tile_size
        if 0 <= r < self.rows and 0 <= c < self.cols:
            self.grid[r][c].rotate()
            self.clear_water()

    def check_connection(self):
        self.clear_water()
        directions = [(-1, 0), (0, 1), (1, 0), (0, -1)]
        opposite = [2, 3, 0, 1]

        stack = [self.source_pos]
        visited = set()
        reached_goal = False
        
        while stack:
            curr_r, curr_c = stack.pop()
            if (curr_r, curr_c) in visited: continue
                
            visited.add((curr_r, curr_c))
            curr_tile = self.grid[curr_r][curr_c]
            curr_tile.is_filled = True
            if (curr_r, curr_c) == self.goal_pos: reached_goal = True

            conns = curr_tile.get_connections()
            for i, (dr, dc) in enumerate(directions):
                if conns[i]:
                    nr, nc = curr_r + dr, curr_c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        next_tile = self.grid[nr][nc]
                        next_conns = next_tile.get_connections()
                        if next_conns[opposite[i]] and (nr, nc) not in visited:
                            stack.append((nr, nc))
        return reached_goal

    def draw(self, surface, offset_x, offset_y, tile_size):
        board_width = self.cols * tile_size
        board_height = self.rows * tile_size
        
        # วาดเงากระดานหลายชั้นเพื่อความนุ่มนวล
        pygame.draw.rect(surface, (BOARD_SHADOW[0], BOARD_SHADOW[1], BOARD_SHADOW[2], 50), 
                         pygame.Rect(offset_x + 10, offset_y + 10, board_width, board_height), border_radius=20)
        pygame.draw.rect(surface, BOARD_SHADOW, 
                         pygame.Rect(offset_x + 5, offset_y + 5, board_width, board_height), border_radius=20)
        
        # วาดกระดานหลัก
        board_rect = pygame.Rect(offset_x, offset_y, board_width, board_height)
        pygame.draw.rect(surface, BOARD_BG, board_rect, border_radius=20)

        # วาดเส้นตารางมินิมอล
        for r in range(1, self.rows):
            pygame.draw.line(surface, TILE_BORDER, (offset_x, offset_y + r * tile_size), (offset_x + board_width, offset_y + r * tile_size), 2)
        for c in range(1, self.cols):
            pygame.draw.line(surface, TILE_BORDER, (offset_x + c * tile_size, offset_y), (offset_x + c * tile_size, offset_y + board_height), 2)

        for r in range(self.rows):
            for c in range(self.cols):
                self.grid[r][c].draw(surface, offset_x + c * tile_size, offset_y + r * tile_size, tile_size)
                
        # ขอบรอบนอกกระดานเพื่อความเนี้ยบ
        pygame.draw.rect(surface, WHITE, board_rect, 6, border_radius=20)

# ==========================================
# 6. MAIN GAME FRAMEWORK
# ==========================================
class Game:
    def __init__(self):
        pygame.init()
        # เปิดการใช้ Alpha channel แบบผสมผสาน
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Pipe Hero - Beautiful Edition")
        self.clock = pygame.time.Clock()
        
        self.particles = [Particle() for _ in range(30)] # สร้างอนุภาค 30 ตัว
        self.surface_fx = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        self.state = "MENU"
        self.score, self.lives = 0, 3
        self.difficulty = "NORMAL"
        self.high_scores = self.load_data()
        
        self.grid, self.tile_size = None, 60
        self.offset_x, self.offset_y = 0, 0
        self.flow_timer, self.is_flowing = 0, False

        # --- เมนูหลัก ---
        self.btn_start = Button(300, 250, 200, 60, "START", BLUE, HOVER_BLUE)
        self.btn_how = Button(300, 330, 200, 60, "HOW TO PLAY", GREEN, HOVER_GREEN)
        self.btn_exit = Button(300, 410, 200, 60, "EXIT", RED, HOVER_RED)
        
        # --- เมนูระดับความยาก ---
        self.btn_easy = Button(300, 200, 200, 60, "EASY", GREEN, HOVER_GREEN)
        self.btn_normal = Button(300, 280, 200, 60, "NORMAL", BLUE, HOVER_BLUE)
        self.btn_hard = Button(300, 360, 200, 60, "HARD", RED, HOVER_RED)
        self.btn_back = Button(300, 440, 200, 60, "BACK", DARK_GRAY, TEXT_COLOR)
        
        # --- ปุ่มในเกม ---
        self.btn_menu_ingame = Button(SCREEN_WIDTH - 140, 20, 120, 45, "MENU", RED, HOVER_RED)
        self.btn_check = Button(SCREEN_WIDTH - 140, 80, 120, 55, "CHECK!", GREEN, HOVER_GREEN)

    def load_data(self):
        if os.path.exists('save.json'):
            try:
                with open('save.json', 'r') as f: return json.load(f).get("high_scores", {"EASY": 0, "NORMAL": 0, "HARD": 0})
            except: pass
        return {"EASY": 0, "NORMAL": 0, "HARD": 0}

    def save_data(self):
        with open('save.json', 'w') as f: json.dump({"high_scores": self.high_scores}, f)

    def start_new_game(self, diff):
        self.difficulty, self.score, self.lives = diff, 0, 3
        self.generate_level()
        self.state = "PLAYING"

    def generate_level(self):
        self.grid = Grid(self.difficulty, self.score)
        self.is_flowing = False
        gw, gh = self.grid.cols * self.tile_size, self.grid.rows * self.tile_size
        self.offset_x, self.offset_y = (SCREEN_WIDTH - gw) // 2, (SCREEN_HEIGHT - gh) // 2 + 10

    def draw_background(self):
        self.screen.fill(BG_COLOR)
        self.surface_fx.fill((0,0,0,0))
        for p in self.particles:
            p.update()
            p.draw(self.surface_fx)
        self.screen.blit(self.surface_fx, (0,0))

    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.quit_game()

            if self.state == "MENU":
                if self.btn_start.is_clicked(event): self.state = "DIFFICULTY"
                elif self.btn_how.is_clicked(event): self.state = "HOW_TO_PLAY"
                elif self.btn_exit.is_clicked(event): self.quit_game()
            elif self.state == "HOW_TO_PLAY":
                if self.btn_back.is_clicked(event): self.state = "MENU"
            elif self.state == "DIFFICULTY":
                if self.btn_easy.is_clicked(event): self.start_new_game("EASY")
                elif self.btn_normal.is_clicked(event): self.start_new_game("NORMAL")
                elif self.btn_hard.is_clicked(event): self.start_new_game("HARD")
                elif self.btn_back.is_clicked(event): self.state = "MENU"
            elif self.state == "PLAYING" and not self.is_flowing:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.btn_menu_ingame.is_clicked(event): self.state = "MENU"
                    elif self.btn_check.is_clicked(event):
                        if self.grid.check_connection():
                            self.is_flowing = True
                            self.flow_timer = pygame.time.get_ticks()
                        else:
                            self.lives -= 1
                            if self.lives <= 0: self.state = "GAME_OVER"
                    else:
                        self.grid.handle_click(mouse_pos, self.offset_x, self.offset_y, self.tile_size)
            elif self.state == "GAME_OVER":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: self.state = "MENU"

    def update(self):
        m_pos = pygame.mouse.get_pos()
        if self.state == "MENU":
            self.btn_start.check_hover(m_pos); self.btn_how.check_hover(m_pos); self.btn_exit.check_hover(m_pos)
        elif self.state == "HOW_TO_PLAY" or self.state == "DIFFICULTY":
            self.btn_back.check_hover(m_pos)
            if self.state == "DIFFICULTY":
                self.btn_easy.check_hover(m_pos); self.btn_normal.check_hover(m_pos); self.btn_hard.check_hover(m_pos)
        elif self.state == "PLAYING":
            self.btn_menu_ingame.check_hover(m_pos); self.btn_check.check_hover(m_pos)
            if self.is_flowing and pygame.time.get_ticks() - self.flow_timer > 1200:
                self.score += 1
                if self.score > self.high_scores[self.difficulty]:
                    self.high_scores[self.difficulty] = self.score
                    self.save_data()
                self.generate_level()

    def draw(self):
        self.draw_background() # วาดพื้นหลังใหม่ทุกเฟรม
        
        if self.state == "MENU":
            draw_text(self.screen, "PIPE HERO", 70, SCREEN_WIDTH//2, 120, WHITE, shadow=True)
            self.btn_start.draw(self.screen); self.btn_how.draw(self.screen); self.btn_exit.draw(self.screen)
        elif self.state == "HOW_TO_PLAY":
            draw_text(self.screen, "HOW TO PLAY", 50, SCREEN_WIDTH//2, 100, WHITE, shadow=True)
            inst = ["1. Click pipes to rotate.", "2. Connect Green (Source) to Red (Goal).", 
                    "3. Press 'CHECK!' to test water flow.", "4. You have 3 lives per game!"]
            for i, t in enumerate(inst): draw_text(self.screen, t, 28, SCREEN_WIDTH//2, 180 + (i * 45), WHITE, shadow=True)
            self.btn_back.draw(self.screen)
        elif self.state == "DIFFICULTY":
            draw_text(self.screen, "SELECT MODE", 50, SCREEN_WIDTH//2, 120, WHITE, shadow=True)
            self.btn_easy.draw(self.screen); self.btn_normal.draw(self.screen); self.btn_hard.draw(self.screen); self.btn_back.draw(self.screen)
        elif self.state == "PLAYING":
            # กล่อง UI โค้งมน
            ui_rect = pygame.Rect(15, 15, 150, 130)
            pygame.draw.rect(self.screen, BOARD_BG, ui_rect, border_radius=15)
            pygame.draw.rect(self.screen, WHITE, ui_rect, 3, border_radius=15)
            
            draw_text(self.screen, f"MODE: {self.difficulty}", 18, 25, 25, align="topleft", color=TEXT_COLOR)
            draw_text(self.screen, f"SCORE: {self.score}", 24, 25, 50, align="topleft", color=BLUE)
            draw_text(self.screen, f"BEST: {self.high_scores[self.difficulty]}", 22, 25, 80, align="topleft", color=GOLD)
            
            # วาดหัวใจ (แอนิเมชันกระพริบถ้าน้อยกว่า 2)
            heart_color = RED if (self.lives > 1 or pygame.time.get_ticks() % 500 > 250) else WHITE
            draw_text(self.screen, f"LIVES: {self.lives}", 22, 25, 105, align="topleft", color=heart_color)
            
            self.btn_menu_ingame.draw(self.screen)
            self.btn_check.draw(self.screen)
            if self.grid: self.grid.draw(self.screen, self.offset_x, self.offset_y, self.tile_size)
                
        elif self.state == "GAME_OVER":
            draw_text(self.screen, "GAME OVER", 70, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 60, RED, shadow=True)
            draw_text(self.screen, f"Final Score: {self.score}", 40, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 20, WHITE, shadow=True)
            draw_text(self.screen, "Click to Menu", 24, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 80, WHITE)

        pygame.display.flip()

    def quit_game(self):
        self.save_data()
        pygame.quit(); sys.exit()

    def run(self):
        while True:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(60)

if __name__ == "__main__":
    Game().run()