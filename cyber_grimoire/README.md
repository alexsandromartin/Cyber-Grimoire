# Cyber-Grimoire — Duel 2077 (Python / OpenGL)

Pré-visualização 3D do duelo holográfico em Python puro, com GLFW + PyOpenGL +
NumPy + Pillow. Reproduz o cenário do app web: 5 zonas por lado, cartas com
rotação 90° em DEF, partículas de glitch ao atacar, barra de LP/integridade,
log de sistema e painel de lore.

## Instalação

```bash
python -m pip install glfw PyOpenGL PyOpenGL_accelerate numpy Pillow
```

> Linux: pode ser preciso `sudo apt install libglfw3 libgl1`.
> macOS: tudo já vem com o sistema.

## Execução

```bash
python main.py
```

## Controles

| Tecla | Ação |
|-------|------|
| `1`..`5` | atacar zona inimiga (dano + glitch + cubos) |
| `Q W E R T` | alternar ATK/DEF nas zonas aliadas 1..5 |
| `SPACE` | reset do duelo (LP volta a 4000) |
| `ESC` | sair |
| Mouse arrastar | orbitar câmera |

## Estrutura

```
cyber_grimoire/
├── main.py
├── README.md
└── assets/
    ├── arena-bg.jpg
    ├── card-bit-golem.jpg
    ├── card-data-dragon.jpg
    ├── card-neon-samurai.jpg
    └── card-net-mage.jpg
```

As cartas (Neon Samurai 2400/1800, Data Dragon 2900/2100, Net Mage 1900/1600,
Bit Golem 1500/2800) e o cenário usam as mesmas imagens da versão web.
