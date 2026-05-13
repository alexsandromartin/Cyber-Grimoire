"""
Cyber-Grimoire — Duel 2077
Pré-visualização 3D em Python com GLFW + PyOpenGL + NumPy + Pillow.

Requisitos:
    pip install glfw PyOpenGL PyOpenGL_accelerate numpy Pillow

Execução:
    python main.py

Controles:
    [1..5]  selecionar zona inimiga e atacar (causa dano + glitch + partículas)
    [Q..T]  alternar ATK/DEF da carta aliada nas zonas 1..5
            (Q=z1, W=z2, E=z3, R=z4, T=z5)
    [SPACE] resetar duelo
    [ESC]   sair
    Mouse arrastar: orbitar câmera levemente
"""

import os
import sys
import math
import time
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
import glfw
from OpenGL.GL import *
from PIL import Image

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# --------------------------------------------------------------------------------------
# Cartas (espelha src/lib/cards.ts)
# --------------------------------------------------------------------------------------
@dataclass
class Card:
    cid: str
    name: str
    code: str
    atk: int
    dfn: int
    ctype: str
    image: str
    flavor: str

CARDS = [
    Card("c1", "Neon Samurai", "NS-2077", 2400, 1800, "Cyber-Warrior",
         os.path.join(ASSETS, "card-neon-samurai.jpg"), "Lâmina forjada em código quântico."),
    Card("c2", "Data Dragon",  "DD-9001", 2900, 2100, "Holo-Beast",
         os.path.join(ASSETS, "card-data-dragon.jpg"),  "Cuspe de pacotes corrompidos."),
    Card("c3", "Net Mage",     "NM-0451", 1900, 1600, "Spell-Runner",
         os.path.join(ASSETS, "card-net-mage.jpg"),    "Tece feitiços com syscalls."),
    Card("c4", "Bit Golem",    "BG-1024", 1500, 2800, "Defense-Core",
         os.path.join(ASSETS, "card-bit-golem.jpg"),   "Muralha de bytes endurecidos."),
]
ARENA_BG = os.path.join(ASSETS, "arena-bg.jpg")

# --------------------------------------------------------------------------------------
# Estado do duelo
# --------------------------------------------------------------------------------------
@dataclass
class Slot:
    card: Optional[Card] = None
    position: str = "ATK"          # ATK | DEF
    rot: float = 0.0               # ângulo Y atual (graus) — interpola até alvo
    glitch_until: float = 0.0      # timestamp final do efeito glitch

@dataclass
class Particle:
    x: float; y: float; z: float
    vx: float; vy: float; vz: float
    size: float
    color: Tuple[float, float, float]
    life: float
    born: float

@dataclass
class Duel:
    player: List[Slot] = field(default_factory=list)
    enemy:  List[Slot] = field(default_factory=list)
    player_lp: int = 4000
    enemy_lp:  int = 4000
    log: List[str] = field(default_factory=list)
    particles: List[Particle] = field(default_factory=list)

def initial_state() -> Duel:
    d = Duel()
    d.player = [
        Slot(CARDS[0], "ATK"), Slot(None, "ATK"),
        Slot(CARDS[3], "DEF"), Slot(CARDS[2], "ATK"),
        Slot(None, "ATK"),
    ]
    d.enemy = [
        Slot(None, "ATK"), Slot(CARDS[1], "ATK"),
        Slot(CARDS[3], "DEF"), Slot(None, "ATK"),
        Slot(CARDS[2], "ATK"),
    ]
    for s in d.player + d.enemy:
        s.rot = 90.0 if s.position == "DEF" else 0.0
    d.log = ["[SYS] Cyber-Grimoire iniciado.", "[SYS] Discos de pulso sincronizados."]
    return d

DUEL = initial_state()

def push_log(msg: str):
    DUEL.log.insert(0, msg)
    DUEL.log = DUEL.log[:7]

