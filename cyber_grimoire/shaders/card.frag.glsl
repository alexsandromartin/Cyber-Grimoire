#version 330 core

in vec2 vTexCoord;

uniform sampler2D uTexture;
uniform int       uHasTexture;   // 1 = carta com imagem, 0 = slot vazio
uniform vec4      uTint;         // (1,1,1,1) ATK | (0.55,0.55,0.7,1) DEF | borda: cor neon
uniform vec3      uBorderColor;  // cor do neon da borda
uniform float     uScanlineY;    // posição normalizada 0..1 da scanline animada

out vec4 FragColor;

void main() {
    float border = 0.04;
    bool at_edge = vTexCoord.x < border || vTexCoord.x > 1.0 - border ||
                   vTexCoord.y < border || vTexCoord.y > 1.0 - border;

    vec4 color;
    if (uHasTexture == 1) {
        color = texture(uTexture, vTexCoord) * uTint;

        // scanline
        float dist = abs(vTexCoord.y - uScanlineY);
        if (dist < 0.012 && !at_edge) {
            color.rgb += vec3(0.35);
        }

        // neon border
        if (at_edge) {
            color = mix(color, vec4(uBorderColor, 1.0), 0.85);
        }
    } else {
        // slot vazio: apenas borda neon suave
        if (at_edge) {
            color = vec4(uBorderColor, 0.5);
        } else {
            color = vec4(0.0);
        }
    }

    FragColor = color;
}
