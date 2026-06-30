import os
from dataclasses import dataclass

GAME_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(GAME_DIR), "assets")

@dataclass
class Card:
    cid: str       # id interno
    name: str      # nome exibido
    code: str      # "código" decorativo (estilo cyberpunk)
    atk: int       # ataque
    dfn: int       # defesa
    ctype: str     # tipo/classe da carta
    image: str     # caminho do PNG usado como textura
    flavor: str    # texto de lore

CARDS: list[Card] = [
    Card("c1", "Data Dragon", "NS-2077", 2900, 2100, "Cyber-Warrior",
         os.path.join(ASSETS, "dragon.png"), "Dragão formado de código quântico."),
         
    Card("c2", "Mech Guardian", "MG-7701", 2800, 2400, "Cybernetic Sentinel",
         os.path.join(ASSETS, "guardiao.png"), "Guardião robusto blindado contra códigos invasores."),
         
    Card("c3", "Net Mage",     "NM-0451", 1900, 1600, "Spell-Runner",
         os.path.join(ASSETS, "mago.png"),    "Tece feitiços com syscalls."),
         
    Card("c4", "Neon Hunter",    "BG-1024", 1500, 2800, "Defense-Core",
         os.path.join(ASSETS, "hunter.png"),      "Assassino de bytes."),
         
    Card("c5", "Shadow Blade", "SR-404",  2500, 1800, "Infiltrator",
         os.path.join(ASSETS, "shadow.png"),    "Infiltrador invisível nas camadas mais profundas."),
]