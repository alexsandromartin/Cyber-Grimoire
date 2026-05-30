import random
import time
from dataclasses import dataclass, field

from .card import CARDS
from .slot import Slot
from .particle import ParticleSystem

CARD_H = 1.82


@dataclass
class Duel:
    player: list[Slot] = field(default_factory=list)
    enemy:  list[Slot] = field(default_factory=list)
    player_lp: int = 4000
    enemy_lp:  int = 4000
    log: list[str] = field(default_factory=list)
    particles: ParticleSystem = field(default_factory=ParticleSystem)

    @classmethod
    def new_game(cls) -> "Duel":
        d = cls()
        d.player = [
            Slot(CARDS[0], "ATK"), Slot(None, "ATK"),
            Slot(CARDS[3], "DEF"), Slot(CARDS[2], "ATK"),
            Slot(None,     "ATK"),
        ]
        d.enemy = [
            Slot(None,     "ATK"), Slot(CARDS[1], "ATK"),
            Slot(CARDS[3], "DEF"), Slot(None,     "ATK"),
            Slot(CARDS[2], "ATK"),
        ]
        for s in d.player + d.enemy:
            s.rot = 90.0 if s.position == "DEF" else 0.0
        d.log = ["[SYS] Cyber-Grimoire iniciado.", "[SYS] Discos de pulso sincronizados."]
        return d

    def push_log(self, msg: str):
        self.log.insert(0, msg)
        self.log = self.log[:7]

    def attack_enemy(self, idx: int):
        if not (0 <= idx < 5):
            return
        dmg = 400 + random.randint(0, 600)
        self.enemy_lp = max(0, self.enemy_lp - dmg)
        self.enemy[idx].glitch_until = time.time() + 0.6
        self.particles.spawn((idx - 2) * 1.7, CARD_H / 2, -2.0)
        self.push_log(f"[ATK] -{dmg} LP no Core ICE.ROOT")

    def toggle_player(self, idx: int):
        if not (0 <= idx < 5):
            return
        s = self.player[idx]
        if s.card is None:
            return
        s.toggle_position()
        self.push_log(f"[PLAYER] Zona {idx+1} -> {s.position}")
