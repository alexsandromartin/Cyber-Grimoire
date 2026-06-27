"""
renderer.py — desenha a cena 3D (chão, heróis/Cores, cartas, projéteis, partículas).

Aqui ficam duas coisas:
  1) Os "geradores de geometria" (_card_box_verts, _cube_verts, _octahedron_verts...):
     a gente monta os vértices na mão, em vez de carregar um modelo pronto. Isso
     atende o critério de "fazer uso de primitivas e cores manualmente".
  2) A classe Renderer: a cada frame ela ativa os shaders certos, manda as
     matrizes/luz e desenha cada grupo de objetos.
"""
import math
import os
import random

import glm
import numpy as np
from OpenGL.GL import *

from .shader import Shader
from .mesh import Mesh
from .texture import Texture

CARD_W = 1.3
CARD_H = 1.82
CARD_D = 0.08   # espessura da carta (vira uma caixa 3D)

# Posição dos Cores (heróis) — DEVE bater com game/duel.py
CORE_Y = 1.1
PLAYER_CORE = (0.0, CORE_Y,  4.5)
ENEMY_CORE  = (0.0, CORE_Y, -4.5)

SHADER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shaders")


def _shader(name: str) -> Shader:
    # Atalho: monta um Shader a partir do nome (ex: "card" -> card.vert/frag.glsl).
    return Shader(
        os.path.join(SHADER_DIR, f"{name}.vert.glsl"),
        os.path.join(SHADER_DIR, f"{name}.frag.glsl"),
    )


# ---------------------------------------------------------------------------
# Geradores de geometria (vértices criados na mão, sem modelo externo)
# Cada função devolve um array "plano" de floats que o Mesh manda pra GPU.
# A 'normal' é um vetor perpendicular à face, usado pela iluminação de Phong.
# Layout [3,3,2] = posição(x,y,z) + normal(x,y,z) + coord. de textura(u,v)
# Layout [3,3]   = posição + normal (objetos sem textura, só cor)
# ---------------------------------------------------------------------------

def _card_box_verts(w: float, h: float, d: float) -> np.ndarray:
    """Carta como caixa fina 3D: frente e verso com a textura cheia; laterais finas.
    Montamos as 6 faces; cada face são 2 triângulos (6 índices: 0,1,2, 0,2,3)."""
    hw, hh, hd = w / 2, h / 2, d / 2   # meias-medidas (caixa centrada na origem)
    full = [(0, 0), (1, 0), (1, 1), (0, 1)]
    edge = [(0, 0), (0, 0), (0, 0), (0, 0)]
    faces = [
        ((0, 0, 1),  [(-hw,-hh, hd), ( hw,-hh, hd), ( hw, hh, hd), (-hw, hh, hd)], full),  # frente
        ((0, 0,-1),  [( hw,-hh,-hd), (-hw,-hh,-hd), (-hw, hh,-hd), ( hw, hh,-hd)], full),  # verso
        ((-1,0, 0),  [(-hw,-hh,-hd), (-hw,-hh, hd), (-hw, hh, hd), (-hw, hh,-hd)], edge),  # esquerda
        ((1, 0, 0),  [( hw,-hh, hd), ( hw,-hh,-hd), ( hw, hh,-hd), ( hw, hh, hd)], edge),  # direita
        ((0, 1, 0),  [(-hw, hh, hd), ( hw, hh, hd), ( hw, hh,-hd), (-hw, hh,-hd)], edge),  # topo
        ((0,-1, 0),  [(-hw,-hh,-hd), ( hw,-hh,-hd), ( hw,-hh, hd), (-hw,-hh, hd)], edge),  # base
    ]
    out: list = []
    for n, c, uv in faces:               # n=normal da face, c=cantos, uv=texcoords
        for i in (0, 1, 2, 0, 2, 3):     # dois triângulos por face (quad)
            out.extend([*c[i], *n, *uv[i]])
    return np.array(out, dtype=np.float32)


def _floor_verts(s: float, tile: float = 1.0) -> np.ndarray:
    # Chão = um quadrado grande (2 triângulos) no plano Y=0, normal apontando
    # pra cima (0,1,0). As coords de textura vão de 0 a 'tile'.
    # coord. de textura de 0 a 'tile'. tile=1.0 -> imagem única no chão inteiro;
    # tile>1 repetiria a textura (precisa de GL_REPEAT).
    n = (0.0, 1.0, 0.0)
    return np.array([
        -s, 0, -s, *n, 0,    0,
         s, 0, -s, *n, tile, 0,
         s, 0,  s, *n, tile, tile,
        -s, 0, -s, *n, 0,    0,
         s, 0,  s, *n, tile, tile,
        -s, 0,  s, *n, 0,    tile,
    ], dtype=np.float32)


