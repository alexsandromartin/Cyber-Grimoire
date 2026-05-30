import os
from dataclasses import dataclass

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")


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
         os.path.join(ASSETS, "card-neon-samurai.jpg"), "Lâmina forjada em código quântico."),
    Card("c2", "Data Dragon",  "DD-9001", 2900, 2100, "Holo-Beast",
         os.path.join(ASSETS, "card-data-dragon.jpg"),  "Cuspe de pacotes corrompidos."),
    Card("c3", "Net Mage",     "NM-0451", 1900, 1600, "Spell-Runner",
         os.path.join(ASSETS, "card-net-mage.jpg"),    "Tece feitiços com syscalls."),
    Card("c4", "Bit Golem",    "BG-1024", 1500, 2800, "Defense-Core",
         os.path.join(ASSETS, "card-bit-golem.jpg"),   "Muralha de bytes endurecidos."),
]
