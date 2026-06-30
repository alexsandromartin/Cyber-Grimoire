#version 460

layout(location = 0) in vec3 a_pos;

uniform mat4 projMatrix;
uniform mat4 viewMatrix;
uniform mat4 modelMatrix;

void main(){
    gl_Position = projMatrix * viewMatrix * modelMatrix * vec4(a_pos, 1.0);
}