def _cube_verts() -> np.ndarray:
    """Cubo (-0.5..0.5) com uma normal por face. Usado nos heróis, projéteis e partículas."""
    faces = [
        ((0, 0, 1),  [(-0.5,-0.5, 0.5), ( 0.5,-0.5, 0.5), ( 0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)]),
        ((0, 0,-1),  [( 0.5,-0.5,-0.5), (-0.5,-0.5,-0.5), (-0.5, 0.5,-0.5), ( 0.5, 0.5,-0.5)]),
        ((-1,0, 0),  [(-0.5,-0.5,-0.5), (-0.5,-0.5, 0.5), (-0.5, 0.5, 0.5), (-0.5, 0.5,-0.5)]),
        ((1, 0, 0),  [( 0.5,-0.5, 0.5), ( 0.5,-0.5,-0.5), ( 0.5, 0.5,-0.5), ( 0.5, 0.5, 0.5)]),
        ((0, 1, 0),  [(-0.5, 0.5, 0.5), ( 0.5, 0.5, 0.5), ( 0.5, 0.5,-0.5), (-0.5, 0.5,-0.5)]),
        ((0,-1, 0),  [(-0.5,-0.5,-0.5), ( 0.5,-0.5,-0.5), ( 0.5,-0.5, 0.5), (-0.5,-0.5, 0.5)]),
    ]
    out: list = []
    for n, c in faces:
        for i in (0, 1, 2, 0, 2, 3):   # dois triângulos por face
            out.extend([*c[i], *n])
    return np.array(out, dtype=np.float32)


def _octahedron_verts(s: float) -> np.ndarray:
    """Octaedro (8 faces triangulares) centrado na origem, com uma normal por face.
    Layout [3,3] = posição + normal (igual ao cubo). Usado no Core (o "herói").

    Geometria: 1 ponto em cima, 1 embaixo e 4 pontos no "equador" (plano Y=0).
    Ligando cada par de pontos vizinhos do equador ao topo e à base, fecham as
    8 faces (parece um diamante)."""
    top = (0.0,  s, 0.0)
    bot = (0.0, -s, 0.0)
    eq  = [(s, 0.0, 0.0), (0.0, 0.0, s), (-s, 0.0, 0.0), (0.0, 0.0, -s)]

    faces = []
    for k in range(4):
        a, b = eq[k], eq[(k + 1) % 4]   # dois vizinhos do equador
        faces.append((top, b, a))   # 4 faces de cima (ligam ao topo)
        faces.append((bot, a, b))   # 4 faces de baixo (ordem invertida p/ a normal sair pra fora)

    out: list = []
    for v0, v1, v2 in faces:
        # Como não escrevemos a normal na mão, calculamos: ela é o produto
        # vetorial (cross) de dois lados do triângulo. O resultado é
        # perpendicular à face; depois normalizamos pra ter tamanho 1.
        ux, uy, uz = (v1[0]-v0[0], v1[1]-v0[1], v1[2]-v0[2])
        wx, wy, wz = (v2[0]-v0[0], v2[1]-v0[1], v2[2]-v0[2])
        nx, ny, nz = (uy*wz - uz*wy, uz*wx - ux*wz, ux*wy - uy*wx)   # normal = u × w
        ln = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
        n = (nx/ln, ny/ln, nz/ln)
        for v in (v0, v1, v2):
            out.extend([*v, *n])
    return np.array(out, dtype=np.float32)