# --------------------------------------------------------------------------------------
# OpenGL helpers (perfil compatível, Legacy GL — simples e didático)
# --------------------------------------------------------------------------------------
TEXTURES: dict = {}
FONT_TEX: Optional[int] = None
FONT_W = 8
FONT_H = 12

def load_texture(path: str) -> int:
    if path in TEXTURES:
        return TEXTURES[path]
    img = Image.open(path).convert("RGBA")
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    data = np.array(img, dtype=np.uint8)
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data)
    TEXTURES[path] = tex
    return tex

def build_font_atlas():
    """Constrói um atlas 16x6 com ASCII 32..127 usando PIL."""
    global FONT_TEX, FONT_W, FONT_H
    from PIL import ImageDraw, ImageFont
    cw, ch = 10, 16
    cols, rows = 16, 6
    img = Image.new("RGBA", (cw*cols, ch*rows), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
    for i in range(96):
        ch_char = chr(32 + i)
        x = (i % cols) * cw
        y = (i // cols) * ch
        draw.text((x, y - 1), ch_char, fill=(255, 255, 255, 255), font=font)
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    data = np.array(img, dtype=np.uint8)
    FONT_TEX = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, FONT_TEX)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data)
    FONT_W, FONT_H = cw, ch

def draw_text(x: float, y: float, text: str, scale: float = 1.0,
              color=(0.85, 0.95, 1.0)):
    """Texto 2D em coordenadas de pixel (origem topo-esquerda)."""
    if FONT_TEX is None: return
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, FONT_TEX)
    glColor4f(*color, 1.0)
    cw, ch = FONT_W * scale, FONT_H * scale
    cols = 16
    glBegin(GL_QUADS)
    for i, c in enumerate(text):
        code = ord(c) - 32
        if code < 0 or code >= 96:
            continue
        u = (code % cols) / cols
        v = (code // cols) / 6
        du, dv = 1.0/cols, 1.0/6
        x0 = x + i*cw; y0 = y; x1 = x0 + cw; y1 = y + ch
        glTexCoord2f(u,      v + dv); glVertex2f(x0, y0)
        glTexCoord2f(u + du, v + dv); glVertex2f(x1, y0)
        glTexCoord2f(u + du, v);      glVertex2f(x1, y1)
        glTexCoord2f(u,      v);      glVertex2f(x0, y1)
    glEnd()
    glDisable(GL_TEXTURE_2D)

# --------------------------------------------------------------------------------------
# Geometria — desenho 3D de uma carta como quad com textura
# --------------------------------------------------------------------------------------
CARD_W = 1.3
CARD_H = 1.82

def draw_card_3d(slot: Slot, side: str, t: float):
    if slot.card is None:
        # zona vazia: quad pontilhado
        glDisable(GL_TEXTURE_2D)
        c = (0.0, 0.9, 1.0) if side == "player" else (0.95, 0.3, 0.85)
        glColor4f(*c, 0.25)
        glLineWidth(1.0)
        glBegin(GL_LINE_LOOP)
        glVertex3f(-CARD_W/2, -CARD_H/2, 0.001)
        glVertex3f( CARD_W/2, -CARD_H/2, 0.001)
        glVertex3f( CARD_W/2,  CARD_H/2, 0.001)
        glVertex3f(-CARD_W/2,  CARD_H/2, 0.001)
        glEnd()
        return

    card = slot.card
    tex = load_texture(card.image)

    # animação de rotação suave em direção ao alvo
    target = 90.0 if slot.position == "DEF" else 0.0
    slot.rot += (target - slot.rot) * 0.18

    glPushMatrix()
    glRotatef(slot.rot, 0, 1, 0)

    # glitch shake
    if t < slot.glitch_until:
        gx = (random.random() - 0.5) * 0.05
        gy = (random.random() - 0.5) * 0.05
        glTranslatef(gx, gy, 0)

    # dim quando em DEF
    if slot.position == "DEF":
        tint = (0.55, 0.55, 0.7, 1.0)
    else:
        tint = (1.0, 1.0, 1.0, 1.0)

    # quad com textura (ilustração)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tex)
    glColor4f(*tint)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex3f(-CARD_W/2, -CARD_H/2, 0)
    glTexCoord2f(1, 0); glVertex3f( CARD_W/2, -CARD_H/2, 0)
    glTexCoord2f(1, 1); glVertex3f( CARD_W/2,  CARD_H/2, 0)
    glTexCoord2f(0, 1); glVertex3f(-CARD_W/2,  CARD_H/2, 0)
    glEnd()
    glDisable(GL_TEXTURE_2D)

    # moldura neon
    edge = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
    glColor4f(*edge, 0.9)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    glVertex3f(-CARD_W/2, -CARD_H/2, 0.01)
    glVertex3f( CARD_W/2, -CARD_H/2, 0.01)
    glVertex3f( CARD_W/2,  CARD_H/2, 0.01)
    glVertex3f(-CARD_W/2,  CARD_H/2, 0.01)
    glEnd()

    # scanline animada
    sy = -CARD_H/2 + (math.sin(t*2.0)*0.5 + 0.5) * CARD_H
    glColor4f(1, 1, 1, 0.25)
    glBegin(GL_QUADS)
    glVertex3f(-CARD_W/2, sy, 0.012)
    glVertex3f( CARD_W/2, sy, 0.012)
    glVertex3f( CARD_W/2, sy+0.02, 0.012)
    glVertex3f(-CARD_W/2, sy+0.02, 0.012)
    glEnd()

    glPopMatrix()

# --------------------------------------------------------------------------------------
# Cenário: chão hexagonal + fundo
# --------------------------------------------------------------------------------------
def draw_floor():
    # backdrop como quad gigante texturizado
    glPushMatrix()
    glRotatef(-90, 1, 0, 0)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, load_texture(ARENA_BG))
    glColor4f(0.7, 0.7, 1.0, 1.0)
    glBegin(GL_QUADS)
    s = 18
    glTexCoord2f(0,0); glVertex3f(-s, -s, 0)
    glTexCoord2f(1,0); glVertex3f( s, -s, 0)
    glTexCoord2f(1,1); glVertex3f( s,  s, 0)
    glTexCoord2f(0,1); glVertex3f(-s,  s, 0)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    glPopMatrix()

    # linha BATTLE.NET central
    glColor4f(0.0, 0.95, 1.0, 0.8)
    glLineWidth(2.0)
    glBegin(GL_LINES)
    glVertex3f(-9, 0.02, 0); glVertex3f(9, 0.02, 0)
    glEnd()

    # marcadores das 5 zonas em cada lado
    for side, z in (("player", 2.0), ("enemy", -2.0)):
        c = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
        glColor4f(*c, 0.35)
        for i in range(5):
            x = (i - 2) * 1.7
            glBegin(GL_LINE_LOOP)
            glVertex3f(x - 0.78, 0.02, z - 1.05)
            glVertex3f(x + 0.78, 0.02, z - 1.05)
            glVertex3f(x + 0.78, 0.02, z + 1.05)
            glVertex3f(x - 0.78, 0.02, z + 1.05)
            glEnd()

