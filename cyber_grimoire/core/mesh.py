import ctypes
import numpy as np
from OpenGL.GL import *


class Mesh:
    """Geometria estática carregada na GPU via VAO/VBO.

    Resumindo o que é isso: no OpenGL moderno a gente não desenha vértice por
    vértice na CPU. A gente joga uma vez a lista de vértices pra memória da placa
    de vídeo (VBO) e guarda a "receita" de como ler esses números (VAO). Depois,
    pra desenhar, é só mandar o draw() — a GPU já tem tudo.
        VBO (Vertex Buffer Object): o bloco de bytes com os vértices na GPU.
        VAO (Vertex Array Object): guarda a configuração de leitura do VBO
            (quais atributos existem, tamanho de cada um, onde começam).
    """

    def __init__(self, vertices: np.ndarray, layout: list[int], mode: int = GL_TRIANGLES):
        """
        vertices: array float32 plano (todos os números de todos os vértices em fila)
        layout:   quantos componentes cada atributo tem, ex: [3, 2] = posição(3) + uv(2).
                  Aqui usamos [3,3,2] (pos+normal+uv) ou [3,3] (pos+normal).
        mode:     GL_TRIANGLES, GL_LINES, etc. (como os vértices viram formas)
        """
        self.mode = mode
        # stride = quantos floats existem por vértice (a "largura" de uma linha).
        # Ex: layout [3,3,2] -> stride 8 floats por vértice.
        stride = sum(layout)
        self.count = len(vertices) // stride   # nº de vértices = total de floats / stride

        # Cria os dois objetos na GPU e pega os "ids" deles.
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)

        # "bind" = a partir de agora os comandos abaixo mexem NESTE vao/vbo.
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        # Manda os vértices da RAM pra memória da GPU. STATIC_DRAW = "não vou mudar
        # esses dados depois" (dica de performance, geometria fixa).
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)

        # Aqui a gente ensina a GPU a "fatiar" cada vértice nos atributos.
        # offset = em qual float dentro do vértice esse atributo começa.
        offset = 0
        for i, comp in enumerate(layout):
            # location=i (bate com o "layout(location=i)" do vertex shader),
            # comp componentes float, sem normalizar, pulando 'stride*4' bytes por
            # vértice (×4 porque cada float = 4 bytes), começando em 'offset*4'.
            glVertexAttribPointer(i, comp, GL_FLOAT, GL_FALSE, stride * 4, ctypes.c_void_p(offset * 4))
            glEnableVertexAttribArray(i)   # liga esse atributo (location i)
            offset += comp

        glBindVertexArray(0)   # "desbind" pra não alterar esse VAO sem querer depois

    def draw(self):
        # Só religa o VAO (a receita já está pronta) e manda desenhar.
        glBindVertexArray(self.vao)
        glDrawArrays(self.mode, 0, self.count)
        glBindVertexArray(0)

    def delete(self):
        glDeleteVertexArrays(1, [self.vao])
        glDeleteBuffers(1, [self.vbo])


class QuadBatch:
    """
    Junta vários retângulos (quads) 2D e desenha TODOS de uma vez só.

    Por que isso existe: o HUD desenha centenas de coisas (cada letra do texto é
    um retângulo com um pedaço do atlas de fonte). Mandar um draw por retângulo
    deixava o jogo lento (era ~21 FPS). Acumulando tudo num buffer e mandando 1
    draw call no fim, subiu pra ~84 FPS. Isso é a técnica de "batching".

    Formato de cada vértice: [x, y, u, v, r, g, b, a] = 8 floats
        (posição na tela, coordenada de textura, e cor RGBA).
    Modo de usar: begin() -> add() várias vezes -> flush().
    """

    MAX_QUADS = 2048              # limite de retângulos por frame (buffer fixo)
    FLOATS_PER_QUAD = 6 * 8  # 6 vértices × 8 floats (2 triângulos formam 1 quad)

    def __init__(self):
        # Buffer na CPU onde a gente monta os quads antes de enviar pra GPU.
        self._buf = np.zeros(self.MAX_QUADS * self.FLOATS_PER_QUAD, dtype=np.float32)
        self._count = 0   # quantos quads já foram adicionados neste frame

        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)

        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        # Aloca o espaço na GPU mas sem dados ainda (None). DYNAMIC_DRAW = "vou
        # reescrever isso todo frame" (diferente do STATIC_DRAW do Mesh).
        glBufferData(GL_ARRAY_BUFFER, self._buf.nbytes, None, GL_DYNAMIC_DRAW)

        # Mesma ideia do Mesh: ensinar a GPU a fatiar os 8 floats em 3 atributos.
        stride = 8 * 4  # 8 floats × 4 bytes
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))   # pos (x,y)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))   # uv (começa no byte 8)
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(16))  # cor (byte 16)
        glEnableVertexAttribArray(2)

        glBindVertexArray(0)

    def begin(self):
        # Zera o contador no começo do frame (reaproveita o mesmo buffer).
        self._count = 0

    def add(self, x: float, y: float, w: float, h: float,
            r: float, g: float, b: float, a: float,
            u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        # Adiciona 1 retângulo ao buffer. Se passou do limite, ignora.
        if self._count >= self.MAX_QUADS:
            return
        i = self._count * self.FLOATS_PER_QUAD
        x1, y1 = x + w, y + h
        # Um quad = 2 triângulos = 6 vértices. Escreve os 48 floats de uma vez.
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
        # Envia tudo o que foi acumulado pra GPU e desenha em um único draw call.
        if self._count == 0:
            return
        n = self._count * self.FLOATS_PER_QUAD
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        # SubData = atualiza só a parte do buffer que a gente usou neste frame.
        glBufferSubData(GL_ARRAY_BUFFER, 0, n * 4, self._buf[:n])
        glDrawArrays(GL_TRIANGLES, 0, self._count * 6)   # 6 vértices por quad
        glBindVertexArray(0)
