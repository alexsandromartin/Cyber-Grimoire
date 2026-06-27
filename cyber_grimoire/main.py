"""
Cyber-Grimoire — Duel 2077
OpenGL 3.3 Core Profile + GLSL shaders

Requisitos:
    pip install glfw PyOpenGL PyOpenGL_accelerate numpy Pillow

Execução:
    python main.py

Jogo de turnos para 2 jogadores (hot-seat: o jogador da vez controla com o mouse):
    CLIQUE ESQ   na sua carta e, em seguida, na carta inimiga a atacar
                 (clicar de novo na carta selecionada cancela a seleção)
    CLIQUE DIR / [D]  alterna a carta entre ATAQUE e DEFESA (defender — consome o turno)
    [P]          passar a vez
    [I]          mostrar/esconder o painel de info (com carta selecionada, mostra a lore)
    [SPACE] reiniciar   [ESC] sair
A câmera gira sozinha para o lado do jogador da vez.
Vence quem eliminar todas as cartas do adversário.
"""

import os
import sys
import time

import glfw
import glm
from OpenGL.GL import *

from core.camera import OrbitalCamera
from core.renderer import Renderer
from core.shader import Shader
from game.duel import Duel
from ui.hud import HUD

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SHADERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shaders")


def _project_to_screen(world, view, proj, w, h):
    """Projeta um ponto 3D do mundo para coordenadas de tela (origem superior-esquerda,
    como o cursor do mouse). Retorna None se o ponto estiver atrás da câmera."""
    p = glm.project(glm.vec3(*world), view, proj, glm.vec4(0, 0, w, h))
    if p.z < 0.0 or p.z > 1.0:
        return None
    return (p.x, h - p.y)   # glm.project usa origem inferior-esquerda; invertemos Y