def draw_cards_scene(t: float):
    for i, s in enumerate(DUEL.player):
        glPushMatrix()
        glTranslatef((i - 2) * 1.7, CARD_H/2, 2.0)
        glRotatef(-12, 1, 0, 0)
        draw_card_3d(s, "player", t)
        glPopMatrix()
    for i, s in enumerate(DUEL.enemy):
        glPushMatrix()
        glTranslatef((i - 2) * 1.7, CARD_H/2, -2.0)
        glRotatef(180, 0, 1, 0)
        glRotatef(-12, 1, 0, 0)
        draw_card_3d(s, "enemy", t)
        glPopMatrix()

# --------------------------------------------------------------------------------------
# Partículas (cubinhos do "glitch")
# --------------------------------------------------------------------------------------
def spawn_particles(x, y, z, n=22):
    now = time.time()
    for _ in range(n):
        DUEL.particles.append(Particle(
            x=x, y=y, z=z,
            vx=(random.random()-0.5)*2.2,
            vy=random.random()*2.2 + 1.0,
            vz=(random.random()-0.5)*2.2,
            size=0.06 + random.random()*0.08,
            color=random.choice([(0,0.95,1), (0.95,0.3,0.85), (0.85,1.0,0.2)]),
            life=0.9 + random.random()*0.4,
            born=now,
        ))

