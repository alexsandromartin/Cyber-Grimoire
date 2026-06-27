#version 460

// Dados vindos do vertex shader
in vec3 fragPos;
in vec3 normal;

// Iluminação (uma fonte de luz) e material
uniform vec3  lightPos;     // posição da luz
uniform vec3  lightColor;   // cor da luz
uniform vec3  viewPos;      // posição da câmera (para o brilho especular)
uniform vec3  objectColor;  // cor base do objeto
uniform float ambient;      // intensidade da luz ambiente

out vec4 finalColor;

void main(){
    // ----- Modelo de iluminação de Phong: ambiente + difusa + especular -----
    // Vetores (todos normalizados = tamanho 1):
    vec3 N = normalize(normal);              // normal da superfície
    vec3 L = normalize(lightPos - fragPos);  // direção do ponto até a LUZ
    vec3 V = normalize(viewPos - fragPos);   // direção do ponto até a CÂMERA
    vec3 R = reflect(-L, N);                 // raio de luz refletido na superfície

    // Difusa: quanto a face está "de frente" pra luz. dot(N,L) é 1 se aponta
    // direto pra luz e 0 se está de lado. É o que faz um lado claro e outro escuro.
    float diff = max(dot(N, L), 0.0);
    // Especular: o brilho/reflexo. Quanto mais o reflexo R aponta pra câmera V,
    // mais forte. O expoente 32 controla o tamanho do brilho (maior = mais focado).
    float spec = pow(max(dot(V, R), 0.0), 32.0);

    // Cor final = ambiente (luz de base, nunca fica 100% preto)
    //           + difusa (cor do objeto iluminada) + especular (brilho branco).
    vec3 color = objectColor * ambient + lightColor * (diff * objectColor + spec * 0.5);
    finalColor = vec4(color, 1.0);
}
