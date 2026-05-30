import time
from dataclasses import dataclass, field
from typing import Optional
from .card import Card


@dataclass
class Slot:
    card: Optional[Card] = None
    position: str = "ATK"   # "ATK" | "DEF"
    rot: float = 0.0         # ângulo Y atual (graus), interpola suavemente
    glitch_until: float = field(default=0.0, repr=False)

    def is_glitching(self) -> bool:
        return time.time() < self.glitch_until

    def update_rotation(self):
        target = 90.0 if self.position == "DEF" else 0.0
        self.rot += (target - self.rot) * 0.18

    def toggle_position(self):
        self.position = "DEF" if self.position == "ATK" else "ATK"
