import os
from dataclasses import dataclass

# Pega o caminho de 'cyber_grimoire/game/'
GAME_DIR = os.path.dirname(os.path.abspath(__file__))
# Sobe um nível para 'cyber_grimoire/' e entra em 'images'
ASSETS = os.path.join(os.path.dirname(GAME_DIR), "images")

@dataclass
class Card:
    cid: str
    name: str
    code: str
    atk: int
    dfn: int
    ctype: str
    image: str
    flavor: str

CARDS: list[Card] = [
    Card("c1", "Neon Samurai", "NS-2077", 2400, 1800, "Cyber-Warrior",
         os.path.join(ASSETS, "dragon.png"), "Lâmina forjada em código quântico."),
         
    Card("c2", "Mech Guardian", "MG-7701", 2800, 2400, "Cybernetic Sentinel",
         os.path.join(ASSETS, "guardiao.png"), "Guardião robusto blindado contra códigos invasores."),
         
    Card("c3", "Net Mage",     "NM-0451", 1900, 1600, "Spell-Runner",
         os.path.join(ASSETS, "hunter.png"),    "Tece feitiços com syscalls."),
         
    Card("c4", "Bit Golem",    "BG-1024", 1500, 2800, "Defense-Core",
         os.path.join(ASSETS, "mago.png"),      "Muralha de bytes endurecidos."),
         
    Card("c5", "Shadow Rogue", "SR-404",  2100, 1200, "Infiltrator",
         os.path.join(ASSETS, "shadow.png"),    "Infiltrador invisível nas camadas mais profundas."),
]