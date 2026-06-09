import numpy as np
from PIL import Image, ImageDraw, ImageFont
from OpenGL.GL import *

from core.shader import Shader
from core.mesh import QuadBatch
from core.texture import Texture
from core.camera import ortho

# Grid do Atlas de Fonte (Não alterar)
FONT_COLS = 16
FONT_ROWS = 6
FONT_CW   = 10
FONT_CH   = 16


def _build_font_atlas() -> Texture:
    # Criamos o mapa de textura
    img = Image.new("RGBA", (FONT_COLS * FONT_CW, FONT_ROWS * FONT_CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # AJUSTE CRÍTICO: Usando Consolas Bold (Negrito) com tamanho 16 para preencher o bloco de 10x16 perfeitamente
    try:
        font = ImageFont.truetype("consolab.ttf", 16) # 'consolab' é a Consolas em Negrito nativa do Windows
    except Exception:
        try:
            font = ImageFont.truetype("courbd.ttf", 14) # Alternativa: Courier New Bold
        except Exception:
            font = ImageFont.load_default()
        
    for i in range(96):
        char = chr(32 + i)
        x = (i % FONT_COLS) * FONT_CW
        y = (i // FONT_COLS) * FONT_CH
        # Desenha a letra centralizada sem deixar espaços vazios nas laterais
        draw.text((x, y - 1), char, fill=(255, 255, 255, 255), font=font)
        
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    return Texture.from_raw(np.array(img, dtype=np.uint8), img.width, img.height)


class HUD:
    def __init__(self, hud_shader: Shader):
        self._shader      = hud_shader
        self._solid_batch = QuadBatch()
        self._text_batch  = QuadBatch()
        self._font        = _build_font_atlas()

    # ------------------------------------------------------------------
    # Primitivos
    # ------------------------------------------------------------------

    def _solid(self, x, y, w, h, color, alpha=1.0):
        self._solid_batch.add(x, y, w, h, *color, alpha)

    def _text_quad(self, x, y, w, h, color, alpha, u0, v0, u1, v1):
        self._text_batch.add(x, y, w, h, *color, alpha, u0, v0, u1, v1)

    # ------------------------------------------------------------------
    # Texto e Sistemas de Quebra Automática
    # ------------------------------------------------------------------

    def draw_text(self, x: float, y: float, text: str,
                  scale: float = 1.0, color=(0.85, 0.95, 1.0), alpha=1.0):
        cw = FONT_CW * scale
        ch = FONT_CH * scale
        for i, c in enumerate(text):
            code = ord(c) - 32
            if not (0 <= code < 96):
                continue
                
            u0 = (code % FONT_COLS) / FONT_COLS
            du = 1.0 / FONT_COLS
            dv = 1.0 / FONT_ROWS
            
            v1 = 1.0 - ((code // FONT_COLS) / FONT_ROWS)
            v0 = v1 - dv

            self._text_quad(x + i * cw, y, cw, ch, color, alpha,
                            u0, v0, u0 + du, v1)

    def draw_text_shadow(self, x: float, y: float, text: str, scale: float = 1.0, color=(0.85, 0.95, 1.0), alpha=1.0):
        self.draw_text(x + 1, y - 1, text, scale, (0.02, 0.02, 0.05), alpha * 0.7)
        self.draw_text(x, y, text, scale, color, alpha)

    def _wrap_text(self, text: str, max_width: float, scale: float) -> list:
        words = text.split(' ')
        lines = []
        current_line = ""
        char_w = FONT_CW * scale

        for word in words:
            test_line = word if not current_line else f"{current_line} {word}"
            if len(test_line) * char_w <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        return lines

    # ------------------------------------------------------------------
    # Componentes
    # ------------------------------------------------------------------

    def _core_hero(self, x, y, name, lp, max_lp, side):
        pct   = max(0.0, lp / max_lp)
        color = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.2, 0.7)
        bar_c = (1.0, 0.2, 0.2) if pct < 0.3 else color

        self._solid(x,     y,     280, 64, (0.04, 0.04, 0.1), 0.8)
        self._solid(x,     y+62,  280,  2, color, 0.9)
        self._solid(x,     y,       2, 64, color, 0.9)
        self._solid(x+278, y,       2, 64, color, 0.9)

        self.draw_text(x + 12, y + 44, f"> {side.upper()}", 0.85, (0.5, 0.6, 0.75))
        self.draw_text_shadow(x + 12, y + 22, name.upper(), 1.3, color)
        
        lp_col = (1.0, 0.2, 0.2) if pct < 0.3 else (0.9, 0.95, 1.0)
        self.draw_text(x + 155, y + 44, f"{lp}/{max_lp} LP", 1.0, lp_col)

        self._solid(x + 12, y + 8, 256, 8, (0.1, 0.1, 0.18), 1.0)
        self._solid(x + 12, y + 8, int(256 * pct), 8, bar_c, 1.0)

    def _side_panel(self, x, y, w, h, duel):
        self._solid(x, y, w, h, (0.03, 0.03, 0.08), 0.8)
        for dx, dy, bw, bh in [(0,0,w,2),(0,h-2,w,2),(0,0,2,h),(w-2,0,2,h)]:
            self._solid(x+dx, y+dy, bw, bh, (0.0, 0.95, 1.0), 0.8)

        padding_x = x + 16
        max_text_w = w - 32 

        # --- LORE.LOG ---
        self.draw_text(padding_x, y + h - 28, "// LORE.LOG", 1.0, (0.0, 0.95, 1.0))
        raw_lore = "EM 2077 DUELOS DEIXARAM DE SER PAPEL. DISCOS DE PULSO PROJETAM GUERREIROS HOLOGRAFICOS. DESCARREGUE O VIRUS NO CORE INIMIGO ATE SUA INTEGRIDADE CHEGAR A ZERO."
        
        lore_lines = self._wrap_text(raw_lore, max_text_w, scale=0.85)
        
        y_offset = y + h - 50
        for ln in lore_lines:
            self.draw_text(padding_x, y_offset, ln, 0.85, (0.65, 0.72, 0.8))
            y_offset -= 18

        # --- SYS.LOG ---
        y_offset -= 16
        self.draw_text(padding_x, y_offset, "// SYS.LOG", 1.0, (0.95, 0.2, 0.7))
        y_offset -= 20
        
        for i, raw_log in enumerate(duel.log):
            c = (0.9, 0.95, 1.0) if i == 0 else (0.5, 0.55, 0.65)
            log_lines = self._wrap_text(raw_log.upper(), max_text_w, scale=0.8)
            for ln in log_lines:
                self.draw_text(padding_x, y_offset, ln, 0.8, c)
                y_offset -= 18

        # --- CONTROLS ---
        self.draw_text(padding_x, y + 130, "// CONTROLS", 1.0, (0.0, 0.95, 1.0))
        ctrls = [
            "1..5        ATACAR ZONA INIMIGA",
            "Q W E R T   TOGGLE ATK/DEF",
            "SPACE       RESET DUEL",
            "ESC         SAIR",
            "MOUSE DRAG  ORBITAR CAMERA",
        ]
        for i, ln in enumerate(ctrls):
            self.draw_text(padding_x, y + 106 - i * 18, ln, 0.8, (0.6, 0.68, 0.75))

    # ------------------------------------------------------------------
    # Render completo
    # ------------------------------------------------------------------

    def render(self, duel, width: int, height: int):
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        proj = ortho(0, width, 0, height)
        self._shader.use()
        self._shader.set_mat4("uProj", proj)

        self._solid_batch.begin()
        self._text_batch.begin()

        self.draw_text_shadow(24, height - 36, "CYBER // GRIMOIRE", 1.3, (0.0, 0.95, 1.0))
        self.draw_text_shadow(24, height - 64, "DUEL // 2077", 1.8, (0.95, 0.2, 0.7))

        self._core_hero(24,            height - 146, "RUNNER",   duel.player_lp, 4000, "player")
        self._core_hero(width - 304,    height - 146, "ICE.ROOT", duel.enemy_lp,  4000, "enemy")

        px, py, pw, ph = width - 304, 24, 280, height - 190
        self._side_panel(px, py, pw, ph, duel)
        
        # Draw call 1: Sólidos
        self._shader.set_int("uUseTexture", 0)
        self._solid_batch.flush()

        # Draw call 2: Texto
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self._font.id)
        self._shader.set_int("uTexture", 0)
        self._shader.set_int("uUseTexture", 1)
        self._text_batch.flush()

        glEnable(GL_DEPTH_TEST)