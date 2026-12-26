const noise = `
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fbm3(vec2 p){ return .5*vn(p) + .25*vn(p*2.03+17.1) + .125*vn(p*4.12+51.8); }
float fbm(vec2 p){ float a = .5, s = 0.; for(int i=0;i<5;i++){ s += a*vn(p); p = p*2.03 + 17.1; a *= .5; } return s; }
`;
// Небо с фото, ниже горизонта море: считаем точку на воде, рябь и отражение того же неба.
export const skyFrag = `
varying vec3 vD; uniform sampler2D uSky; uniform float uTime;
${noise}
vec3 sky(vec3 d){
  float a = atan(d.z, d.x); a = a > PI*.5 ? PI - a : (a < -PI*.5 ? -PI - a : a);
  return textureLod(uSky, vec2(.5 + a / PI, clamp(asin(clamp(d.y, 0., 1.)) / (PI*.5), .003, .997)), 0.).rgb;
}
void main(){
  vec3 d = normalize(vD), c;
  if (d.y > 0.) c = sky(d);
  else {
    float t = 40. / max(-d.y, .0008); vec2 p = d.xz * t; float far = exp(-t * .0011);
    vec2 q = p * .055 + vec2(uTime*.10, uTime*.05), r = p * .19 - vec2(uTime*.16, -uTime*.11), w = p * .6 + vec2(-uTime*.3, uTime*.35);
    float e = .35;
    float n0 = fbm3(q) + .34*vn(r) + .16*vn(w);
    float nx = fbm3(q+vec2(e*.3,0.)) + .34*vn(r+vec2(e,0.)) + .16*vn(w+vec2(e*2.,0.));
    float nz = fbm3(q+vec2(0.,e*.3)) + .34*vn(r+vec2(0.,e)) + .16*vn(w+vec2(0.,e*2.));
    vec3 n = normalize(vec3((n0-nx)*(.18+.5*far), 1., (n0-nz)*(.18+.5*far)));
    vec3 rd = reflect(d, n); rd.y = abs(rd.y) + .012;
    float fr = .04 + .96 * pow(1. - max(dot(-d, n), 0.), 5.);
    c = mix(vec3(.010, .013, .035), sky(normalize(rd)) * .82, clamp(fr, 0., 1.));
    c = mix(c, sky(vec3(d.x, .012, d.z)) * .72, smoothstep(2500., 26000., t) * .75);
  }
  gl_FragColor = vec4(c * .46, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`.replace('varying vec3 vD;', '#include <common>\nvarying vec3 vD;');

// Картинка в телевизоре: ночные горы, луна, туман. Рисуется формулой, видеофайл не нужен.
export const tvGlsl = `${noise}
vec3 tvPicture(vec2 uv, float t, float on){
  if (on < .002) return vec3(0.);
  vec2 p = vec2(uv.x * 1.77, uv.y); 
  vec3 c = mix(vec3(.10,.22,.42), vec3(.008,.022,.075), smoothstep(.25, 1., uv.y));
  float st = h21(floor(p*150.)); c += step(.9965, st) * (.5+.5*sin(t*1.5+st*900.)) * smoothstep(.45,.8,uv.y);
  float m = length(p - vec2(1.28,.76)); c += vec3(.95,.97,1.) * smoothstep(.062,.058,m) * (.8+.25*fbm(p*22.)) + vec3(.20,.32,.5)*exp(-m*5.5);
  for (int i = 0; i < 5; i++){
    float f = float(i), x = p.x*(1.3+f*.55) + t*(.006+.007*f) + f*7.3;
    float h = .60 - f*.115 + (fbm(vec2(x*1.5, f*3.))-.5)*(.46-f*.045) + .035*abs(vn(vec2(x*9., f))-.5);
    float k = smoothstep(h+.003, h-.003, uv.y);
    vec3 g = mix(vec3(.12,.24,.42), vec3(.006,.016,.035), f/4.);
    g += vec3(.10,.17,.27) * smoothstep(h-.02, h-.24, uv.y) * (1.-f*.17) * (.5+fbm(vec2(p.x*2.2 - t*.03, uv.y*5.+f)));
    if (i < 2) g += vec3(.35,.45,.55) * smoothstep(.05, 0., h-uv.y) * smoothstep(.52,.72,uv.y + .1*fbm(p*20.));
    c = mix(c, g, k);
  }
  float open = smoothstep(.0, .55, on), line = smoothstep(open*.52+.004, open*.52-.004, abs(uv.y-.5)) * step(abs(uv.x-.5), .5*smoothstep(0.,.25,on));
  return (c * .9 + vec3(.7,.85,1.) * (1.-smoothstep(.2,1.,on)) * 1.2) * line;
}`;
