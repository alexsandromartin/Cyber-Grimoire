import time
import random
from dataclasses import dataclass
from typing import Tuple

NEON_COLORS: list[Tuple[float, float, float]] = [
    (0.0,  0.95, 1.0),
    (0.95, 0.3,  0.85),
    (0.85, 1.0,  0.2),
]


@dataclass
class Particle:
    x: float;  y: float;  z: float
    vx: float; vy: float; vz: float
    size: float
    color: Tuple[float, float, float]
    life: float
    born: float

    @property
    def age(self) -> float:
        return time.time() - self.born

    @property
    def alpha(self) -> float:
        return max(0.0, 1.0 - self.age / self.life)

    @property
    def alive(self) -> bool:
        return self.age < self.life

    def update(self, dt: float):
        self.x  += self.vx * dt
        self.y  += self.vy * dt
        self.z  += self.vz * dt
        self.vy -= 9.8 * dt * 0.16   # gravidade simulada


class ParticleSystem:
    """Gerencia uma lista de partículas (os cubinhos neon do impacto/explosão).
    spawn() cria várias de uma vez; update() move todas e descarta as que
    'morreram' (passaram do tempo de vida)."""

    def __init__(self):
        self.particles: list[Particle] = []

    def spawn(self, x: float, y: float, z: float, n: int = 22):
        # Cria n partículas saindo do ponto (x,y,z) com velocidades aleatórias
        # (pra explodir em todas as direções) e cores neon sorteadas.
        now = time.time()
        for _ in range(n):
            self.particles.append(Particle(
                x=x, y=y, z=z,
                vx=(random.random() - 0.5) * 2.2,
                vy=random.random() * 2.2 + 1.0,
                vz=(random.random() - 0.5) * 2.2,
                size=0.06 + random.random() * 0.08,
                color=random.choice(NEON_COLORS),
                life=0.9 + random.random() * 0.4,
                born=now,
            ))

    def update(self, dt: float):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]
