#version 330 core

uniform vec4 uColor;  // rgb + alpha

out vec4 FragColor;

void main() {
    FragColor = uColor;
}
