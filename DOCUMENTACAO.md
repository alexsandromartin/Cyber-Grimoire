# Cyber-Grimoire — Duel 2077 · Documentação do Projeto

Documento de apoio para **entender e apresentar** o trabalho. Está escrito de
forma didática porque o foco é a matéria de Computação Gráfica — então além de
explicar *o que* o código faz, explica os *conceitos* por trás.

> **Resumo de uma frase:** é um jogo de duelo de cartas em 3D, estilo cyberpunk,
> feito em **Python + OpenGL moderno (Core Profile) com shaders GLSL**, onde dois
> jogadores se enfrentam (hot-seat) atacando as cartas do adversário até zerar o
> campo dele.

---

## 1. Como rodar

```bash
pip install glfw PyOpenGL PyOpenGL_accelerate numpy Pillow
cd cyber_grimoire
python main.py
```

**Controles** (estão também no painel do jogo):

| Entrada | Ação |
|---|---|
| **Clique esquerdo** | seleciona sua carta e depois clica na carta inimiga para atacar |
| **Clique direito** ou tecla **D** | vira a carta entre ATAQUE / DEFESA (consome o turno) |
| **P** | passa a vez |
| **I** | mostra/esconde o painel de informações (com carta selecionada, mostra a lore dela) |
| **SPACE** | reinicia o duelo |
| **ESC** | sai |

A câmera gira sozinha para o lado de quem está jogando. Vence quem eliminar
todas as cartas do adversário.

---

## 2. Conceitos de base (OpenGL moderno) — leia antes do resto

O trabalho usa **OpenGL moderno (Core Profile)**, que é bem diferente do OpenGL
"antigo" (`glBegin/glVertex`). No moderno, **nós mesmos controlamos o pipeline**
com shaders. Vale entender estes 5 conceitos, porque eles aparecem o tempo todo:

1. **Pipeline gráfico (simplificado):** mandamos uma lista de **vértices** pra
   GPU → o **vertex shader** calcula onde cada vértice cai na tela → a GPU
   "rasteriza" (descobre quais pixels formam o triângulo) → o **fragment
   shader** calcula a **cor** de cada pixel.

2. **Shaders (programas da GPU), em linguagem GLSL:**
   - **Vertex shader** (`*.vert.glsl`): roda 1× por vértice. Função principal é
     posicionar o vértice multiplicando pelas matrizes.
   - **Fragment shader** (`*.frag.glsl`): roda 1× por pixel. Calcula a cor final
     (textura + iluminação de Phong, etc.).

3. **VBO e VAO** (ver `core/mesh.py`):
   - **VBO** (*Vertex Buffer Object*): o bloco de memória **na GPU** com os
     números dos vértices.
   - **VAO** (*Vertex Array Object*): a "receita" que diz como ler esse bloco
     (quais atributos existem — posição, normal, UV — e onde cada um começa).
   - Enviamos a geometria **uma vez** e depois só mandamos "desenha".

4. **Uniforms:** parâmetros globais que mandamos da CPU (Python) pro shader a
   cada desenho — por exemplo, as matrizes, a posição da luz e as cores. (Ver os
   métodos `set_*` em `core/shader.py`.)

5. **As 3 matrizes (MVP):** todo objeto 3D passa por três transformações, que no
   shader viram a linha `gl_Position = projMatrix * viewMatrix * modelMatrix * vértice`:
   - **Model:** posiciona/gira/escala o objeto no mundo (transformações geométricas).
   - **View:** ponto de vista da câmera (onde ela está e pra onde olha).
   - **Projection:** dá a perspectiva (objetos longe ficam menores).

> Dica de leitura das matrizes: a multiplicação é lida **da direita pra
> esquerda**. `T * R * S * v` aplica primeiro a escala, depois a rotação, depois
> a translação ao vértice `v`.

---

## 3. Estrutura de pastas e arquivos