class Renderer:
    """Guarda os shaders e as malhas (geometrias) e desenha a cena 3D.

    Os shaders e meshes são criados UMA vez no __init__ (carregar isso todo frame
    seria caríssimo). Depois, render_scene() é chamado a cada frame pra desenhar."""

    def __init__(self, arena_bg_path: str):
        # Um par de shaders pra cada tipo de objeto da cena.
        self._card_sh     = _shader("card")       # cartas (textura + Phong + scanline)
        self._floor_sh    = _shader("floor")      # chão (textura + Phong)
        self._particle_sh = _shader("particle")   # partículas (só cor, sem luz)
        self._phong_sh    = _shader("phong")      # cores sólidas com luz (heróis, projéteis)

        # Cada Mesh é a geometria já na GPU. O segundo argumento é o layout
        # (ver mesh.py): [3,3,2] = pos+normal+uv, [3,3] = pos+normal.
        self._card_mesh  = Mesh(_card_box_verts(CARD_W, CARD_H, CARD_D), [3, 3, 2])
        self._floor_mesh = Mesh(_floor_verts(18, tile=1.0), [3, 3, 2])   # imagem única (sem repetir)
        self._cube_mesh  = Mesh(_cube_verts(), [3, 3])
        self._core_mesh  = Mesh(_octahedron_verts(0.7), [3, 3])   # Core (octaedro)

        self._arena_tex = Texture(arena_bg_path)   # imagem única no chão (sem tiling)

        # Iluminação: uma única fonte de luz (atualizada a cada frame)
        self._view_pos = glm.vec3(0.0, 0.0, 9.0)
        self._light_pos = (0.0, 5.0, 0.0)
        self._light_color = (1.0, 1.0, 1.0)

    # ------------------------------------------------------------------
    # Iluminação (Phong) — a luz acompanha a câmera ("headlight"), então o
    # lado para onde o jogador está olhando fica sempre bem iluminado.
    # Antes a luz orbitava e, ao passar atrás das cartas, elas escureciam
    # (parecia que "piscavam"); agora isso não acontece mais.
    # ------------------------------------------------------------------

    def _update_light(self):
        vp = self._view_pos
        self._light_pos = (vp.x, vp.y + 2.0, vp.z)   # um pouco acima da câmera
        self._light_color = (1.0, 1.0, 1.0)

    def _apply_light(self, sh: Shader):
        sh.set_vec3("lightPos", self._light_pos)
        sh.set_vec3("lightColor", self._light_color)
        vp = self._view_pos
        sh.set_vec3("viewPos", (vp.x, vp.y, vp.z))
        sh.set_float("ambient", 0.45)   # luz ambiente maior: cartas nunca ficam escuras

    # ------------------------------------------------------------------
    # Cena 3D
    # ------------------------------------------------------------------

    def render_scene(self, duel, camera, t: float, width: int, height: int):
        # Pega as matrizes da câmera deste frame (view e projeção) e a posição
        # da câmera (usada pela luz e pelo brilho especular).
        view = camera.view_matrix()
        proj = camera.proj_matrix(45.0, width / max(1, height))
        self._view_pos = camera.position
        self._update_light()

        # Ordem importa um pouco: chão primeiro, depois os objetos por cima.
        self._render_floor(view, proj)
        self._render_cores(duel, view, proj, t)
        self._render_cards(duel, view, proj, t)
        self._render_projectiles(duel.projectiles, view, proj)
        self._render_particles(duel.particles, view, proj)

    # ------------------------------------------------------------------
    # Cores / heróis (cubos 3D que sofrem dano direto — o alvo final)
    # ------------------------------------------------------------------

    def _render_cores(self, duel, view, proj, t: float):
        sh = self._phong_sh
        sh.use()
        sh.set_mat4("viewMatrix", view)
        sh.set_mat4("projMatrix", proj)
        self._apply_light(sh)

        cores = [
            ("player", PLAYER_CORE, (0.0, 0.95, 1.0)),
            ("enemy",  ENEMY_CORE,  (0.95, 0.3, 0.85)),
        ]
        # Core do(s) jogador(es) derrotado(s) some no fim (a explosão fica como o "poof").
        defeated = set()
        if duel.game_over:
            if duel.winner == "player":
                defeated = {"enemy"}
            elif duel.winner == "enemy":
                defeated = {"player"}
            else:  # empate: os dois perderam as cartas
                defeated = {"player", "enemy"}

        for side, pos, color in cores:
            if side in defeated:
                continue
            x, y, z = pos
            # "jitter" = tremida aleatória quando o Core leva o golpe final.
            jitter = glm.vec3(0.0)
            if duel.core_glitching(side):
                jitter = glm.vec3((random.random() - 0.5) * 0.12,
                                  (random.random() - 0.5) * 0.12, 0.0)
            # modelMatrix = transformação que leva o octaedro da origem até seu
            # lugar no mundo. Aqui é translação (posição) × rotação (gira no Y).
            # A ordem T * R faz ele girar no próprio lugar; R * T giraria em volta
            # da origem (orbitando), que não é o que queremos.
            T = glm.translate(glm.vec3(x, y, z) + jitter)
            R = glm.rotate(glm.radians(t * 40.0), glm.vec3(0, 1, 0))   # gira 40°/s no eixo Y
            sh.set_mat4("modelMatrix", T * R)
            sh.set_vec3("objectColor", color)
            self._core_mesh.draw()

    # ------------------------------------------------------------------
    # Chão (textura repetida + Phong)
    # ------------------------------------------------------------------

    def _render_floor(self, view, proj):
        sh = self._floor_sh
        sh.use()
        sh.set_mat4("modelMatrix", glm.mat4(1.0))
        sh.set_mat4("viewMatrix",  view)
        sh.set_mat4("projMatrix",  proj)
        sh.set_vec4("uTint", (0.8, 0.82, 1.0, 1.0))
        self._apply_light(sh)
        sh.set_int("uTexture", 0)
        self._arena_tex.bind(0)
        self._floor_mesh.draw()

    # ------------------------------------------------------------------
    # Cartas (caixas 3D com textura + Phong)
    # ------------------------------------------------------------------

    def _render_cards(self, duel, view, proj, t: float):
        sh = self._card_sh
        sh.use()
        sh.set_mat4("viewMatrix", view)
        sh.set_mat4("projMatrix", proj)
        sh.set_int("uTexture", 0)
        self._apply_light(sh)

        sel = duel.selected
        for i, slot in enumerate(duel.player):
            self._render_slot(sh, slot, i, "player", t, sel == i and duel.turn == "player")
        for i, slot in enumerate(duel.enemy):
            self._render_slot(sh, slot, i, "enemy", t, sel == i and duel.turn == "enemy")

    def _render_slot(self, sh: Shader, slot, idx: int, side: str, t: float, selected: bool = False):
        slot.update_rotation()   # avança a animação de virar a carta (ATK<->DEF)

        # Posição da carta na fileira: 5 colunas (idx 0..4), centradas no x=0.
        x = (idx - 2) * 1.7
        z = 2.0 if side == "player" else -2.0    # player na frente, inimigo atrás
        lift = 0.3 if selected else 0.0          # carta selecionada sobe um pouco

        # Aqui montamos a modelMatrix juntando várias transformações em sequência.
        # Cada '*' adiciona uma transformação aplicada ANTES (no espaço local da
        # carta). Lê de cima pra baixo = do mundo pro objeto.
        model = glm.translate(glm.vec3(x, CARD_H / 2 + lift, z))           # 1) põe no lugar
        if side == "enemy":
            model = model * glm.rotate(glm.radians(180.0), glm.vec3(0, 1, 0))  # 2) inimigo vira de frente p/ o player
        model = model * glm.rotate(glm.radians(-12.0), glm.vec3(1, 0, 0))      # 3) inclina um pouco pra trás
        model = model * glm.rotate(glm.radians(slot.rot), glm.vec3(0, 1, 0))   # 4) animação ATK/DEF (0° ou 90°)
        if slot.is_glitching():
            # 5) tremida quando a carta é atingida (efeito "glitch")
            gx = (random.random() - 0.5) * 0.05
            gy = (random.random() - 0.5) * 0.05
            model = model * glm.translate(glm.vec3(gx, gy, 0))

        border = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
        sh.set_mat4("modelMatrix", model)
        sh.set_vec3("uBorderColor", border)

        if slot.card is None:
            sh.set_int("uHasTexture", 0)
            sh.set_vec4("uTint", (1, 1, 1, 1))
            sh.set_float("uScanlineY", 0.5)
        else:
            Texture(slot.card.image).bind(0)
            sh.set_int("uHasTexture", 1)
            tint = (0.55, 0.55, 0.7, 1.0) if slot.position == "DEF" else (1.0, 1.0, 1.0, 1.0)
            if selected:
                tint = (1.3, 1.3, 1.0, 1.0)     # carta selecionada: mais brilhante
            sh.set_vec4("uTint", tint)
            scanline_y = math.sin(t * 2.0) * 0.5 + 0.5
            sh.set_float("uScanlineY", scanline_y)

        self._card_mesh.draw()

    # ------------------------------------------------------------------
    # Projéteis (cubos pequenos que viajam até o herói)
    # ------------------------------------------------------------------

    def _render_projectiles(self, system, view, proj):
        if not system.projectiles:
            return
        sh = self._phong_sh
        sh.use()
        sh.set_mat4("viewMatrix", view)
        sh.set_mat4("projMatrix", proj)
        self._apply_light(sh)
        for p in system.projectiles:
            # Exemplo dos 3 tipos de transformação juntos: Translação × Rotação ×
            # Escala. O cubo base tem tamanho 1; a escala 0.28 deixa ele pequeno.
            T = glm.translate(glm.vec3(p.x, p.y, p.z))   # leva até a posição atual do tiro
            R = glm.rotate(glm.radians(p.spin), glm.vec3(0, 1, 0))   # girando enquanto viaja
            S = glm.scale(glm.vec3(0.28, 0.28, 0.28))    # encolhe o cubo
            sh.set_mat4("modelMatrix", T * R * S)
            sh.set_vec3("objectColor", p.color)
            self._cube_mesh.draw()

    # ------------------------------------------------------------------
    # Partículas (cubinhos coloridos do impacto)
    # ------------------------------------------------------------------

    def _render_particles(self, system, view, proj):
        sh = self._particle_sh
        sh.use()
        sh.set_mat4("viewMatrix", view)
        sh.set_mat4("projMatrix", proj)

        for p in system.particles:
            T = glm.translate(glm.vec3(p.x, p.y, p.z))
            S = glm.scale(glm.vec3(p.size, p.size, p.size))
            sh.set_mat4("modelMatrix", T * S)
            sh.set_vec4("uColor", (*p.color, p.alpha))
            self._cube_mesh.draw()
