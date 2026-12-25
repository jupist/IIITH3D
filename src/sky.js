// Sky dome, sun/moon, shadows, image-based light and time of day.
import * as THREE from 'three';
import { U } from './textures.js';
import { H as TH } from './terrain.js';
const VS = `varying vec3 vD; void main(){ vD=normalize(position); vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`;
const FS = `varying vec3 vD; uniform vec3 uSun; uniform float uT,uCloud; uniform float uEnv;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);} float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);} float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+17.;a*=.5;}return s;}
void main(){ vec3 d=normalize(vD); float up=max(d.y,0.); float el=uSun.y; float day=smoothstep(-.12,.22,el), gold=smoothstep(-.18,.02,el)*(1.-smoothstep(.05,.38,el)); float sd=max(dot(d,uSun),0.);
 vec3 zen=mix(vec3(.004,.007,.02),vec3(.115,.27,.62),day), hor=mix(vec3(.018,.022,.04),vec3(.62,.72,.82),day);
 vec3 c=mix(hor,zen,pow(up,.46)); vec3 wa=vec3(1.,.42,.14); c=mix(c,mix(wa,vec3(.55,.28,.42),up*1.6),gold*pow(1.-up,3.)*(.32+.68*pow(sd,2.))*.95);
 c+=vec3(1.,.82,.58)*pow(sd,9.)*.16*day+vec3(1.,.55,.25)*pow(sd,5.)*.35*gold;
 if(d.y>.015){ vec2 q=d.xz/(d.y+.13); float f=fb(q*.95+uT*.004)*.62+fb(q*2.7-uT*.006)*.38; float k=smoothstep(uCloud,uCloud+.26,f)*smoothstep(.015,.16,d.y); float sh=fb(q*.95+uSun.xz*.22+uT*.004); vec3 cc=mix(vec3(.022,.026,.042),mix(vec3(.62,.66,.72),vec3(1.12,1.09,1.05),smoothstep(.72,.36,sh)),day); cc=mix(cc,vec3(1.1,.5,.25)*(.55+pow(sd,2.)),gold*.75); c=mix(c,cc,k*.86); }
 c+=(1.-uEnv)*vec3(1.,.93,.8)*smoothstep(.99965,.99985,sd)*18.*smoothstep(-.03,.03,el);
 float st=step(.9975,h(floor(d.xz/(d.y+.4)*260.)))*(1.-day)*step(.05,d.y); c+=vec3(st)*.7*h(floor(d.xz*333.));
 vec3 md=normalize(vec3(-uSun.x,abs(uSun.y)+.35,-uSun.z)); c+=(1.-uEnv)*(1.-day)*vec3(.9,.93,1.)*smoothstep(.99955,.9997,dot(d,md))*2.2;
 if(d.y<0.) c=mix(c,mix(vec3(.01),vec3(.22,.2,.15),day),smoothstep(0.,-.12,d.y));
 if(uEnv>.5){ float g=dot(c,vec3(.3,.55,.15)); c=mix(vec3(g)*vec3(1.05,1.,.93),c,.38); }
 gl_FragColor=vec4(c,1.); 
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`;
export class SkySystem {
  constructor(scene, renderer, q) {
    this.scene = scene; this.r = renderer; const mk = env => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, uniforms: { uSun: { value: new THREE.Vector3() }, uT: { value: 0 }, uCloud: { value: .5 }, uEnv: { value: env } }, side: THREE.BackSide, depthWrite: false, toneMapped: env < .5 });
    this.mat = mk(0); this.envMat = mk(1); const g = new THREE.SphereGeometry(1, 48, 32); this.dome = new THREE.Mesh(g, this.mat); this.dome.scale.setScalar(1000); this.dome.frustumCulled = false; this.dome.renderOrder = -10; scene.add(this.dome);
    this.envScene = new THREE.Scene(); const e = new THREE.Mesh(g, this.envMat); e.scale.setScalar(50); this.envScene.add(e); this.pm = new THREE.PMREMGenerator(renderer);
    this.sun = new THREE.DirectionalLight('#fff', 3); this.sun.castShadow = true; const s = this.sun.shadow; s.mapSize.set(q.shadow, q.shadow); this.ext = q.shadowExt; s.camera.left = s.camera.bottom = -this.ext; s.camera.right = s.camera.top = this.ext; s.camera.near = 1; s.camera.far = 460; s.bias = -.00025; s.normalBias = .06; s.radius = 2.2; scene.add(this.sun, this.sun.target);
    this.hemi = new THREE.HemisphereLight('#bcd4ee', '#6b5a40', .5); scene.add(this.hemi); scene.fog = new THREE.FogExp2('#c4d3dd', .0011); this.dir = new THREE.Vector3(); this.set(15.2);
  }
  set(h) { // Hyderabad, 17.4 N, late December declination
    this.h = h; const la = 17.45 * Math.PI / 180, de = -23.4 * Math.PI / 180, H = (h - 12.25) * 15 * Math.PI / 180, sy = Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(H), e = -Math.cos(de) * Math.sin(H), n = Math.sin(de) * Math.cos(la) - Math.cos(de) * Math.cos(H) * Math.sin(la);
    this.dir.set(e, sy, -n).normalize(); const el = this.dir.y, day = THREE.MathUtils.smoothstep(el, -.1, .18), low = 1 - THREE.MathUtils.smoothstep(el, .02, .42); this.day = day; U.night.value = 1 - THREE.MathUtils.smoothstep(el, -.06, .1);
    for (const m of [this.mat, this.envMat]) m.uniforms.uSun.value.copy(this.dir); const c = new THREE.Color('#fff1da').lerp(new THREE.Color('#ff9a4d'), low * low);
    if (el > -.03) { this.L = this.dir.clone(); if (this.L.y < .06) this.L.y = .06; this.sun.color.copy(c); this.sun.intensity = 4.9 * THREE.MathUtils.smoothstep(el, -.03, .2); } else { this.L = new THREE.Vector3(-this.dir.x, Math.abs(el) + .35, -this.dir.z); this.sun.color.set('#9db4e0'); this.sun.intensity = .22; } this.L.normalize();
    this.hemi.intensity = .3 + .2 * day; this.hemi.color.set('#bcd4ee').lerp(new THREE.Color('#33415f'), 1 - day); this.scene.fog.color.set('#0b0f18').lerp(new THREE.Color('#c3d0d8').lerp(new THREE.Color('#e0ab80'), low * .7), day); this.scene.environmentIntensity = .24 + .54 * day; this.dirty = true;
  }
  update(cam, t) {
    this.mat.uniforms.uT.value = t; this.dome.position.copy(cam.position); this.dome.updateMatrixWorld(); if (this.dirty) { this.dirty = false; const o = this.rt; this.envMat.uniforms.uT.value = t; this.rt = this.pm.fromScene(this.envScene, 0, .1, 100); this.scene.environment = this.rt.texture; if (o) o.dispose(); }
    // texel-snapped shadow box pushed ahead of the viewer
    const f = new THREE.Vector3(); cam.getWorldDirection(f); f.y = 0; f.normalize(); const p = cam.position.clone().addScaledVector(f, this.ext * .5); p.y = 0; if (this.at && this.at.distanceTo(p) < this.ext * .2 && this.lastL.dot(this.L) > .9999985) return; (this.at ||= new THREE.Vector3()).copy(p); (this.lastL ||= new THREE.Vector3()).copy(this.L); if (this.shadows) this.shadows.dirty = true; const tx = this.ext * 2 / this.sun.shadow.mapSize.x, r = new THREE.Vector3(0, 1, 0).cross(this.L).normalize(), u = this.L.clone().cross(r); p.y = TH(p.x, p.z); const a = Math.round(p.dot(r) / tx) * tx, b = Math.round(p.dot(u) / tx) * tx, c = p.dot(this.L); p.set(0, 0, 0).addScaledVector(r, a).addScaledVector(u, b).addScaledVector(this.L, c); this.sun.target.position.copy(p); this.sun.position.copy(p).addScaledVector(this.L, 220); this.sun.target.updateMatrixWorld(); this.sun.updateMatrixWorld();
  }
}