```
cyber_grimoire/
├── main.py              # ponto de entrada: janela, input, GAME LOOP
│
├── core/                # "motor gráfico" genérico (não sabe nada do jogo)
│   ├── shader.py        # compila/linka shaders e envia uniforms
│   ├── mesh.py          # Mesh (VAO/VBO) e QuadBatch (lote de quads 2D do HUD)
│   ├── texture.py       # carrega imagens como texturas (com cache e mipmap)
│   ├── camera.py        # câmera orbital: gera as matrizes view e projection
│   └── renderer.py      # cria a geometria na mão e desenha a cena 3D
│
├── game/                # regras do jogo (lógica pura, sem OpenGL)
│   ├── card.py          # dados das cartas (atk, def, textura, lore)
│   ├── slot.py          # uma zona do campo (vazia ou com carta)
│   ├── duel.py          # estado da partida + todas as regras (o "cérebro")
│   ├── projectile.py    # projéteis de ataque + detecção de colisão
│   └── particle.py      # sistema de partículas (explosões neon)
│
├── ui/
│   └── hud.py           # interface 2D: textos, barras, painéis, avisos
│
├── shaders/             # código GLSL que roda na GPU
│   ├── card.vert/frag   # cartas (textura + Phong + scanline)
│   ├── floor.vert/frag  # chão (textura + Phong)
│   ├── phong.vert/frag  # objetos de cor sólida com luz (heróis, projéteis)
│   ├── particle.vert/frag # partículas (só cor)
│   └── hud.vert/frag    # HUD 2D (cor sólida OU textura do texto)
│
└── assets/              # TODAS as imagens do jogo:
                         #   - texturas das cartas (dragon.png, mago.png, ...)
                         #   - fundo da arena (arena-bg.jpg)
                         #   - atlas de fonte do HUD (font_atlas.png)
```

**Por que essa divisão?** É a separação clássica **motor × jogo × interface**:
- `core/` poderia ser usado em qualquer outro projeto gráfico (não tem regra de jogo).
- `game/` é lógica pura — dá pra testar sem abrir janela nenhuma.
- `ui/` cuida só do que aparece "em cima" da cena.

Isso é a parte de **boas práticas / organização de código** do critério de
Desenvolvimento.

> **Nota sobre os assets:** antes existiam duas pastas (`images/` para as cartas e
> `assets/` para o resto). Foram **unificadas em `assets/`** para ficar mais
> simples — agora toda imagem do jogo mora num lugar só.

---

## 4. As classes principais (o que cada uma faz)

### `core/`

- **`Shader`** (`shader.py`) — lê os arquivos `.glsl`, compila o vertex e o
  fragment, junta os dois num "program" e oferece métodos `set_int/float/vec3/
  vec4/mat4` para mandar uniforms. Se um shader tiver erro de GLSL, ele mostra
  qual arquivo falhou.

- **`Mesh`** (`mesh.py`) — recebe um array de vértices e um *layout* (ex:
  `[3,3,2]` = posição + normal + UV) e cria o VAO/VBO na GPU. O método `draw()`
  desenha. É o que transforma "lista de números" em "objeto na GPU".

- **`QuadBatch`** (`mesh.py`) — junta vários retângulos 2D e desenha **todos de
  uma vez** (técnica de *batching*). Foi o que fez o HUD pular de ~21 para ~84
  FPS: em vez de um comando de desenho por letra, são só 2 por frame.

- **`Texture`** (`texture.py`) — carrega um PNG/JPG (com a Pillow), envia pra GPU
  e guarda num **cache** pra não recarregar a mesma imagem toda hora. Suporta
  *mipmap* (níveis menores pré-calculados, evitam serrilhado à distância).

- **`OrbitalCamera`** (`camera.py`) — guarda os ângulos da câmera e gera as
  matrizes `view_matrix()` e `proj_matrix()`. Gira suavemente para o lado do
  jogador da vez (sem teletransporte).

### `game/`

- **`Card`** (`card.py`) — dataclass com os dados de uma carta. A lista `CARDS`
  define as 5 cartas do jogo.
- **`Slot`** (`slot.py`) — uma das 5 zonas do campo. Sabe se tem carta, se está
  em ATK/DEF e cuida da animação suave de virar a carta.
- **`Duel`** (`duel.py`) — **o cérebro**: guarda o estado da partida (cartas dos
  dois lados, de quem é a vez, seleção, log, vencedor) e implementa **todas as
  regras** (selecionar, atacar, virar, passar, checar fim de jogo).
