#version 330 core

in vec2 vTexCoord;

uniform sampler2D uTexture;
uniform int       uHasTexture;   // 1 = carta com imagem, 0 = slot vazio
uniform vec4      uTint;         // Multiplicador de estado (ATK / DEF)
uniform vec3      uBorderColor;  // Cor usada apenas se o slot estiver vazio
uniform float     uScanlineY;    // Posição animada em tempo real da scanline

out vec4 FragColor;

void main() {
    vec4 color;

    if (uHasTexture == 1) {
        // Carrega a textura completa da carta (imagem + bordas + tipografia nativa)
        color = texture(uTexture, vTexCoord) * uTint;


        // Efeito de Scanline Digital passando sobre a imagem da carta
        float dist = abs(vTexCoord.y - uScanlineY);
        if (dist < 0.012) {
            // Adiciona um feixe luminoso linear cibernético horizontal
            color.rgb += vec3(0.25) * color.a; 
        }
    } else {
        // Slot inteiramente vazio: desenha uma moldura neon minimalista no espaço
        float border = 0.03;
        bool at_edge = vTexCoord.x < border || vTexCoord.x > 1.0 - border ||
                       vTexCoord.y < border || vTexCoord.y > 1.0 - border;
                       
        if (at_edge) {
            color = vec4(uBorderColor, 0.4);
        } else {
            color = vec4(0.0, 0.0, 0.0, 0.0);
        }
    }

    // Se o pixel for transparente nas quinas da carta, descarta ou preserva alpha corretamente
    if (color.a < 0.05) {
        discard;
    }

    FragColor = color;
}