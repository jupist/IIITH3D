// Two-layer sun shadows. Fixed things are drawn into a cached map that is only refreshed when the sun or the covered area moves;
// each frame copies that map and draws just the moving things over it. Same resolution and softness, a fraction of the work.
import * as THREE from 'three';
// smooth 5x5 tent filter (nine hardware-filtered taps) in place of three.js's five noisy ones: soft edges without speckle
{ const k = 'shadowmap_pars_fragment', src = THREE.ShaderChunk[k], out = src.replace(/shadow = \(\s*texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( 0, 5, phi \)[\s\S]*?\* 0\.2;/, `
	vec2 tq = shadowCoord.xy * shadowMapSize, tb = floor( tq + .5 ), tf = tq + .5 - tb; tb -= .5;
	vec2 w0 = 4. - 3. * tf, w2 = 1. + 3. * tf, o0 = ( 3. - 2. * tf ) / w0 - 2., o1 = ( 3. + tf ) / 7., o2 = tf / w2 + 2.;
	#define TAP( a, b ) texture( shadowMap, vec3( ( tb + vec2( a, b ) ) / shadowMapSize, shadowCoord.z ) )
	shadow = ( w0.y * ( w0.x * TAP( o0.x, o0.y ) + 7. * TAP( o1.x, o0.y ) + w2.x * TAP( o2.x, o0.y ) ) + 7. * ( w0.x * TAP( o0.x, o1.y ) + 7. * TAP( o1.x, o1.y ) + w2.x * TAP( o2.x, o1.y ) ) + w2.y * ( w0.x * TAP( o0.x, o2.y ) + 7. * TAP( o1.x, o2.y ) + w2.x * TAP( o2.x, o2.y ) ) ) / 144.;
	#undef TAP`); if (out === src) console.warn('shadow filter not applied'); THREE.ShaderChunk[k] = out; }
export class Shadows {
  constructor(R, sky, scene, forest) { this.R = R; this.sky = sky; this.scene = scene; this.forest = forest; this.dirty = true; this.fixed = new THREE.Object3D(); this.moving = new THREE.Object3D(); this.n = 0; const sm = R.shadowMap, draw = sm.render.bind(sm), sun = sky.sun; sun.shadow.autoUpdate = false;
    sm.render = (lights, sc, cam) => { if (sc !== scene || !lights.includes(sun)) return; const S = sun.shadow; if (this.dirty || !this.cache) { this.dirty = false; this.n++; forest.fillShadow(sun.target.position, sky.ext); this.sort(); S.needsUpdate = true; draw([sun], this.fixed, cam); this.keep(S.map); } S.needsUpdate = true; const c = R.clear; R.clear = () => this.copy(this.cache, S.map); draw([sun], this.moving, cam); R.clear = c; }; }
  sort() { const f = [], m = []; for (const o of this.scene.children) if (o.name !== 'forest') (o.userData.moves ? m : f).push(o); f.push(this.forest.shadow); this.fixed.children = f; this.moving.children = m; }
  fb(t) { return this.R.properties.get(t).__webglFramebuffer; }
  keep(map) { if (!this.cache || this.cache.width !== map.width) { this.cache?.dispose(); const t = this.cache = new THREE.WebGLRenderTarget(map.width, map.height); t.depthTexture = new THREE.DepthTexture(map.width, map.height, THREE.UnsignedIntType); t.depthTexture.format = THREE.DepthFormat; this.R.initRenderTarget(t); } this.copy(map, this.cache); }
  copy(a, b) { const g = this.R.getContext(), s = this.R.state; s.bindFramebuffer(g.READ_FRAMEBUFFER, this.fb(a)); s.bindFramebuffer(g.DRAW_FRAMEBUFFER, this.fb(b)); s.setScissorTest(false); g.blitFramebuffer(0, 0, a.width, a.height, 0, 0, b.width, b.height, g.DEPTH_BUFFER_BIT, g.NEAREST); s.bindFramebuffer(g.READ_FRAMEBUFFER, null); }
}
