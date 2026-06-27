import glm
from OpenGL.GL import *


class Shader:
    """Carrega, compila e linka um par de shaders (programa da GPU).

    Shader é um programinha que roda DENTRO da placa de vídeo. A gente usa dois:
      - vertex shader  (.vert.glsl): roda 1x por vértice; calcula a posição final
        na tela (multiplica pelas matrizes projeção/view/model).
      - fragment shader (.frag.glsl): roda 1x por pixel; calcula a cor (textura,
        iluminação de Phong, etc.).
    Os dois juntos, depois de compilados e "linkados", formam um 'program'. Pra
    desenhar a gente ativa o program com use() e manda os 'uniforms' (parâmetros
    globais, ex: as matrizes e a luz) com os set_* abaixo.
    """

    def __init__(self, vert_path: str, frag_path: str):
        # Lê o código-fonte GLSL dos dois arquivos de texto.
        with open(vert_path) as f:
            vert_src = f.read()
        with open(frag_path) as f:
            frag_src = f.read()

        # Compila cada um separadamente (igual compilar um .c em .o).
        vert = self._compile(vert_src, GL_VERTEX_SHADER, vert_path)
        frag = self._compile(frag_src, GL_FRAGMENT_SHADER, frag_path)

        # Junta os dois shaders compilados em um único "program" e linka.
        self.program = glCreateProgram()
        glAttachShader(self.program, vert)
        glAttachShader(self.program, frag)
        glLinkProgram(self.program)

        # Se a linkagem falhar, mostra o erro que a OpenGL devolveu.
        if not glGetProgramiv(self.program, GL_LINK_STATUS):
            log = glGetProgramInfoLog(self.program)
            raise RuntimeError(f"Shader link error: {log.decode()}")

        # Depois de linkado, os shaders avulsos não são mais necessários.
        glDeleteShader(vert)
        glDeleteShader(frag)

    def _compile(self, src: str, shader_type: int, path: str) -> int:
        # Compila um shader e, se der erro de sintaxe no GLSL, mostra qual arquivo.
        shader = glCreateShader(shader_type)
        glShaderSource(shader, src)
        glCompileShader(shader)
        if not glGetShaderiv(shader, GL_COMPILE_STATUS):
            log = glGetShaderInfoLog(shader)
            raise RuntimeError(f"Shader compile error ({path}): {log.decode()}")
        return shader

    def use(self):
        # Ativa este program: os próximos draws usam estes shaders.
        glUseProgram(self.program)

    def _loc(self, name: str) -> int:
        # Pega o "endereço" de um uniform pelo nome (precisa pra mandar valor).
        return glGetUniformLocation(self.program, name)

    # Os set_* abaixo mandam valores da CPU (Python) pros uniforms do shader.
    def set_int(self, name: str, value: int):
        glUniform1i(self._loc(name), value)

    def set_float(self, name: str, value: float):
        glUniform1f(self._loc(name), value)

    def set_vec3(self, name: str, v):
        glUniform3f(self._loc(name), *v)   # ex: cor RGB, posição da luz

    def set_vec4(self, name: str, v):
        glUniform4f(self._loc(name), *v)   # ex: cor RGBA (com transparência)

    def set_mat4(self, name: str, m: glm.mat4):
        # Manda uma matriz 4x4 (projeção/view/model). glm já guarda em
        # column-major, que é o formato que a OpenGL espera, então passamos
        # GL_FALSE (não transpor) + o ponteiro pros dados (value_ptr).
        glUniformMatrix4fv(self._loc(name), 1, GL_FALSE, glm.value_ptr(m))
