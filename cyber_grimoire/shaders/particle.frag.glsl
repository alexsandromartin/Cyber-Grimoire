#version 460

uniform vec4 uColor;   // cor + transparência da partícula

out vec4 finalColor;

void main(){
    finalColor = uColor;
}
