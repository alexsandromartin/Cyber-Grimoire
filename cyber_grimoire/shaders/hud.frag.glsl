#version 460

in vec2 uv;
in vec4 color;

uniform sampler2D uTexture;
uniform int       uUseTexture;   // 0 = cor sólida, 1 = textura (texto) × cor

out vec4 finalColor;

void main(){
    if (uUseTexture == 1) {
        finalColor = texture(uTexture, uv) * color;
    } else {
        finalColor = color;
    }
}