def update_and_draw_particles(t: float):
    alive = []
    for p in DUEL.particles:
        age = t - p.born
        if age >= p.life: continue
        # integra
        p.x += p.vx * 0.016
        p.y += p.vy * 0.016
        p.z += p.vz * 0.016
        p.vy -= 1.6 * 0.016
        a = 1.0 - age / p.life
        glColor4f(*p.color, a)
        glPushMatrix()
        glTranslatef(p.x, p.y, p.z)
        glScalef(p.size, p.size, p.size)
        draw_unit_cube()
        glPopMatrix()
        alive.append(p)
    DUEL.particles = alive

def draw_unit_cube():
    glBegin(GL_QUADS)
    # 6 faces (sem texturas)
    v = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
         (-1,-1, 1),(1,-1, 1),(1,1, 1),(-1,1, 1)]
    faces = [(0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,3,7,4)]
    for f in faces:
        for i in f:
            glVertex3f(*v[i])
    glEnd()

# --------------------------------------------------------------------------------------
# HUD 2D — barras de LP, painéis holo, log
# --------------------------------------------------------------------------------------
def hud_quad(x, y, w, h, color, alpha=1.0):
    glDisable(GL_TEXTURE_2D)
    glColor4f(*color, alpha)
    glBegin(GL_QUADS)
    glVertex2f(x, y); glVertex2f(x+w, y)
    glVertex2f(x+w, y+h); glVertex2f(x, y+h)
    glEnd()

def hud_outline(x, y, w, h, color, alpha=1.0, lw=1.0):
    glDisable(GL_TEXTURE_2D)
    glColor4f(*color, alpha)
    glLineWidth(lw)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x, y); glVertex2f(x+w, y)
    glVertex2f(x+w, y+h); glVertex2f(x, y+h)
    glEnd()

def draw_core_hero(x, y, name, lp, max_lp, side):
    pct = max(0.0, lp / max_lp)
    color = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
    critical = pct < 0.3
    bar_color = (1.0, 0.2, 0.2) if critical else color

    hud_quad(x, y, 280, 64, (0.05, 0.05, 0.12), 0.75)
    hud_outline(x, y, 280, 64, color, 0.9, 2.0)

    draw_text(x+8, y+44, f"CORE // {side.upper()}", 0.9, (0.7, 0.75, 0.9))
    draw_text(x+8, y+28, name, 1.2, color)
    draw_text(x+170, y+44, f"{lp}/{max_lp} LP", 1.0,
              (1, 0.3, 0.3) if critical else color)

    hud_quad(x+8, y+8, 264, 8, (0.12, 0.12, 0.2), 1.0)
    hud_quad(x+8, y+8, int(264*pct), 8, bar_color, 1.0)
    hud_outline(x+8, y+8, 264, 8, color, 0.6)

