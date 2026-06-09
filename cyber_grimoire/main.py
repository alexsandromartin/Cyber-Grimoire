"""
Cyber-Grimoire — Duel 2077
OpenGL 3.3 Core Profile + GLSL shaders

Requisitos:
    pip install glfw PyOpenGL PyOpenGL_accelerate numpy Pillow

Execução:
    python main.py

Controles:
    [1..5]       atacar zona inimiga
    [Q..T]       toggle ATK/DEF nas zonas aliadas 1-5
    [SPACE]      resetar duelo
    [ESC]        sair
    Mouse drag   orbitar câmera
"""

import os
import sys
import time

import glfw
from OpenGL.GL import *

from core.camera import OrbitalCamera
from core.renderer import Renderer
from core.shader import Shader
from game.duel import Duel
from ui.hud import HUD

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SHADERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shaders")


def main():
    if not glfw.init():
        sys.exit("GLFW init failed")

    # Contexto OpenGL 3.3 Core — sem funções legadas
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.SAMPLES, 4)

    win = glfw.create_window(1280, 800, "Cyber-Grimoire — Duel 2077", None, None)
    if not win:
        glfw.terminate()
        sys.exit("Window create failed")

    glfw.make_context_current(win)
    glfw.swap_interval(1)

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_MULTISAMPLE)

    # Objetos principais
    duel     = Duel.new_game()
    camera   = OrbitalCamera()
    renderer = Renderer(os.path.join(ASSETS, "arena-bg.jpg"))
    hud      = HUD(Shader(
        os.path.join(SHADERS, "hud.vert.glsl"),
        os.path.join(SHADERS, "hud.frag.glsl"),
    ))

    # Callbacks de input
    def on_key(window, key, sc, action, mods):
        if action != glfw.PRESS:
            return
        if key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window, True)
        elif key == glfw.KEY_SPACE:
            nonlocal duel
            duel = Duel.new_game()
        else:
            digits = {glfw.KEY_1: 0, glfw.KEY_2: 1, glfw.KEY_3: 2,
                      glfw.KEY_4: 3, glfw.KEY_5: 4}
            qwert  = {glfw.KEY_Q: 0, glfw.KEY_W: 1, glfw.KEY_E: 2,
                      glfw.KEY_R: 3, glfw.KEY_T: 4}

            p2_digits = {glfw.KEY_6: 0, glfw.KEY_7: 1, glfw.KEY_8: 2,
                         glfw.KEY_9: 3, glfw.KEY_0: 4}
            p2_qwert  = {glfw.KEY_Y: 0, glfw.KEY_U: 1, glfw.KEY_I: 2,
                         glfw.KEY_O: 3, glfw.KEY_P: 4}
            
            if key in digits:
                duel.attack_enemy(digits[key])
            elif key in qwert:
                duel.toggle_player(qwert[key])
            elif key in p2_digits:
                duel.attack_player(p2_digits[key])
            elif key in p2_qwert:
                duel.toggle_enemy(p2_qwert[key])

    def on_mouse_btn(window, button, action, mods):
        x, y = glfw.get_cursor_pos(window)
        camera.on_mouse_button(button, action, x, y)

    def on_cursor(window, x, y):
        camera.on_cursor(x, y)

    glfw.set_key_callback(win, on_key)
    glfw.set_mouse_button_callback(win, on_mouse_btn)
    glfw.set_cursor_pos_callback(win, on_cursor)

    prev_t = time.time()
    while not glfw.window_should_close(win):
        now = time.time()
        dt  = now - prev_t
        prev_t = now
        t = now  # tempo absoluto para animações

        w, h = glfw.get_framebuffer_size(win)
        glViewport(0, 0, w, h)
        glClearColor(0.04, 0.03, 0.08, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Atualiza física das partículas
        duel.particles.update(dt)

        # Renderiza cena 3D
        renderer.render_scene(duel, camera, t, w, h)

        # Renderiza HUD 2D
        hud.render(duel, w, h)

        glfw.swap_buffers(win)
        glfw.poll_events()

    glfw.terminate()


if __name__ == "__main__":
    main()
