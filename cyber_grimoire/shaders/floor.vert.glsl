#version 460

layout(location = 0) in vec3 a_pos;
layout(location = 1) in vec3 a_normal;
layout(location = 2) in vec2 a_uv;

uniform mat4 projMatrix;
uniform mat4 viewMatrix;
uniform mat4 modelMatrix;

out vec2 uv;
out vec3 fragPos;
out vec3 normal;

void main(){
    // Igual aos outros vertex shaders: passa posição/normal no mundo + UV pro
    // fragment shader, e calcula a posição final na tela (MVP).
    fragPos = vec3(modelMatrix * vec4(a_pos, 1.0));
    normal  = mat3(modelMatrix) * a_normal;
    uv      = a_uv;
    gl_Position = projMatrix * viewMatrix * modelMatrix * vec4(a_pos, 1.0);
}
