import ctypes
import numpy as np
from OpenGL.GL import *


class Mesh:
    """Geometria estática carregada na GPU via VAO/VBO."""

    def __init__(self, vertices: np.ndarray, layout: list[int], mode: int = GL_TRIANGLES):
        """
        vertices: array float32 plano
        layout:   lista de contagens de componentes por atributo, ex: [3, 2] = pos3 + uv2
        mode:     GL_TRIANGLES, GL_LINES, etc.
        """
        self.mode = mode
        stride = sum(layout)
        self.count = len(vertices) // stride

        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)

        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)

        offset = 0
        for i, comp in enumerate(layout):
            glVertexAttribPointer(i, comp, GL_FLOAT, GL_FALSE, stride * 4, ctypes.c_void_p(offset * 4))
            glEnableVertexAttribArray(i)
            offset += comp

        glBindVertexArray(0)

    def draw(self):
        glBindVertexArray(self.vao)
        glDrawArrays(self.mode, 0, self.count)
        glBindVertexArray(0)

    def delete(self):
        glDeleteVertexArrays(1, [self.vao])
        glDeleteBuffers(1, [self.vbo])


class DynamicQuad:
    """Quad 2D reutilizável para HUD — atualizado a cada draw call."""

    def __init__(self):
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)

        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        # 6 vértices × 4 floats (x, y, u, v)
        glBufferData(GL_ARRAY_BUFFER, 6 * 4 * 4, None, GL_DYNAMIC_DRAW)

        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)

        glBindVertexArray(0)

    def draw(self, x: float, y: float, w: float, h: float,
             u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        verts = np.array([
            x,     y,     u0, v0,
            x + w, y,     u1, v0,
            x + w, y + h, u1, v1,
            x,     y,     u0, v0,
            x + w, y + h, u1, v1,
            x,     y + h, u0, v1,
        ], dtype=np.float32)

        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferSubData(GL_ARRAY_BUFFER, 0, verts.nbytes, verts)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindVertexArray(0)
