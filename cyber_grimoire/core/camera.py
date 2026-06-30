import math
import glm

class OrbitalCamera:
    def __init__(self, dist: float = 9.0, pitch: float = 22.0):
        self.dist = dist            # distância da câmera até o centro (fixa)
        self.pitch = pitch          # inclinação vertical, "olhando de cima" (fixa)
        self.yaw = 0.0              # ângulo horizontal ATUAL (graus)
        self.target_yaw = 0.0       # ângulo horizontal DESEJADO (lado da vez)

    def face(self, turn: str):
        self.target_yaw = 0.0 if turn == "player" else 180.0

    def update(self, dt: float):
        self.yaw += (self.target_yaw - self.yaw) * min(1.0, dt * 3.0)

    @property
    def position(self) -> glm.vec3:
        yaw = math.radians(self.yaw)  
        pit = math.radians(self.pitch)
        d = self.dist
        return glm.vec3(
            math.sin(yaw) * math.cos(pit) * d,
            math.sin(pit) * d + 1.0,
            math.cos(yaw) * math.cos(pit) * d,
        )

    def view_matrix(self) -> glm.mat4:
        return glm.lookAt(self.position, glm.vec3(0.0, 0.6, 0.0), glm.vec3(0.0, 1.0, 0.0))

    def proj_matrix(self, fovy: float, aspect: float) -> glm.mat4:
        # Matriz de projeção em perspectiva
        return glm.perspective(glm.radians(fovy), aspect, 0.1, 100.0)
