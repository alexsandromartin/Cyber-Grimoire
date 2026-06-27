#version 460

in vec2 uv;
in vec3 fragPos;
in vec3 normal;

uniform sampler2D uTexture;
uniform int       uHasTexture;   // 1 = carta com imagem, 0 = slot vazio
uniform vec4      uTint;         // multiplica a cor (estado ATK/DEF)
uniform vec3      uBorderColor;  // cor da moldura (slot vazio)
uniform float     uScanlineY;    // posição animada da linha de varredura

uniform vec3      lightPos;
uniform vec3      lightColor;
uniform vec3      viewPos;
uniform float     ambient;

out vec4 finalColor;

// Iluminação de Phong aplicada sobre a cor da textura
vec3 phong(vec3 base){
    vec3 N = normalize(normal);
    vec3 L = normalize(lightPos - fragPos);
    vec3 V = normalize(viewPos - fragPos);
    vec3 R = reflect(-L, N);
    float diff = max(dot(N, L), 0.0);
    float spec = pow(max(dot(V, R), 0.0), 24.0);
    return base * ambient + lightColor * (diff * base + spec * 0.4);
}

void main(){
    vec4 color;

    if (uHasTexture == 1) {
        // CARTA COM IMAGEM: amostra a textura no UV e aplica a iluminação.
        color = texture(uTexture, uv) * uTint;
        color.rgb = phong(color.rgb);

        // Linha de varredura: uma faixa clara que sobe/desce na carta (efeito
        // "scanline" estilo cyberpunk). uScanlineY é animado lá no Python.
        float dist = abs(uv.y - uScanlineY);
        if (dist < 0.012) {
            color.rgb += vec3(0.25) * color.a;
        }
    } else {
        // SLOT VAZIO: sem textura. Desenhamos uma moldura na mão usando o próprio
        // UV pra detectar a borda (mapeamento procedural, sem imagem).
        float border = 0.03;
        bool edge = uv.x < border || uv.x > 1.0 - border ||
                    uv.y < border || uv.y > 1.0 - border;
        color = edge ? vec4(uBorderColor, 0.4) : vec4(0.0);
    }

    // Descarta pixels quase transparentes (não pinta, não entra no depth buffer).
    if (color.a < 0.05) discard;
    finalColor = color;
}
