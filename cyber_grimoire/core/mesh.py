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


class QuadBatch:
    """
    Acumula quads 2D e envia em um único draw call.
    Formato de vértice: [x, y, u, v, r, g, b, a] = 8 floats.
    Uso: begin() → add() × N → flush().
    """

    MAX_QUADS = 2048
    FLOATS_PER_QUAD = 6 * 8  # 6 vértices × 8 floats

    def __init__(self):
        self._buf = np.zeros(self.MAX_QUADS * self.FLOATS_PER_QUAD, dtype=np.float32)
        self._count = 0

        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)

        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, self._buf.nbytes, None, GL_DYNAMIC_DRAW)

        stride = 8 * 4  # 8 floats × 4 bytes
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(16))
        glEnableVertexAttribArray(2)

        glBindVertexArray(0)

    def begin(self):
        self._count = 0

    def add(self, x: float, y: float, w: float, h: float,
            r: float, g: float, b: float, a: float,
            u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        if self._count >= self.MAX_QUADS:
            return
        i = self._count * self.FLOATS_PER_QUAD
        x1, y1 = x + w, y + h
        self._buf[i:i + 48] = [
            x,  y,  u0, v0, r, g, b, a,
            x1, y,  u1, v0, r, g, b, a,
            x1, y1, u1, v1, r, g, b, a,
            x,  y,  u0, v0, r, g, b, a,
            x1, y1, u1, v1, r, g, b, a,
            x,  y1, u0, v1, r, g, b, a,
        ]
        self._count += 1

    def flush(self):
        if self._count == 0:
            return
        n = self._count * self.FLOATS_PER_QUAD
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferSubData(GL_ARRAY_BUFFER, 0, n * 4, self._buf[:n])
        glDrawArrays(GL_TRIANGLES, 0, self._count * 6)
        glBindVertexArray(0)
