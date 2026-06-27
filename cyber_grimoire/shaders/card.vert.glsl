#version 460

// Atributos dos vértices
layout(location = 0) in vec3 a_pos;     // posição
layout(location = 1) in vec3 a_normal;  // normal
layout(location = 2) in vec2 a_uv;      // coordenada de textura

// Matrizes
uniform mat4 projMatrix;
uniform mat4 viewMatrix;
uniform mat4 modelMatrix;

// Saídas para o fragment shader (são interpoladas entre os vértices)
out vec2 uv;
out vec3 fragPos;
out vec3 normal;

void main(){
    // fragPos = posição do vértice já no MUNDO (só modelMatrix). O fragment
    // shader precisa disso pra calcular a direção da luz na iluminação.
    fragPos = vec3(modelMatrix * vec4(a_pos, 1.0));
    // A normal também vai pro espaço do mundo (mat3 = parte de rotação da model).
    normal  = mat3(modelMatrix) * a_normal;
    uv      = a_uv;
    // gl_Position = posição final na tela. É a famosa multiplicação MVP:
    // projeção × view × model × vértice (lê da direita pra esquerda).
    gl_Position = projMatrix * viewMatrix * modelMatrix * vec4(a_pos, 1.0);
}
