import numpy as np
from PIL import Image, ImageDraw, ImageFont
from OpenGL.GL import *

from core.shader import Shader
from core.mesh import QuadBatch
from core.texture import Texture
from core.camera import ortho


FONT_COLS = 16
FONT_ROWS = 6
FONT_CW   = 10
FONT_CH   = 16


def _build_font_atlas() -> Texture:
    img = Image.new("RGBA", (FONT_CW * FONT_COLS, FONT_CH * FONT_ROWS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
    for i in range(96):
        char = chr(32 + i)
        x = (i % FONT_COLS) * FONT_CW
        y = (i // FONT_COLS) * FONT_CH
        draw.text((x, y - 1), char, fill=(255, 255, 255, 255), font=font)
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    return Texture.from_raw(np.array(img, dtype=np.uint8), img.width, img.height)


class HUD:
    def __init__(self, hud_shader: Shader):
        self._shader     = hud_shader
        self._solid_batch = QuadBatch()
        self._text_batch  = QuadBatch()
        self._font        = _build_font_atlas()

    # ------------------------------------------------------------------
    # Primitivos (acumulam no batch, não desenham imediatamente)
    # ------------------------------------------------------------------

    def _solid(self, x, y, w, h, color, alpha=1.0):
        self._solid_batch.add(x, y, w, h, *color, alpha)

    def _text_quad(self, x, y, w, h, color, alpha, u0, v0, u1, v1):
        self._text_batch.add(x, y, w, h, *color, alpha, u0, v0, u1, v1)

    # ------------------------------------------------------------------
    # Texto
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
            v0 = (code // FONT_COLS) / FONT_ROWS
            du = 1.0 / FONT_COLS
            dv = 1.0 / FONT_ROWS
            self._text_quad(x + i * cw, y, cw, ch, color, alpha,
                            u0, v0, u0 + du, v0 + dv)

    # ------------------------------------------------------------------
    # Componentes
    # ------------------------------------------------------------------

    def _core_hero(self, x, y, name, lp, max_lp, side):
        pct   = max(0.0, lp / max_lp)
        color = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
        bar_c = (1.0, 0.2, 0.2) if pct < 0.3 else color

        self._solid(x,     y,     280, 64, (0.05, 0.05, 0.12), 0.75)
        self._solid(x,     y,     280,  2, color, 0.9)
        self._solid(x,     y+62,  280,  2, color, 0.9)
        self._solid(x,     y,       2, 64, color, 0.9)
        self._solid(x+278, y,       2, 64, color, 0.9)

        self.draw_text(x+8,   y+44, f"CORE // {side.upper()}", 0.9, (0.7, 0.75, 0.9))
        self.draw_text(x+8,   y+28, name, 1.2, color)
        lp_col = (1, 0.3, 0.3) if pct < 0.3 else color
        self.draw_text(x+170, y+44, f"{lp}/{max_lp} LP", 1.0, lp_col)

        self._solid(x+8, y+8, 264,           8, (0.12, 0.12, 0.2), 1.0)
        self._solid(x+8, y+8, int(264*pct),  8, bar_c, 1.0)

    def _side_panel(self, x, y, w, h, duel):
        self._solid(x, y, w, h, (0.04, 0.04, 0.1), 0.75)
        for dx, dy, bw, bh in [(0,0,w,2),(0,h-2,w,2),(0,0,2,h),(w-2,0,2,h)]:
            self._solid(x+dx, y+dy, bw, bh, (0.0, 0.95, 1.0), 0.8)

        self.draw_text(x+10, y+h-22,  "// LORE.LOG", 0.9, (0.0, 0.95, 1.0))
        lore = [
            "Em 2077 duelos deixaram de ser",
            "papel. Discos de pulso projetam",
            "guerreiros holograficos. Descarregue",
            "o virus no Core inimigo ate sua",
            "integridade chegar a zero.",
        ]
        for i, ln in enumerate(lore):
            self.draw_text(x+10, y+h-44-i*16, ln, 0.85, (0.75, 0.78, 0.9))

        self.draw_text(x+10, y+h-180, "// SYS.LOG", 0.9, (0.95, 0.3, 0.85))
        for i, ln in enumerate(duel.log):
            c = (0.85, 0.9, 1.0) if i == 0 else (0.6, 0.65, 0.8)
            self.draw_text(x+10, y+h-202-i*16, ln[:34], 0.8, c)

        self.draw_text(x+10, y+90, "// CONTROLS", 0.9, (0.0, 0.95, 1.0))
        ctrls = [
            "1..5  atacar zona inimiga",
            "Q W E R T  toggle ATK/DEF",
            "SPACE  reset duel",
            "ESC  sair",
            "Mouse drag  orbitar camera",
        ]
        for i, ln in enumerate(ctrls):
            self.draw_text(x+10, y+72-i*16, ln, 0.8, (0.7, 0.75, 0.9))

    # ------------------------------------------------------------------
    # Render completo — 2 draw calls totais
    # ------------------------------------------------------------------

    def render(self, duel, width: int, height: int):
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        proj = ortho(0, width, 0, height)
        self._shader.use()
        self._shader.set_mat4("uProj", proj)

        # Acumula todos os elementos nos batches
        self._solid_batch.begin()
        self._text_batch.begin()

        self.draw_text(20, height-24, "CYBER * GRIMOIRE", 1.0, (0.0, 0.95, 1.0))
        self.draw_text(20, height-44, "DUEL // 2077",     1.6, (0.95, 0.3, 0.85))

        self._core_hero(20,        height-130, "RUNNER",   duel.player_lp, 4000, "player")
        self._core_hero(width-300, height-130, "ICE.ROOT", duel.enemy_lp,  4000, "enemy")

        px, py, pw, ph = width-300, 20, 280, height-170
        self._side_panel(px, py, pw, ph, duel)

        # Draw call 1: quads sólidos
        self._shader.set_int("uUseTexture", 0)
        self._solid_batch.flush()

        # Draw call 2: texto (font atlas)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self._font.id)
        self._shader.set_int("uTexture", 0)
        self._shader.set_int("uUseTexture", 1)
        self._text_batch.flush()

        glEnable(GL_DEPTH_TEST)
