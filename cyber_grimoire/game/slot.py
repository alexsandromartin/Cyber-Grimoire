import time
from dataclasses import dataclass, field
from typing import Optional
from .card import Card


@dataclass
class Slot:
    """Uma das 5 zonas do campo de um jogador: pode estar vazia ou ter uma carta.
    Guarda também o estado visual (rotação atual e se está 'glitchando')."""

    card: Optional[Card] = None
    position: str = "ATK"   # "ATK" (ataque) | "DEF" (defesa) — afeta o combate
    rot: float = 0.0         # ângulo Y atual (graus), interpola suavemente
    glitch_until: float = field(default=0.0, repr=False)   # instante até quando treme

    def is_glitching(self) -> bool:
        # Verdadeiro enquanto ainda não passou do "glitch_until" (efeito de dano).
        return time.time() < self.glitch_until

    def update_rotation(self):
        # Anima o giro ATK<->DEF: a cada frame anda 18% do caminho que falta até
        # o alvo (0° em ataque, 90° em defesa). Isso dá um movimento suave em vez
        # de a carta "pular" direto pro ângulo final.
        target = 90.0 if self.position == "DEF" else 0.0
        self.rot += (target - self.rot) * 0.18

    def toggle_position(self):
        # Inverte entre ATAQUE e DEFESA.
        self.position = "DEF" if self.position == "ATK" else "ATK"
