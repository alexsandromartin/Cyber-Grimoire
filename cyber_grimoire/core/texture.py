import numpy as np
from PIL import Image
from OpenGL.GL import *


class Texture:
    _cache: dict[str, int] = {}

    def __init__(self, path: str):
        if path in Texture._cache:
            self.id = Texture._cache[path]
            return

        img = Image.open(path).convert("RGBA").transpose(Image.FLIP_TOP_BOTTOM)
        data = np.array(img, dtype=np.uint8)

        self.id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, data)

        Texture._cache[path] = self.id

    def bind(self, unit: int = 0):
        glActiveTexture(GL_TEXTURE0 + unit)
        glBindTexture(GL_TEXTURE_2D, self.id)

    @classmethod
    def from_raw(cls, data: np.ndarray, width: int, height: int) -> "Texture":
        """Cria textura diretamente de um array RGBA (ex: font atlas)."""
        t = object.__new__(cls)
        t.id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, t.id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        return t
