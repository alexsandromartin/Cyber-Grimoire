#version 460

in vec2 uv;
in vec3 fragPos;
in vec3 normal;

uniform sampler2D uTexture;
uniform vec4      uTint;

uniform vec3      lightPos;
uniform vec3      lightColor;
uniform vec3      viewPos;
uniform float     ambient;

out vec4 finalColor;

void main(){
    vec4 tex = texture(uTexture, uv) * uTint;

    // Iluminação de Phong sobre a textura do chão
    vec3 N = normalize(normal);
    vec3 L = normalize(lightPos - fragPos);
    vec3 V = normalize(viewPos - fragPos);
    vec3 R = reflect(-L, N);
    float diff = max(dot(N, L), 0.0);
    float spec = pow(max(dot(V, R), 0.0), 16.0);

    vec3 color = tex.rgb * ambient + lightColor * (diff * tex.rgb + spec * 0.2);
    finalColor = vec4(color, tex.a);
}
