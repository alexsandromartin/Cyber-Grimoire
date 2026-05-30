import numpy as np
from OpenGL.GL import *


class Shader:
    def __init__(self, vert_path: str, frag_path: str):
        with open(vert_path) as f:
            vert_src = f.read()
        with open(frag_path) as f:
            frag_src = f.read()

        vert = self._compile(vert_src, GL_VERTEX_SHADER, vert_path)
        frag = self._compile(frag_src, GL_FRAGMENT_SHADER, frag_path)

        self.program = glCreateProgram()
        glAttachShader(self.program, vert)
        glAttachShader(self.program, frag)
        glLinkProgram(self.program)

        if not glGetProgramiv(self.program, GL_LINK_STATUS):
            log = glGetProgramInfoLog(self.program)
            raise RuntimeError(f"Shader link error: {log.decode()}")

        glDeleteShader(vert)
        glDeleteShader(frag)

    def _compile(self, src: str, shader_type: int, path: str) -> int:
        shader = glCreateShader(shader_type)
        glShaderSource(shader, src)
        glCompileShader(shader)
        if not glGetShaderiv(shader, GL_COMPILE_STATUS):
            log = glGetShaderInfoLog(shader)
            raise RuntimeError(f"Shader compile error ({path}): {log.decode()}")
        return shader

    def use(self):
        glUseProgram(self.program)

    def _loc(self, name: str) -> int:
        return glGetUniformLocation(self.program, name)

    def set_int(self, name: str, value: int):
        glUniform1i(self._loc(name), value)

    def set_float(self, name: str, value: float):
        glUniform1f(self._loc(name), value)

    def set_vec3(self, name: str, v):
        glUniform3f(self._loc(name), *v)

    def set_vec4(self, name: str, v):
        glUniform4f(self._loc(name), *v)

    def set_mat4(self, name: str, m: np.ndarray):
        # GL_TRUE: transpõe ao carregar (numpy é row-major, OpenGL espera column-major)
        glUniformMatrix4fv(self._loc(name), 1, GL_TRUE, m.flatten().astype(np.float32))
