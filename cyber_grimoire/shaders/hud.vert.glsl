#version 460

layout(location = 0) in vec2 a_pos;
layout(location = 1) in vec2 a_uv;
layout(location = 2) in vec4 a_color;

uniform mat4 projMatrix;   // projeção ortográfica 2D

out vec2 uv;
out vec4 color;

void main(){
    // HUD é 2D: a posição já vem em pixels de tela e só passa pela projeção
    // ortográfica (sem perspectiva, sem view/model). z=0 porque é plano.
    uv    = a_uv;
    color = a_color;
    gl_Position = projMatrix * vec4(a_pos, 0.0, 1.0);
}