def draw_hud(width, height):
    # entra em modo 2D
    glMatrixMode(GL_PROJECTION)
    glPushMatrix(); glLoadIdentity()
    glOrtho(0, width, 0, height, -1, 1)   # origem inferior-esquerda
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix(); glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    # cabeçalho
    draw_text(20, height-24, "CYBER * GRIMOIRE", 1.0, (0.0, 0.95, 1.0))
    draw_text(20, height-44, "DUEL // 2077", 1.6, (0.95, 0.3, 0.85))

    # cores
    draw_core_hero(20, height-130, "RUNNER",   DUEL.player_lp, 4000, "player")
    draw_core_hero(width-300, height-130, "ICE.ROOT", DUEL.enemy_lp, 4000, "enemy")

    # painel lateral
    px, py, pw, ph = width-300, 20, 280, height-170
    hud_quad(px, py, pw, ph, (0.04, 0.04, 0.1), 0.75)
    hud_outline(px, py, pw, ph, (0.0, 0.95, 1.0), 0.8, 1.5)
    draw_text(px+10, py+ph-22, "// LORE.LOG", 0.9, (0.0, 0.95, 1.0))
    lore = [
        "Em 2077 duelos deixaram de ser",
        "papel. Discos de pulso projetam",
        "guerreiros holograficos. Descarregue",
        "o virus no Core inimigo ate sua",
        "integridade chegar a zero.",
    ]
    for i, ln in enumerate(lore):
        draw_text(px+10, py+ph-44 - i*16, ln, 0.85, (0.75, 0.78, 0.9))

    draw_text(px+10, py+ph-180, "// SYS.LOG", 0.9, (0.95, 0.3, 0.85))
    for i, ln in enumerate(DUEL.log):
        draw_text(px+10, py+ph-202 - i*16, ln[:34], 0.8,
                  (0.85, 0.9, 1.0, ) if i == 0 else (0.6, 0.65, 0.8))

    draw_text(px+10, py+90, "// CONTROLS", 0.9, (0.0, 0.95, 1.0))
    ctrls = [
        "1..5  atacar zona inimiga",
        "Q W E R T  toggle ATK/DEF aliada",
        "SPACE  reset duel",
        "ESC  sair",
        "Mouse drag  orbitar camera",
    ]
    for i, ln in enumerate(ctrls):
        draw_text(px+10, py+72 - i*16, ln, 0.8, (0.7, 0.75, 0.9))

    glEnable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION); glPopMatrix()
    glMatrixMode(GL_MODELVIEW); glPopMatrix()

# --------------------------------------------------------------------------------------
# Interação
# --------------------------------------------------------------------------------------
def attack_enemy(idx: int):
    if not (0 <= idx < 5): return
    s = DUEL.enemy[idx]
    dmg = 400 + random.randint(0, 600)
    DUEL.enemy_lp = max(0, DUEL.enemy_lp - dmg)
    s.glitch_until = time.time() + 0.6
    spawn_particles((idx-2)*1.7, CARD_H/2, -2.0)
    push_log(f"[ATK] -{dmg} LP no Core ICE.ROOT")

def toggle_player(idx: int):
    if not (0 <= idx < 5): return
    s = DUEL.player[idx]
    if s.card is None: return
    s.position = "DEF" if s.position == "ATK" else "ATK"
    push_log(f"[PLAYER] Zona {idx+1} -> {s.position}")

def reset_duel():
    global DUEL
    DUEL = initial_state()
    push_log("[SYS] Duelo reiniciado. 4000 LP restaurados.")

# Câmera (orbital simples)
CAM = {"yaw": 0.0, "pitch": 22.0, "dist": 9.0,
       "drag": False, "lx": 0.0, "ly": 0.0}

def on_key(window, key, sc, action, mods):
    if action != glfw.PRESS: return
    if key == glfw.KEY_ESCAPE:
        glfw.set_window_should_close(window, True); return
    if key == glfw.KEY_SPACE:
        reset_duel(); return
    digit = {glfw.KEY_1:0, glfw.KEY_2:1, glfw.KEY_3:2, glfw.KEY_4:3, glfw.KEY_5:4}
    if key in digit:
        attack_enemy(digit[key]); return
    qwert = {glfw.KEY_Q:0, glfw.KEY_W:1, glfw.KEY_E:2, glfw.KEY_R:3, glfw.KEY_T:4}
    if key in qwert:
        toggle_player(qwert[key])

