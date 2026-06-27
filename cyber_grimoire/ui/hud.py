import os
import time
import unicodedata
import glm
from OpenGL.GL import *

from core.shader import Shader
from core.mesh import QuadBatch
from core.texture import Texture

# Grid do Atlas de Fonte (Não alterar) — esses valores descrevem como as letras
# estão organizadas dentro do font_atlas.png (16 colunas × 6 linhas, cada célula
# 10×16 px). Mudar aqui sem refazer a imagem quebra o recorte das letras.
FONT_COLS = 16
FONT_ROWS = 6
FONT_CW   = 10
FONT_CH   = 16

# Atlas de fonte pré-gerado (carregado como textura; o texto é desenhado pela OpenGL).
FONT_ATLAS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "assets", "font_atlas.png")


def _ascii(text: str) -> str:
    """Remove acentos (o atlas de fonte só tem ASCII), ex: 'Lâmina' -> 'Lamina'."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


class HUD:
    """Interface 2D por cima da cena 3D: títulos, barras dos heróis, log, painéis
    e os avisos de vez/vitória.

    Tudo é desenhado com retângulos (QuadBatch) e projeção ortográfica. O texto
    NÃO usa biblioteca de fonte em runtime: a gente tem uma imagem (atlas) com
    todas as letras lado a lado, e pra cada caractere recorta o pedacinho certo
    da imagem via coordenadas de textura. Usamos dois batches separados pra
    mandar tudo em apenas 2 draw calls (sólidos + texto)."""

    def __init__(self, hud_shader: Shader):
        self._shader      = hud_shader
        self._solid_batch = QuadBatch()   # retângulos de cor sólida (caixas, barras)
        self._text_batch  = QuadBatch()   # retângulos com pedaços do atlas (letras)
        # Carrega o atlas pré-gerado (sem mipmap p/ texto nítido 1:1)
        self._font        = Texture(FONT_ATLAS_PATH, mipmap=False)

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
        # Desenha uma string letra por letra. Pra cada caractere a gente cria um
        # retângulo e calcula em qual célula do atlas aquela letra está.
        cw = FONT_CW * scale   # largura de cada letra na tela
        ch = FONT_CH * scale   # altura de cada letra na tela
        for i, c in enumerate(text):
            code = ord(c) - 32   # o atlas começa no caractere 32 (espaço)
            if not (0 <= code < 96):
                continue         # fora da faixa que existe no atlas: ignora

            # Converte o índice da letra em coordenadas de textura (0..1) que
            # recortam só a célula dela no atlas. % FONT_COLS = coluna,
            # // FONT_COLS = linha. (V é invertido porque a textura veio flipada.)
            u0 = (code % FONT_COLS) / FONT_COLS
            du = 1.0 / FONT_COLS
            dv = 1.0 / FONT_ROWS

            v1 = 1.0 - ((code // FONT_COLS) / FONT_ROWS)
            v0 = v1 - dv

            # Adiciona o retângulo da letra deslocado em x (uma do lado da outra).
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

    def _core_hero(self, x, y, name, count, max_count, side):
        pct   = max(0.0, count / max_count)
        color = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.2, 0.7)
        bar_c = (1.0, 0.2, 0.2) if pct < 0.3 else color

        self._solid(x,     y,     280, 64, (0.04, 0.04, 0.1), 0.8)
        self._solid(x,     y+62,  280,  2, color, 0.9)
        self._solid(x,     y,       2, 64, color, 0.9)
        self._solid(x+278, y,       2, 64, color, 0.9)

        self.draw_text(x + 12, y + 44, f"> {side.upper()}", 0.85, (0.5, 0.6, 0.75))
        self.draw_text_shadow(x + 12, y + 22, name.upper(), 1.3, color)

        n_col = (1.0, 0.2, 0.2) if pct < 0.3 else (0.9, 0.95, 1.0)
        self.draw_text(x + 150, y + 44, f"{count}/{max_count} CARTAS", 1.0, n_col)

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
        self.draw_text(padding_x, y + 148, "// CONTROLS", 1.0, (0.0, 0.95, 1.0))
        ctrls = [
            "CLIQUE ESQ  SUA CARTA / O ALVO",
            "CLIQUE DIR ou D  DEFENDER",
            "P PASSA   I INFO   SPACE RESET",
            "ESC SAIR   CAMERA GIRA SOZINHA",
            "VENCE QUEM ZERAR AS CARTAS",
        ]
        for i, ln in enumerate(ctrls):
            self.draw_text(padding_x, y + 124 - i * 18, ln, 0.8, (0.6, 0.68, 0.75))

    def _card_info_panel(self, x, y, w, h, slot):
        card = slot.card
        accent = (0.0, 0.95, 1.0)
        self._solid(x, y, w, h, (0.03, 0.03, 0.08), 0.85)
        for dx, dy, bw, bh in [(0,0,w,2),(0,h-2,w,2),(0,0,2,h),(w-2,0,2,h)]:
            self._solid(x+dx, y+dy, bw, bh, accent, 0.8)

        px = x + 16
        max_text_w = w - 32

        # Cabeçalho
        self.draw_text(px, y + h - 28, "// CARD.INFO", 1.0, accent)
        self.draw_text_shadow(px, y + h - 56, _ascii(card.name).upper(), 1.3, (0.9, 0.95, 1.0))
        self.draw_text(px, y + h - 76, f"{card.code}  /  {_ascii(card.ctype).upper()}", 0.8, (0.55, 0.62, 0.72))

        # Atributos ATK / DEF
        self.draw_text(px, y + h - 112, "ATK", 0.9, (0.55, 0.62, 0.72))
        self.draw_text_shadow(px + 44, y + h - 116, str(card.atk), 1.4, (1.0, 0.55, 0.3))
        self.draw_text(px, y + h - 140, "DEF", 0.9, (0.55, 0.62, 0.72))
        self.draw_text_shadow(px + 44, y + h - 144, str(card.dfn), 1.4, (0.4, 0.7, 1.0))

        # Posição atual (ATK/DEF)
        pos_col = (0.0, 0.95, 1.0) if slot.position == "ATK" else (0.95, 0.7, 0.2)
        self.draw_text(px, y + h - 168, f"POSICAO: {slot.position}", 0.85, pos_col)

        # Lore / flavor
        self.draw_text(px, y + h - 204, "// LORE", 1.0, (0.95, 0.2, 0.7))
        lore_lines = self._wrap_text(_ascii(card.flavor).upper(), max_text_w, scale=0.85)
        y_off = y + h - 226
        for ln in lore_lines:
            self.draw_text(px, y_off, ln, 0.85, (0.65, 0.72, 0.8))
            y_off -= 18

    def _turn_banner(self, duel, width, height):
        if duel.game_over:
            return
        is_p1 = duel.turn == "player"
        color = (0.0, 0.95, 1.0) if is_p1 else (0.95, 0.2, 0.7)

        # Prompt do passo da seleção (persistente, topo-centro)
        if duel.selected is None:
            prompt = "CLIQUE NA SUA CARTA"
        else:
            prompt = "CLIQUE NA CARTA INIMIGA A ATACAR"
        pw = len(prompt) * FONT_CW
        self.draw_text((width - pw) / 2, height - 40, prompt, 1.0, (0.8, 0.86, 0.95))

        # Aviso central "VEZ DO JOGADOR X" — aparece na troca de vez e some (~2s)
        elapsed = time.time() - duel.turn_changed_at
        if elapsed < 2.0:
            alpha = 1.0 if elapsed < 1.4 else max(0.0, (2.0 - elapsed) / 0.6)
            label = "VEZ DO JOGADOR 1" if is_p1 else "VEZ DO JOGADOR 2"
            cw = FONT_CW * 3.0
            tx = (width - len(label) * cw) / 2
            ty = height / 2 + 30
            self._solid(0, ty - 16, width, 72, (0.02, 0.02, 0.06), 0.5 * alpha)
            self.draw_text_shadow(tx, ty, label, 3.0, color, alpha)

    def _victory_overlay(self, duel, width, height):
        if duel.winner == "draw":
            title, color = "EMPATE", (0.85, 0.85, 0.4)
        else:
            name = "RUNNER (P1)" if duel.winner == "player" else "ICE.ROOT (P2)"
            color = (0.0, 0.95, 1.0) if duel.winner == "player" else (0.95, 0.2, 0.7)
            title = f"{name} VENCEU"
        # Faixa central translúcida cobrindo a largura
        self._solid(0, height / 2 - 70, width, 140, (0.02, 0.02, 0.06), 0.82)
        self._solid(0, height / 2 + 68, width, 3, color, 0.9)
        self._solid(0, height / 2 - 70, width, 3, color, 0.9)

        cw = FONT_CW * 2.6
        tx = (width - len(title) * cw) / 2
        self.draw_text_shadow(tx, height / 2 + 6, title, 2.6, color)

        sub = "SPACE PARA REINICIAR  //  ESC PARA SAIR"
        scw = FONT_CW * 1.0
        sx = (width - len(sub) * scw) / 2
        self.draw_text(sx, height / 2 - 40, sub, 1.0, (0.8, 0.86, 0.95))

    # ------------------------------------------------------------------
    # Render completo
    # ------------------------------------------------------------------

    def render(self, duel, width: int, height: int, show_info: bool = False):
        # Desliga o teste de profundidade: o HUD é 2D e fica SEMPRE por cima da
        # cena 3D. Liga o blend pra respeitar a transparência (alpha).
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        # Projeção ortográfica: mapeia direto pixels da tela (0..largura,
        # 0..altura), sem perspectiva. Origem no canto inferior esquerdo.
        proj = glm.ortho(0.0, float(width), 0.0, float(height), -1.0, 1.0)
        self._shader.use()
        self._shader.set_mat4("projMatrix", proj)

        self._solid_batch.begin()
        self._text_batch.begin()

        self.draw_text_shadow(24, height - 36, "CYBER // GRIMOIRE", 1.3, (0.0, 0.95, 1.0))
        self.draw_text_shadow(24, height - 64, "DUEL // 2077", 1.8, (0.95, 0.2, 0.7))

        p_cards = sum(1 for s in duel.player if s.card is not None)
        e_cards = sum(1 for s in duel.enemy if s.card is not None)
        self._core_hero(24,            height - 146, "RUNNER",   p_cards, 5, "player")
        self._core_hero(width - 304,    height - 146, "ICE.ROOT", e_cards, 5, "enemy")

        # Painel lateral: escondido por padrão; aparece ao segurar/alternar [I].
        # Com uma carta selecionada, mostra a lore/atributos dela.
        px, py, pw, ph = width - 304, 24, 280, height - 190
        if show_info:
            sel = duel.selected_slot()
            if sel is not None and sel.card is not None:
                self._card_info_panel(px, py, pw, ph, sel)
            else:
                self._side_panel(px, py, pw, ph, duel)
        else:
            hint = "[I] INFO"
            self.draw_text(width - len(hint) * FONT_CW - 24, 28, hint, 1.0, (0.4, 0.5, 0.6))

        self._turn_banner(duel, width, height)
        if duel.game_over:
            self._victory_overlay(duel, width, height)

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