import numpy as np
from PIL import Image
from OpenGL.GL import *


class Texture:
    """Carrega uma imagem (PNG/JPG) e a envia pra GPU como textura 2D.

    Textura é a "figurinha" que a gente cola na geometria. No shader, cada
    vértice tem uma coordenada UV (0..1) que diz qual pedaço da imagem cai ali;
    a GPU interpola entre os vértices e pinta cada pixel com a cor da imagem.

    O dicionário _cache evita recarregar a mesma imagem várias vezes: como as
    cartas usam as mesmas texturas todo frame, a gente guarda o id já criado e
    reaproveita (senão ia recriar textura na GPU sem parar e travar o jogo).
    """

    _cache: dict = {}   # (caminho, repeat, mipmap) -> id da textura na GPU

    def __init__(self, path: str, repeat: bool = False, mipmap: bool = True):
        # Se já carregamos essa imagem antes com as mesmas opções, reaproveita.
        key = (path, repeat, mipmap)
        if key in Texture._cache:
            self.id = Texture._cache[key]
            return

        # Abre a imagem, garante 4 canais (RGBA) e vira de cabeça pra baixo.
        # O flip é necessário porque a OpenGL lê a textura de baixo pra cima,
        # mas as imagens são salvas de cima pra baixo.
        img = Image.open(path).convert("RGBA").transpose(Image.FLIP_TOP_BOTTOM)
        data = np.array(img, dtype=np.uint8)
        # wrap = o que fazer quando o UV passa de 1.0. REPEAT repete (tiling);
        # CLAMP_TO_EDGE "gruda" na borda (sem repetir).
        wrap = GL_REPEAT if repeat else GL_CLAMP_TO_EDGE

        self.id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.id)
        # Com mipmap evita o "chiado"/moiré (ex.: chão em ângulo). Sem mipmap (mipmap=False)
        # mantém a textura nítida 1:1 — usado no atlas de fonte do HUD.
        min_filter = GL_LINEAR_MIPMAP_LINEAR if mipmap else GL_LINEAR
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, min_filter)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, wrap)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, wrap)
        # Envia os pixels da imagem pra GPU.
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        if mipmap:
            # Mipmap = versões menores pré-calculadas da textura. A GPU escolhe a
            # menor quando o objeto está longe, evitando "chiado"/serrilhado.
            glGenerateMipmap(GL_TEXTURE_2D)

        Texture._cache[key] = self.id   # guarda no cache pra próxima vez

    def bind(self, unit: int = 0):
        # "Ativa" a textura numa unidade (slot) antes de desenhar. O shader lê
        # dessa unidade através do uniform sampler2D (ex: uTexture = 0).
        glActiveTexture(GL_TEXTURE0 + unit)
        glBindTexture(GL_TEXTURE_2D, self.id)