def on_mouse_btn(window, button, action, mods):
    if button != glfw.MOUSE_BUTTON_LEFT: return
    if action == glfw.PRESS:
        CAM["drag"] = True
        CAM["lx"], CAM["ly"] = glfw.get_cursor_pos(window)
    else:
        CAM["drag"] = False

def on_cursor(window, x, y):
    if not CAM["drag"]: return
    dx = x - CAM["lx"]; dy = y - CAM["ly"]
    CAM["lx"], CAM["ly"] = x, y
    CAM["yaw"]   += dx * 0.3
    CAM["pitch"]  = max(5.0, min(70.0, CAM["pitch"] + dy * 0.2))

# --------------------------------------------------------------------------------------
# Setup matricial (substitui gluPerspective/gluLookAt p/ não exigir GLU)
# --------------------------------------------------------------------------------------
def perspective(fovy, aspect, zn, zf):
    f = 1.0 / math.tan(math.radians(fovy)/2)
    m = np.zeros((4,4), dtype=np.float32)
    m[0,0] = f/aspect; m[1,1] = f
    m[2,2] = (zf+zn)/(zn-zf); m[2,3] = (2*zf*zn)/(zn-zf)
    m[3,2] = -1
    glMultMatrixf(m.T.flatten())

def look_at(ex,ey,ez, cx,cy,cz, ux,uy,uz):
    f = np.array([cx-ex, cy-ey, cz-ez], dtype=np.float32); f /= np.linalg.norm(f)
    u = np.array([ux,uy,uz], dtype=np.float32); u /= np.linalg.norm(u)
    s = np.cross(f, u); s /= np.linalg.norm(s)
    u2 = np.cross(s, f)
    m = np.identity(4, dtype=np.float32)
    m[0,:3] = s; m[1,:3] = u2; m[2,:3] = -f
    glMultMatrixf(m.T.flatten())
    glTranslatef(-ex, -ey, -ez)

# --------------------------------------------------------------------------------------
# Loop principal
# --------------------------------------------------------------------------------------
def main():
    if not glfw.init():
        sys.exit("GLFW init failed")
    glfw.window_hint(glfw.SAMPLES, 4)
    win = glfw.create_window(1280, 800, "Cyber-Grimoire — Duel 2077", None, None)
    if not win:
        glfw.terminate(); sys.exit("Window create failed")
    glfw.make_context_current(win)
    glfw.swap_interval(1)
    glfw.set_key_callback(win, on_key)
    glfw.set_mouse_button_callback(win, on_mouse_btn)
    glfw.set_cursor_pos_callback(win, on_cursor)

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_MULTISAMPLE)

    build_font_atlas()

    t0 = time.time()
    while not glfw.window_should_close(win):
        t = time.time() - t0
        w, h = glfw.get_framebuffer_size(win)
        glViewport(0, 0, w, h)
        glClearColor(0.04, 0.03, 0.08, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # 3D
        glMatrixMode(GL_PROJECTION); glLoadIdentity()
        perspective(45.0, w/max(1,h), 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW); glLoadIdentity()
        # câmera orbital
        yaw = math.radians(CAM["yaw"])
        pit = math.radians(CAM["pitch"])
        d = CAM["dist"]
        ex = math.sin(yaw) * math.cos(pit) * d
        ey = math.sin(pit) * d + 1.0
        ez = math.cos(yaw) * math.cos(pit) * d
        look_at(ex, ey, ez, 0, 0.6, 0, 0, 1, 0)

        draw_floor()
        draw_cards_scene(t)
        update_and_draw_particles(t)

        # HUD
        draw_hud(w, h)

        glfw.swap_buffers(win)
        glfw.poll_events()

    glfw.terminate()

if __name__ == "__main__":
    main()
