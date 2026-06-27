import math
import glm


# ---------------------------------------------------------------------------
# Câmera que orbita o centro da arena e gira automaticamente para o lado do
# jogador da vez. Não é controlada pelo mouse (o mouse é pra jogar). Ela só roda
# em torno do eixo Y entre 0° (lado do Player 1) e 180° (lado do Player 2).
#
# Ela é responsável por gerar as duas matrizes que toda câmera 3D precisa:
#   - view: "onde a câmera está e pra onde olha" (move o mundo na frente dela);
#   - projection: dá a perspectiva (objetos longe ficam menores).
# ---------------------------------------------------------------------------

class OrbitalCamera:
    def __init__(self, dist: float = 9.0, pitch: float = 22.0):
        self.dist = dist            # distância da câmera até o centro (fixa)
        self.pitch = pitch          # inclinação vertical, "olhando de cima" (fixa)
        self.yaw = 0.0              # ângulo horizontal ATUAL (graus)
        self.target_yaw = 0.0       # ângulo horizontal DESEJADO (lado da vez)

    def face(self, turn: str):
        """Define o lado para onde a câmera deve olhar (player = 0°, enemy = 180°).
        Só muda o alvo; quem gira de fato é o update() (de forma suave)."""
        self.target_yaw = 0.0 if turn == "player" else 180.0

    def update(self, dt: float):
        """Gira suavemente em direção ao alvo (sem teletransporte).
        Truque comum: a cada frame anda uma fração do caminho que falta
        (interpolação). min(1.0, dt*3) evita exagerar se o frame demorar."""
        self.yaw += (self.target_yaw - self.yaw) * min(1.0, dt * 3.0)

    @property
    def position(self) -> glm.vec3:
        """Converte os ângulos (yaw/pitch) + distância numa posição XYZ no mundo.
        É trigonometria de coordenadas esféricas: o seno/cosseno do yaw dão o
        círculo no plano do chão, e o pitch levanta a câmera. O +1.0 sobe um
        pouco o ponto de vista."""
        yaw = math.radians(self.yaw)   # glm/trig trabalham em radianos, não graus
        pit = math.radians(self.pitch)
        d = self.dist
        return glm.vec3(
            math.sin(yaw) * math.cos(pit) * d,
            math.sin(pit) * d + 1.0,
            math.cos(yaw) * math.cos(pit) * d,
        )

    def view_matrix(self) -> glm.mat4:
        """Matriz de visão: lookAt(de onde olho, pra onde olho, qual lado é "cima").
        Aqui a câmera sempre mira um pouco acima do centro da arena (0, 0.6, 0)."""
        return glm.lookAt(self.position, glm.vec3(0.0, 0.6, 0.0), glm.vec3(0.0, 1.0, 0.0))

    def proj_matrix(self, fovy: float, aspect: float) -> glm.mat4:
        """Matriz de projeção em perspectiva: campo de visão (fov), proporção da
        tela (aspect) e planos de corte perto/longe (0.1 a 100). É o que dá a
        sensação 3D — sem isso ficaria "chapado"."""
        return glm.perspective(glm.radians(fovy), aspect, 0.1, 100.0)
