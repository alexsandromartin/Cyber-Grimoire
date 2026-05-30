import math
import os
import random

import numpy as np
from OpenGL.GL import *

from .shader import Shader
from .mesh import Mesh
from .texture import Texture
from .camera import (
    mat4_identity, mat4_translate, mat4_rotate_x, mat4_rotate_y, mat4_scale,
)

CARD_W = 1.3
CARD_H = 1.82

SHADER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shaders")


def _shader(name: str) -> Shader:
    return Shader(
        os.path.join(SHADER_DIR, f"{name}.vert.glsl"),
        os.path.join(SHADER_DIR, f"{name}.frag.glsl"),
    )


def _quad_verts(w: float, h: float) -> np.ndarray:
    hw, hh = w / 2, h / 2
    return np.array([
        -hw, -hh, 0,  0, 0,
         hw, -hh, 0,  1, 0,
         hw,  hh, 0,  1, 1,
        -hw, -hh, 0,  0, 0,
         hw,  hh, 0,  1, 1,
        -hw,  hh, 0,  0, 1,
    ], dtype=np.float32)


def _floor_verts(s: float) -> np.ndarray:
    return np.array([
        -s, 0, -s,  0, 0,
         s, 0, -s,  1, 0,
         s, 0,  s,  1, 1,
        -s, 0, -s,  0, 0,
         s, 0,  s,  1, 1,
        -s, 0,  s,  0, 1,
    ], dtype=np.float32)


def _cube_verts() -> np.ndarray:
    v = [
        (-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,-1,-1),(1,1,-1),(-1,1,-1),
        (-1,-1, 1),(1,-1, 1),(1,1, 1),(-1,-1, 1),(1,1, 1),(-1,1, 1),
        (-1,-1,-1),(-1,-1, 1),(-1,1, 1),(-1,-1,-1),(-1,1, 1),(-1,1,-1),
        ( 1,-1,-1),( 1,-1, 1),( 1,1, 1),( 1,-1,-1),( 1,1, 1),( 1,1,-1),
        (-1, 1,-1),( 1, 1,-1),( 1,1, 1),(-1, 1,-1),( 1,1, 1),(-1,1, 1),
        (-1,-1,-1),( 1,-1,-1),( 1,-1, 1),(-1,-1,-1),( 1,-1, 1),(-1,-1, 1),
    ]
    return np.array(v, dtype=np.float32).flatten()


class Renderer:
    def __init__(self, arena_bg_path: str):
        self._card_sh     = _shader("card")
        self._floor_sh    = _shader("floor")
        self._particle_sh = _shader("particle")

        self._card_mesh  = Mesh(_quad_verts(CARD_W, CARD_H), [3, 2])
        self._floor_mesh = Mesh(_floor_verts(18), [3, 2])
        self._cube_mesh  = Mesh(_cube_verts(), [3])

        self._arena_tex = Texture(arena_bg_path)

    # ------------------------------------------------------------------
    # Cena 3D
    # ------------------------------------------------------------------

    def render_scene(self, duel, camera, t: float, width: int, height: int):
        view = camera.view_matrix()
        proj = camera.proj_matrix(45.0, width / max(1, height))

        self._render_floor(view, proj)
        self._render_cards(duel, view, proj, t)
        self._render_particles(duel.particles, view, proj)

    # ------------------------------------------------------------------
    # Chão
    # ------------------------------------------------------------------

    def _render_floor(self, view, proj):
        sh = self._floor_sh
        sh.use()
        sh.set_mat4("uModel", mat4_identity())
        sh.set_mat4("uView",  view)
        sh.set_mat4("uProj",  proj)
        sh.set_vec4("uTint",  (0.7, 0.7, 1.0, 1.0))
        sh.set_int("uTexture", 0)
        self._arena_tex.bind(0)
        self._floor_mesh.draw()

    # ------------------------------------------------------------------
    # Cartas
    # ------------------------------------------------------------------

    def _render_cards(self, duel, view, proj, t: float):
        sh = self._card_sh
        sh.use()
        sh.set_mat4("uView", view)
        sh.set_mat4("uProj", proj)
        sh.set_int("uTexture", 0)

        for i, slot in enumerate(duel.player):
            self._render_slot(sh, slot, i, "player", t)

        for i, slot in enumerate(duel.enemy):
            self._render_slot(sh, slot, i, "enemy", t)

    def _render_slot(self, sh: Shader, slot, idx: int, side: str, t: float):
        slot.update_rotation()

        x = (idx - 2) * 1.7
        z = 2.0 if side == "player" else -2.0

        model = mat4_identity()
        model = model @ mat4_translate(x, CARD_H / 2, z)
        if side == "enemy":
            model = model @ mat4_rotate_y(180)
        model = model @ mat4_rotate_x(-12)
        model = model @ mat4_rotate_y(slot.rot)
        if slot.is_glitching():
            gx = (random.random() - 0.5) * 0.05
            gy = (random.random() - 0.5) * 0.05
            model = model @ mat4_translate(gx, gy, 0)

        border = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
        sh.set_mat4("uModel", model)
        sh.set_vec3("uBorderColor", border)

        if slot.card is None:
            sh.set_int("uHasTexture", 0)
            sh.set_vec4("uTint", (1, 1, 1, 1))
            sh.set_float("uScanlineY", 0.5)
        else:
            Texture(slot.card.image).bind(0)
            sh.set_int("uHasTexture", 1)
            tint = (0.55, 0.55, 0.7, 1.0) if slot.position == "DEF" else (1.0, 1.0, 1.0, 1.0)
            sh.set_vec4("uTint", tint)
            scanline_y = math.sin(t * 2.0) * 0.5 + 0.5
            sh.set_float("uScanlineY", scanline_y)

        self._card_mesh.draw()

    # ------------------------------------------------------------------
    # Partículas
    # ------------------------------------------------------------------

    def _render_particles(self, system, view, proj):
        sh = self._particle_sh
        sh.use()
        sh.set_mat4("uView", view)
        sh.set_mat4("uProj", proj)

        for p in system.particles:
            model = (
                mat4_translate(p.x, p.y, p.z)
                @ mat4_scale(p.size, p.size, p.size)
            )
            sh.set_mat4("uModel", model)
            sh.set_vec4("uColor", (*p.color, p.alpha))
            self._cube_mesh.draw()
