#version 460

// Partícula é o shader mais simples: só precisa da posição (não tem luz nem
// textura), então nem manda normal/uv pro fragment shader.
layout(location = 0) in vec3 a_pos;

uniform mat4 projMatrix;
uniform mat4 viewMatrix;
uniform mat4 modelMatrix;

void main(){
    // Só a posição final na tela (MVP). A cor vem direto do uniform no frag.
    gl_Position = projMatrix * viewMatrix * modelMatrix * vec4(a_pos, 1.0);
}
