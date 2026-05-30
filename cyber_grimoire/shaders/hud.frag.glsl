#version 330 core

in vec2 vTexCoord;
in vec4 vColor;

uniform sampler2D uTexture;
uniform int       uUseTexture;  // 0 = cor sólida, 1 = textura × cor

out vec4 FragColor;

void main() {
    if (uUseTexture == 1) {
        FragColor = texture(uTexture, vTexCoord) * vColor;
    } else {
        FragColor = vColor;
    }
}