def main():
    if not glfw.init():
        sys.exit("GLFW init failed")

    # Contexto OpenGL 4.6 Core (GLSL #version 460, como no material da disciplina)
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 6)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.SAMPLES, 4)

    win = glfw.create_window(1280, 800, "Cyber-Grimoire — Duel 2077", None, None)
    if not win:
        glfw.terminate()
        sys.exit("Window create failed")

    glfw.make_context_current(win)
    glfw.swap_interval(1)   # v-sync: limita a ~60 FPS e evita "tearing" na imagem

    # Configurações globais de desenho da OpenGL:
    glEnable(GL_DEPTH_TEST)   # respeita profundidade (o que está na frente tampa o de trás)
    glEnable(GL_BLEND)        # liga transparência
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)   # fórmula de mistura por alpha
    glEnable(GL_MULTISAMPLE)  # anti-aliasing (suaviza as bordas serrilhadas)

    # Objetos principais
    duel     = Duel.new_game()
    camera   = OrbitalCamera()
    renderer = Renderer(os.path.join(ASSETS, "arena-bg.jpg"))
    hud      = HUD(Shader(
        os.path.join(SHADERS, "hud.vert.glsl"),
        os.path.join(SHADERS, "hud.frag.glsl"),
    ))

    show_info = False   # painel lateral de info (alternado com a tecla I)

    # Callbacks de input — só o teclado de sistema (I/SPACE/ESC); o jogo é no mouse.
    def on_key(window, key, sc, action, mods):
        nonlocal duel, show_info
        if action != glfw.PRESS:
            return

        if key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window, True)
        elif key == glfw.KEY_SPACE:
            duel = Duel.new_game()        # reinicia o duelo
        elif key == glfw.KEY_D:
            duel.flip_selected()          # defender: vira a carta selecionada ATK/DEF
        elif key == glfw.KEY_P:
            duel.pass_turn()              # passa a vez
        elif key == glfw.KEY_I:
            show_info = not show_info      # mostra/esconde o painel de info

    def on_mouse(window, button, action, mods):
        """Controle por clique (projeta cada carta/Core na tela e pega o mais próximo do cursor):
        - botão ESQUERDO: seleciona a sua carta e ataca a carta/Core inimigo;
        - botão DIREITO : vira a sua carta (ATK/DEF) ou, no vazio, passa a vez."""
        nonlocal duel
        if action != glfw.PRESS or duel.game_over:
            return

        fbw, fbh = glfw.get_framebuffer_size(window)
        winw, winh = glfw.get_window_size(window)
        cx, cy = glfw.get_cursor_pos(window)
        # mapeia coords da janela -> framebuffer (telas com escala/DPI alto)
        sx = cx * (fbw / max(1, winw))
        sy = cy * (fbh / max(1, winh))

        view = camera.view_matrix()
        proj = camera.proj_matrix(45.0, fbw / max(1, fbh))

        side = duel.turn
        opp = "enemy" if side == "player" else "player"
        own = duel.player if side == "player" else duel.enemy
        foe = duel.enemy if side == "player" else duel.player

        def nearest(cands):
            best, best_d = None, 1e18
            for tag, wp in cands:
                sp = _project_to_screen(wp, view, proj, fbw, fbh)
                if sp is None:
                    continue
                d = (sp[0] - sx) ** 2 + (sp[1] - sy) ** 2
                if d < best_d:
                    best_d, best = d, tag
            return best, best_d

        radius2 = 150 * 150   # tolerância do clique (em pixels²)
        own_c = [(i, Duel._card_pos(side, i)) for i, s in enumerate(own) if s.card is not None]
        oi, od = nearest(own_c)

        if button == glfw.MOUSE_BUTTON_RIGHT:
            if oi is not None and od < radius2:
                duel.flip_card(oi)                # clique dir na sua carta: alterna ATK/DEF
            return

        if button != glfw.MOUSE_BUTTON_LEFT:
            return

        foe_c = [(i, Duel._card_pos(opp, i)) for i, s in enumerate(foe) if s.card is not None]
        fi, fd = nearest(foe_c)

        if oi is not None and od < radius2 and (fi is None or od <= fd):
            duel.select(oi)                       # clicou numa carta sua
        elif fi is not None and fd < radius2:
            if duel.selected is None:
                duel.push_log("[SYS] Clique na sua carta primeiro.")
            else:
                duel.confirm_attack(fi)           # clicou numa carta inimiga

    glfw.set_key_callback(win, on_key)
    glfw.set_mouse_button_callback(win, on_mouse)

    # ----- GAME LOOP -----
    # O coração do programa: roda repetidamente até fechar a janela. A cada
    # volta (frame) ele 1) calcula o tempo, 2) limpa a tela, 3) atualiza a
    # lógica, 4) redesenha tudo. 'dt' é o tempo desde o frame anterior, usado
    # nas animações pra ficarem na mesma velocidade independente do FPS.
    start_t = time.time()
    prev_t = start_t
    while not glfw.window_should_close(win):
        now = time.time()
        dt  = now - prev_t   # delta-time: segundos desde o último frame
        prev_t = now
        t = now - start_t  # tempo decorrido (evita perda de precisão nas animações)

        w, h = glfw.get_framebuffer_size(win)
        glViewport(0, 0, w, h)
        glClearColor(0.04, 0.03, 0.08, 1.0)   # cor de fundo (roxo bem escuro)
        # Limpa a tela e o buffer de profundidade antes de desenhar o novo frame.
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Atualiza lógica do duelo: projéteis (colisão) e partículas
        duel.update(dt)

        # Câmera gira sozinha para o lado do jogador da vez
        camera.face(duel.turn)
        camera.update(dt)

        # Renderiza cena 3D
        renderer.render_scene(duel, camera, t, w, h)

        # Renderiza HUD 2D
        hud.render(duel, w, h, show_info)

        glfw.swap_buffers(win)
        glfw.poll_events()

    glfw.terminate()


if __name__ == "__main__":
    main()
