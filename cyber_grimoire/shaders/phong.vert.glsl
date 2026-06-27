#version 460

// Atributos dos vértices
layout(location = 0) in vec3 a_pos;     // posição
layout(location = 1) in vec3 a_normal;  // normal (para a iluminação)

// Matrizes
uniform mat4 projMatrix;    // projeção
uniform mat4 viewMatrix;    // câmera
uniform mat4 modelMatrix;   // transformação local do objeto

// Dados enviados ao fragment shader
out vec3 fragPos;   // posição do fragmento no mundo
out vec3 normal;    // normal no mundo

void main(){
    // Posição do vértice no mundo (pra iluminação usar no fragment shader).
    fragPos = vec3(modelMatrix * vec4(a_pos, 1.0));
    // Normal rotacionada pro mundo (só a parte 3x3 da model, sem translação).
    normal  = mat3(modelMatrix) * a_normal;
    // Posição final na tela = projeção × view × model × vértice (MVP).
    gl_Position = projMatrix * viewMatrix * modelMatrix * vec4(a_pos, 1.0);
}