- **`Projectile` / `ProjectileSystem`** (`projectile.py`) — o "tiro" que viaja da
  carta atacante até o alvo e a **detecção de colisão** (quando chega perto,
  avisa o `Duel` para resolver o combate).
- **`Particle` / `ParticleSystem`** (`particle.py`) — os cubinhos neon que
  explodem no impacto e na vitória.

### `ui/`

- **`HUD`** (`hud.py`) — desenha toda a interface 2D com `QuadBatch` e projeção
  ortográfica: títulos, barras dos heróis, log, painel lateral, avisos de vez e
  tela de vitória. O texto é desenhado recortando letras de um **atlas de fonte**.

### Fluxo geral (o que acontece a cada frame, em `main.py`)

```
GAME LOOP (repete até fechar):
  1. calcula dt (tempo desde o último frame)
  2. limpa a tela
  3. duel.update(dt)        -> move projéteis (colisão) e partículas
  4. camera.face/update     -> gira a câmera pro lado da vez
  5. renderer.render_scene  -> desenha chão, heróis, cartas, tiros, partículas (3D)
  6. hud.render             -> desenha a interface (2D) por cima
  7. troca os buffers e lê eventos de mouse/teclado
```

O **input** (mouse/teclado) é tratado por *callbacks* registrados no GLFW
(`on_key`, `on_mouse`). O clique usa `glm.project` para descobrir qual carta na
tela está mais perto do cursor.

---

## 5. Como cada critério de avaliação foi atendido

Esta é a parte mais importante para a apresentação. Para cada critério: **o que
fizemos** e **onde está no código**.

### 🎲 Modelagem e Visualização (2,5)

- **Cena com vários objetos diferentes**, não um modelo único: chão, 10 cartas
  (caixas 3D texturizadas), 2 heróis (octaedros), projéteis e partículas (cubos).
- **Primitivas criadas manualmente** (sem importar modelo pronto): toda a
  geometria é gerada por código em `core/renderer.py`:
  - `_card_box_verts` → carta como **caixa 3D** (6 faces);
  - `_cube_verts` → **cubo** (heróis-projéteis-partículas);
  - `_octahedron_verts` → **octaedro** (o "Core"/herói), inclusive com cálculo
    das **normais por produto vetorial**;
  - `_floor_verts` → o chão.
- **Cores definidas manualmente** (player ciano, inimigo magenta) — ver as cores
  em `_render_cores` e `_render_slot`.
- **Transformações geométricas** para posicionar e mover tudo: as `modelMatrix`
  montadas com `glm.translate / rotate / scale` (ex.: heróis giram no eixo Y,
  cartas inclinam e viram, projéteis transladam+giram+escalam).

> Onde mostrar na banca: os geradores de geometria no topo de `renderer.py` e a
> montagem das `modelMatrix` em `_render_slot`/`_render_cores`.

### 🎮 Animação e Interação (2,0)

- **Movimento fluido (sem teletransporte):**
  - câmera gira por **interpolação** suave (`camera.update`);
  - cartas viram ATK/DEF de forma gradual (`Slot.update_rotation`);
  - heróis giram continuamente; projéteis viajam com velocidade constante.
- **Colisão:** `Projectile.update` (em `projectile.py`) detecta quando o tiro
  chega dentro do raio do alvo e dispara o combate. **Importante para a regra do
  trabalho:** a colisão é feita **na mão** (distância euclidiana), não por
  biblioteca.
- **Interatividade por mouse e teclado:** clique seleciona/ataca/vira cartas;
  teclas D/P/I/SPACE/ESC. Tratado nos callbacks de `main.py`.

> Onde mostrar: `Projectile.update` (colisão) e os callbacks `on_mouse`/`on_key`.

### 💡 Iluminação (2,0)

- **Modelo de iluminação de Phong**, calculado **por fragmento** (na GPU), com as
  três componentes: **ambiente + difusa + especular**. Está em
  `shaders/phong.frag.glsl`, `card.frag.glsl` e `floor.frag.glsl`.
- **Uma fonte de luz**, do tipo **luz pontual (point light)**. Ela funciona como
  uma **"headlight"**: acompanha a câmera (fica logo acima dela), então o lado que
  o jogador está olhando está sempre bem iluminado. Posição e cor controladas em
  `core/renderer.py` (`_update_light` / `_apply_light`).
