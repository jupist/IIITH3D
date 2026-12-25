// HDR pipeline: scene -> depth-only ambient occlusion -> bloom -> filmic output. AO works from depth, so nothing is drawn twice.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
const V = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
const mat = (f, u) => new THREE.ShaderMaterial({ vertexShader: V, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false, toneMapped: false });
export class Post {
  constructor(r, scene, cam, q) { this.r = r; this.s = scene; this.c = cam; this.q = q; const H = THREE.HalfFloatType;
    this.a = new THREE.WebGLRenderTarget(4, 4, { type: H, samples: q.msaa }); this.a.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType); this.b = new THREE.WebGLRenderTarget(4, 4, { type: H, depthBuffer: false }); this.o1 = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }); this.o2 = this.o1.clone();
    const px = { value: new THREE.Vector2() }, iP = { value: new THREE.Matrix4() }, P = { value: new THREE.Matrix4() }; this.u = { px, iP, P };
    const pos = 'uniform sampler2D tD; uniform mat4 iP; vec3 vp(vec2 u){ vec4 p=iP*vec4(u*2.-1.,texture2D(tD,u).x*2.-1.,1.); return p.xyz/p.w; }';
    this.ao = new FullScreenQuad(mat(`varying vec2 vUv; uniform vec2 px; uniform mat4 P; ${pos}
      void main(){ vec3 p=vp(vUv); if(-p.z>140.){ gl_FragColor=vec4(1.); return; } vec3 l=p-vp(vUv-vec2(px.x,0.)),r=vp(vUv+vec2(px.x,0.))-p,d=p-vp(vUv-vec2(0.,px.y)),u=vp(vUv+vec2(0.,px.y))-p; vec3 dx=abs(l.z)<abs(r.z)?l:r, dy=abs(d.z)<abs(u.z)?d:u; vec3 n=normalize(cross(dx,dy));
      float a0=6.2831*fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), R=.85, o=0.; float s=min(R*P[1][1]*.5/-p.z,.16); vec2 asp=vec2(P[0][0]/P[1][1],1.);
      for(int i=0;i<14;i++){ float f=(float(i)+.5)/14.; float a=a0+float(i)*2.39996; vec2 q=vUv+vec2(cos(a),sin(a))*asp*s*f; vec3 v=vp(q)-p; float d2=dot(v,v), c=dot(v,n)-.02-.0015*-p.z; o+=max(c,0.)/(d2+.03)*smoothstep(R*R,0.,d2)*sqrt(d2+.01); }
      float k=clamp(1.-o*2.1/14.*1.5,0.,1.); gl_FragColor=vec4(mix(k,1.,smoothstep(70.,140.,-p.z))); }`, { tD: { value: this.a.depthTexture }, px, iP, P }));
    this.bl = new FullScreenQuad(mat(`varying vec2 vUv; uniform sampler2D tA; uniform vec2 px,dir; ${pos} void main(){ float z=vp(vUv).z,s=0.,w=0.; for(int i=-3;i<=3;i++){ vec2 q=vUv+dir*px*float(i)*2.; float k=exp(-abs(vp(q).z-z)*6./(1.+.1*abs(z)))*exp(-float(i*i)*.12); s+=texture2D(tA,q).r*k; w+=k; } gl_FragColor=vec4(s/w); }`, { tD: { value: this.a.depthTexture }, tA: { value: null }, px, iP, dir: { value: new THREE.Vector2() } }));
    this.cp = new FullScreenQuad(mat('varying vec2 vUv; uniform sampler2D tC,tA; void main(){ vec4 c=texture2D(tC,vUv); float a=texture2D(tA,vUv).r; c.rgb*=mix(vec3(a),vec3(1.),.12+.1*vec3(1.,.6,.4)*(1.-a)); gl_FragColor=vec4(min(c.rgb,vec3(60.)),1.); }', { tC: { value: this.a.texture }, tA: { value: null } }));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .13, .5, 1.6); this.bloom.renderToScreen = false;
    this.out = new FullScreenQuad(mat(`varying vec2 vUv; uniform sampler2D tC; uniform float ex,uT; vec3 aces(vec3 v){ const mat3 A=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777),B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); v=A*v; v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.432951)+.238081); return clamp(B*v,0.,1.); }
      void main(){ vec3 c=texture2D(tC,vUv).rgb*ex/.6; c=aces(c); c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,1.1); vec2 q=vUv-.5; c*=1.-dot(q,q)*.3; c+=(fract(sin(dot(gl_FragCoord.xy+fract(uT)*61.,vec2(12.9898,78.233)))*43758.5)-.5)/170.; gl_FragColor=vec4(c,1.); }`, { tC: { value: null }, ex: { value: 1 }, uT: { value: 0 } })); }
  size(w, h, pr) { const W = Math.floor(w * pr), H = Math.floor(h * pr); this.a.setSize(W, H); this.b.setSize(W, H); const f = this.q.aoFull ? 1 : 2; this.o1.setSize(W / f | 0, H / f | 0); this.o2.setSize(W / f | 0, H / f | 0); this.bloom.setSize(W, H); this.u.px.value.set(1 / W, 1 / H); }
  quad(q, t) { this.r.setRenderTarget(t); q.render(this.r); }
  render(ex, t) { const r = this.r; r.toneMapping = THREE.NoToneMapping; r.setRenderTarget(this.a); r.render(this.s, this.c); this.calls = r.info.render.calls; this.tris = r.info.render.triangles; this.u.P.value.copy(this.c.projectionMatrix); this.u.iP.value.copy(this.c.projectionMatrixInverse); let cur = this.a;
    if (this.q.ao) { this.quad(this.ao, this.o1); const b = this.bl.material.uniforms; b.tA.value = this.o1.texture; b.dir.value.set(1, 0); this.quad(this.bl, this.o2); b.tA.value = this.o2.texture; b.dir.value.set(0, 1); this.quad(this.bl, this.o1); this.cp.material.uniforms.tA.value = this.o1.texture; this.quad(this.cp, this.b); cur = this.b; }
    if (this.q.bloom) this.bloom.render(r, null, cur, 0, false); const o = this.out.material.uniforms; o.tC.value = cur.texture; o.ex.value = ex; o.uT.value = t; this.quad(this.out, null); }
}
