#version 330 core

in vec2 vTexCoord;

uniform sampler2D uTexture;
uniform vec4      uColor;
uniform int       uUseTexture;  // 0 = cor sólida, 1 = textura modulada pela cor

out vec4 FragColor;

void main() {
    if (uUseTexture == 1) {
        vec4 tex = texture(uTexture, vTexCoord);
        FragColor = tex * uColor;
    } else {
        FragColor = uColor;
    }
}
