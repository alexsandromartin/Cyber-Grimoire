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
            Slot(CARDS[0], "ATK"), Slot(CARDS[1], "ATK"),
            Slot(CARDS[3], "ATK"), Slot(CARDS[2], "ATK"),
            Slot(CARDS[4],     "ATK"),
        ]
        d.enemy = [
            Slot(CARDS[4],     "ATK"), Slot(CARDS[1], "ATK"),
            Slot(CARDS[3], "ATK"), Slot(CARDS[0],     "ATK"),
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

        if self.enemy[idx].card and self.enemy[idx].position == "ATK":
            self.enemy[idx].position = "DEF"
            self.push_log(f"[SYS] Inimigo Zona {idx+1} assumiu modo DEF")

    def attack_player(self, idx: int):
        """ NOVO: Player 2 (Inimigo) ataca o Player 1 """
        if not (0 <= idx < 5):
            return
            
        # Dano ao Core do Player 1
        dmg = 400 + random.randint(0, 600)
        self.player_lp = max(0, self.player_lp - dmg)
        
        # Ativa o efeito visual de glitch no alvo (ajustado coordenada Z para o lado do player)
        self.player[idx].glitch_until = time.time() + 0.6
        self.particles.spawn((idx - 2) * 1.7, CARD_H / 2, 2.0) 
        self.push_log(f"[ICE.ROOT] -{dmg} LP no RUNNER")
        
        # NOVO: Alvo vai para o modo de defesa automaticamente se estiver em ATK
        if self.player[idx].card and self.player[idx].position == "ATK":
            self.player[idx].position = "DEF"
            self.push_log(f"[SYS] Player Zona {idx+1} assumiu modo DEF")

    def toggle_player(self, idx: int):
        if not (0 <= idx < 5):
            return
        s = self.player[idx]
        if s.card is None:
            return
        s.toggle_position()
        self.push_log(f"[PLAYER] Zona {idx+1} -> {s.position}")
        
    def toggle_enemy(self, idx: int):
        """ Controla a rotação das cartas do Player 2 (Inimigo) """
        if not (0 <= idx < 5):
            return
        s = self.enemy[idx]  # Aponta corretamente para a lista do inimigo (enemy)
        if s.card is None:
            return
        s.toggle_position()
        self.push_log(f"[ENEMY] Zona {idx+1} -> {s.position}")
