import time
from dataclasses import dataclass, field
from typing import Optional

from .card import CARDS
from .slot import Slot
from .particle import ParticleSystem
from .projectile import ProjectileSystem

CARD_H = 1.82

# Posição dos heróis 3D de cada lado — DEVE bater com o renderer.
CORE_Y = 1.1
PLAYER_CORE = (0.0, CORE_Y,  4.5)
ENEMY_CORE  = (0.0, CORE_Y, -4.5)

# O @dataclass faz o Python gerar o __init__ automaticamente a partir dos
# campos declarados abaixo (em vez de a gente escrever "self.x = x" pra cada um).
@dataclass
class Duel:
    """Estado completo de uma partida e todas as regras do jogo.

    É o "cérebro" do jogo (separado da parte gráfica): guarda as cartas dos dois
    lados, de quem é a vez, o que está selecionado, o log e os sistemas de
    projéteis/partículas. O main.py e o renderer só LEEM esse estado; quem muda
    são os métodos daqui (select, confirm_attack, end_turn, etc.)."""

    player: list[Slot] = field(default_factory=list)
    enemy:  list[Slot] = field(default_factory=list)
    log: list[str] = field(default_factory=list)
    particles: ParticleSystem = field(default_factory=ParticleSystem)
    projectiles: ProjectileSystem = field(default_factory=ProjectileSystem)

    # Turno / fim de jogo
    turn: str = "player"               # "player" | "enemy"
    selected: Optional[int] = None     # carta escolhida do lado da vez
    game_over: bool = False
    winner: Optional[str] = None       # "player" | "enemy" | "draw"
    turn_changed_at: float = 0.0       # momento da última troca de vez (aviso central)

    player_core_glitch_until: float = field(default=0.0, repr=False)
    enemy_core_glitch_until:  float = field(default=0.0, repr=False)

    @classmethod
    def new_game(cls) -> "Duel":
        d = cls()
        d.player = [Slot(c, "ATK") for c in (CARDS[0], CARDS[1], CARDS[3], CARDS[2], CARDS[4])]
        d.enemy  = [Slot(c, "ATK") for c in (CARDS[4], CARDS[1], CARDS[3], CARDS[0], CARDS[2])]
        for s in d.player + d.enemy:
            s.rot = 0.0
        d.turn = "player"
        d.selected = None
        d.game_over = False
        d.winner = None
        d.turn_changed_at = time.time()
        d.log = ["[SYS] Cyber-Grimoire iniciado.", "[SYS] Vez do RUNNER (Player 1)."]
        return d

    def push_log(self, msg: str):
        self.log.insert(0, msg)
        self.log = self.log[:7]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _slots(self, side: str) -> list:
        return self.player if side == "player" else self.enemy

    @staticmethod
    def _opp(side: str) -> str:
        return "enemy" if side == "player" else "player"

    @staticmethod
    def _card_pos(side: str, idx: int):
        z = 2.0 if side == "player" else -2.0
        return ((idx - 2) * 1.7, CARD_H / 2, z)

    @staticmethod
    def _tag(side: str) -> str:
        return "P1" if side == "player" else "P2"

    def _empty_board(self, side: str) -> bool:
        return all(s.card is None for s in self._slots(side))

    def selected_slot(self):
        """Slot atualmente selecionado pelo jogador da vez (ou None)."""
        if self.selected is None:
            return None
        return self._slots(self.turn)[self.selected]

    # ------------------------------------------------------------------
    # Turnos
    # ------------------------------------------------------------------

    def end_turn(self):
        if self.game_over:
            return
        self.selected = None
        self.turn = self._opp(self.turn)
        self.turn_changed_at = time.time()
        nxt = "ICE.ROOT (Player 2)" if self.turn == "enemy" else "RUNNER (Player 1)"
        self.push_log(f"[SYS] Vez do {nxt}.")
        self._check_end()

    def pass_turn(self):
        if self.game_over:
            return
        self.push_log(f"[SYS] {self._tag(self.turn)} passou a vez.")
        self.end_turn()

    def _check_end(self):
        """Vence quem eliminar todas as cartas do adversário (campo vazio dos dois = empate)."""
        if self.game_over:
            return
        p_empty = self._empty_board("player")
        e_empty = self._empty_board("enemy")
        if p_empty and e_empty:
            self._end_game("draw")
        elif e_empty:
            self._end_game("player")
        elif p_empty:
            self._end_game("enemy")

    def _end_game(self, winner: str):
        self.game_over = True
        self.winner = winner
        if winner == "draw":
            self.push_log("[END] Empate — sem cartas nos dois lados.")
            return
        # Explosão de cubos neon no Core do jogador derrotado
        loser_core = ENEMY_CORE if winner == "player" else PLAYER_CORE
        self.particles.spawn(*loser_core, n=60)
        if winner == "player":
            self.enemy_core_glitch_until = time.time() + 1.5
            name = "RUNNER"
        else:
            self.player_core_glitch_until = time.time() + 1.5
            name = "ICE.ROOT"
        self.push_log(f"[WIN] {name} venceu — cartas inimigas eliminadas!")

    # ------------------------------------------------------------------
    # Seleção / ações (sempre no lado da vez)
    # ------------------------------------------------------------------

    def select(self, idx: int):
        if self.game_over or not (0 <= idx < 5):
            return
        s = self._slots(self.turn)[idx]
        if s.card is None:
            return
        self.selected = None if self.selected == idx else idx

    def flip_card(self, idx: int):
        """Alterna a carta da zona idx entre ATAQUE e DEFESA (consome o turno)."""
        if self.game_over or not (0 <= idx < 5):
            return
        s = self._slots(self.turn)[idx]
        if s.card is None:
            return
        s.toggle_position()
        self.push_log(f"[{self._tag(self.turn)}] Zona {idx+1} -> {s.position}")
        self.end_turn()   # defender conta como a jogada do turno

    def flip_selected(self):
        if self.selected is None:
            return
        self.flip_card(self.selected)

    def confirm_attack(self, target_idx: int):
        """Carta selecionada (em ATAQUE) ataca a carta inimiga target_idx."""
        if self.game_over or self.selected is None or not (0 <= target_idx < 5):
            return
        side = self.turn
        opp = self._opp(side)
        a = self._slots(side)[self.selected]
        b = self._slots(opp)[target_idx]
        if a.card is None or a.position != "ATK":
            self.push_log("[SYS] Carta em DEFESA nao ataca (D / botao dir vira).")
            return
        if b.card is None:
            return
        color = (0.0, 0.95, 1.0) if side == "player" else (0.95, 0.3, 0.85)
        self.projectiles.spawn(
            self._card_pos(side, self.selected), self._card_pos(opp, target_idx),
            color,
            target_side=opp, target_idx=target_idx,
            attacker_side=side, attacker_idx=self.selected,
        )
        self.push_log(f"[{self._tag(side)}] {a.card.name} ataca {b.card.name}")
        self.end_turn()

    # ------------------------------------------------------------------
    # Impacto / combate (chamado pelo ProjectileSystem)
    # ------------------------------------------------------------------

    def on_projectile_hit(self, p):
        self.particles.spawn(p.x, p.y, p.z)

        atk_slots = self._slots(p.attacker_side)
        def_slots = self._slots(p.target_side)
        a = atk_slots[p.attacker_idx]
        b = def_slots[p.target_idx]

        if b.card is None or a.card is None:
            return

        a.glitch_until = time.time() + 0.4
        b.glitch_until = time.time() + 0.4
        a_atk = a.card.atk

        if b.position == "ATK":
            b_atk = b.card.atk
            if a_atk > b_atk:
                self._destroy(p.target_side, p.target_idx)       # alvo mais fraco: destruido
            elif a_atk < b_atk:
                self._destroy(p.attacker_side, p.attacker_idx)   # atacante mais fraco: morre
            else:
                self._destroy(p.target_side, p.target_idx)       # empate de ATK: ambos
                self._destroy(p.attacker_side, p.attacker_idx)
        else:  # alvo em DEFESA -> compara com a defesa
            b_def = b.card.dfn
            if a_atk > b_def:
                self._destroy(p.target_side, p.target_idx)
            # ATK <= DEF: a carta resiste, ninguem e destruido

        self._check_end()

    def _destroy(self, side: str, idx: int):
        s = self._slots(side)[idx]
        if s.card is not None:
            name = s.card.name
            s.card = None
            self.push_log(f"[KO] {name} destruida ({self._tag(side)})")

    # ------------------------------------------------------------------
    # Atualização por frame
    # ------------------------------------------------------------------

    def update(self, dt: float):
        self.projectiles.update(dt, self)
        self.particles.update(dt)

    def core_glitching(self, side: str) -> bool:
        until = self.player_core_glitch_until if side == "player" else self.enemy_core_glitch_until
        return time.time() < until
