import math
from dataclasses import dataclass
from typing import Tuple

# Raio de colisão com o alvo (unidades de mundo).
HIT_RADIUS = 0.9
# Velocidade do projétil (unidades/segundo). Movimento fluido, sem teletransporte.
PROJ_SPEED = 13.0


@dataclass
class Projectile:
    """Projétil de ataque que viaja da carta atacante até a carta inimiga."""
    x: float; y: float; z: float
    tx: float; ty: float; tz: float          # posição do alvo
    color: Tuple[float, float, float]

    # Quem atacou quem (resolvido no impacto, em duel.on_projectile_hit)
    target_side: str = "enemy"               # lado dono do alvo: "player" | "enemy"
    target_idx: int = 0                      # coluna do alvo
    attacker_side: str = "player"            # lado da carta atacante
    attacker_idx: int = 0                    # coluna da carta atacante

    spin: float = 0.0
    alive: bool = True

    def update(self, dt: float) -> bool:
        """Avança em direção ao alvo. Retorna True no frame em que COLIDE."""
        dx, dy, dz = self.tx - self.x, self.ty - self.y, self.tz - self.z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        # Detecção de colisão: distância ao alvo dentro do raio de impacto.
        if dist < HIT_RADIUS:
            self.alive = False
            return True

        step = PROJ_SPEED * dt
        if step >= dist:                     # passaria do alvo neste frame -> colide
            self.x, self.y, self.z = self.tx, self.ty, self.tz
            self.alive = False
            return True

        self.x += dx / dist * step
        self.y += dy / dist * step
        self.z += dz / dist * step
        self.spin += dt * 540.0
        return False


class ProjectileSystem:
    """Lista de projéteis ativos. update() move todos e, quando um colide, avisa
    o duelo (on_projectile_hit) pra resolver o combate; depois remove os mortos."""

    def __init__(self):
        self.projectiles: list[Projectile] = []

    def spawn(self, start, target, color, *,
              target_side, target_idx, attacker_side, attacker_idx):
        self.projectiles.append(Projectile(
            x=start[0], y=start[1], z=start[2],
            tx=target[0], ty=target[1], tz=target[2],
            color=color,
            target_side=target_side, target_idx=target_idx,
            attacker_side=attacker_side, attacker_idx=attacker_idx,
        ))

    def update(self, dt: float, duel):
        """Atualiza projéteis e trata as colisões disparando o impacto no duelo."""
        for p in self.projectiles:
            if p.update(dt):
                duel.on_projectile_hit(p)
        self.projectiles = [p for p in self.projectiles if p.alive]
