# Cyber-Grimoire — Duel 2077 (Python / OpenGL)

Jogo de duelo de cartas em 3D, estilo cyberpunk, feito em **Python + OpenGL
moderno (Core Profile) com shaders GLSL**. Dois jogadores se enfrentam no mesmo
PC (hot-seat) atacando as cartas do adversário até zerar o campo dele.

> Para a explicação completa do projeto (conceitos de OpenGL, classes, e como
> cada critério da avaliação foi atendido), veja **`../DOCUMENTACAO.md`**.

## 1. Instalação das bibliotecas

Precisa de **Python 3.10+**. Instale as dependências com:

```bash
python -m pip install glfw PyOpenGL PyOpenGL_accelerate numpy Pillow
```

| Biblioteca | Para quê |
|---|---|
| `glfw` | abrir a janela e ler teclado/mouse |
| `PyOpenGL` / `PyOpenGL_accelerate` | acesso à OpenGL pelo Python |
| `numpy` | arrays de vértices enviados à GPU |
| `Pillow` | carregar as imagens (texturas) do disco |
| `PyGLM` (`glm`) | matemática de vetores e matrizes |

> Se o `glm` não vier junto, instale com `python -m pip install PyGLM`.
>
> Linux: pode ser preciso `sudo apt install libglfw3 libgl1`.
> macOS/Windows: o GLFW já vem junto pelo pip.

## 2. Como executar

Entre na pasta do jogo e rode o `main.py`:

```bash
cd cyber_grimoire
python main.py
```

## 3. Controles

| Entrada | Ação |
|---|---|
| **Clique esquerdo** | seleciona sua carta e, em seguida, clica na carta inimiga para atacar |
| **Clique direito** ou **D** | vira a carta selecionada entre ATAQUE / DEFESA (consome o turno) |
| **P** | passa a vez |
| **I** | mostra/esconde o painel de informações (com carta selecionada, mostra a lore) |
| **SPACE** | reinicia o duelo |
| **ESC** | sair |

A câmera gira sozinha para o lado do jogador da vez. **Vence quem eliminar todas
as cartas do adversário.**

## 4. Estrutura

```
cyber_grimoire/
├── main.py        # ponto de entrada: janela, input e game loop
├── core/          # motor gráfico (shaders, mesh/VAO-VBO, textura, câmera, renderer)
├── game/          # regras do jogo (cartas, slots, duelo, projéteis, partículas)
├── ui/            # HUD 2D (textos, barras, painéis)
├── shaders/       # código GLSL (vertex + fragment) de cada tipo de objeto
└── assets/        # todas as imagens: texturas das cartas, fundo da arena e atlas de fonte
```

> Os caminhos das imagens são resolvidos a partir da localização dos próprios
> arquivos `.py` (via `__file__`), então o jogo encontra as texturas
> independentemente da pasta de onde você o executa.