- **Iluminação dinâmica:** como a câmera se move a cada frame, a luz se move
  junto e a iluminação dos objetos muda em tempo real.
- ⚠️ **Cuidado de terminologia na apresentação:** é **luz pontual**, não
  *spotlight* (não há cone de luz). E o lado escuro do octaedro é
  **auto-sombreamento do Phong** (o termo difuso), **não** uma sombra projetada
  (não há *shadow mapping* no projeto).

> Onde mostrar: o cálculo de Phong em `phong.frag.glsl` e o `_apply_light` no renderer.

### 🖼️ Texturas (2,0)

Usamos **mais de um tipo de mapeamento**, que é o que o critério pede:

1. **Mapeamento básico** de uma imagem inteira numa face: as **cartas**
   (`dragon.png`, `mago.png`, ...) e o **chão** (`arena-bg.jpg`).
2. **Atlas de textura (texture atlas):** o **texto do HUD**. Em vez de usar
   biblioteca de fonte, temos uma imagem com todas as letras (`font_atlas.png`)
   e, para cada caractere, recortamos só a célula correspondente via coordenadas
   UV (`HUD.draw_text`).
3. **Mapeamento procedural (sem imagem):** o **slot vazio** desenha a moldura
   calculando a borda a partir do próprio UV no `card.frag.glsl` (ramo
   `uHasTexture == 0`).
4. **Configuração de amostragem:** uso de **mipmap** e dos modos de *wrap*
   (`GL_CLAMP_TO_EDGE` vs `GL_REPEAT`) em `core/texture.py`.

> Onde mostrar: as texturas das cartas, e o `draw_text` recortando o atlas de fonte.

### 🛠️ Desenvolvimento e Criatividade (1,5)

- **Programação orientada a objetos** e **organização** clara em camadas
  (`core` = motor, `game` = regras, `ui` = interface) — ver seção 3.
- **Evolução entre sprints** (ver histórico do Git): migração do OpenGL antigo
  para o **Core Profile com shaders**, otimização do HUD com *batching*, lógica
  do segundo jogador, etc.
- **Criatividade:** tema cyberpunk com efeito de **scanline** animado nas cartas,
  **glitch** ao tomar dano, partículas neon e câmera que vira para o jogador da
  vez.

---

## 6. Regras técnicas do trabalho (conformidade)

| Regra exigida | Como o projeto cumpre |
|---|---|
| Somente **OpenGL moderno** + **Python** | OpenGL Core Profile com shaders GLSL `#version 460`; tudo em Python (PyOpenGL) |
| Janela/entrada com **GLFW** (preferência) | Usamos **GLFW** para janela e callbacks de mouse/teclado |
| **GLM** para matemática | Usamos `glm` para vetores e matrizes (view, projection, model) |
| Não substituir função da OpenGL por outro módulo | Geometria, texturas, **texto** (atlas próprio) e **colisão** (na mão) são feitos por nós; bibliotecas externas só fazem o que a OpenGL não cobre (abrir janela, carregar imagem do disco) |

---

## 7. Glossário rápido

- **Vértice:** um ponto da geometria (posição + normal + UV no nosso caso).
- **Normal:** vetor perpendicular à superfície; usado para calcular a luz.
- **UV / coordenada de textura:** par (0..1) que diz qual ponto da imagem cai no vértice.
- **VAO / VBO:** receita de leitura / bloco de dados dos vértices na GPU.
- **Uniform:** parâmetro global enviado da CPU para o shader (matrizes, luz, cor).
- **MVP:** Model × View × Projection, as três matrizes que levam um vértice do
  espaço do objeto até a tela.
- **Phong:** modelo de iluminação = ambiente + difusa + especular.
- **Point light:** fonte de luz que é um ponto e irradia para todas as direções.
- **Batching:** juntar muitos desenhos em um só comando para ganhar performance.
- **Atlas:** uma imagem que guarda várias imagens menores (aqui, as letras).
- **dt (delta-time):** tempo entre frames, usado para animações ficarem
  independentes do FPS.
