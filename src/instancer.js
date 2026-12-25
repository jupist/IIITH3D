// Instanced furniture (chairs, monitors, ceiling fans) shared by every building.
import * as THREE from 'three';
import { Geo, hex } from './geo.js';
import { U } from './textures.js'; import { shapes } from './furniture.js';
export class Instancer {
  constructor(mats) { this.mats = mats; this.lib = {}; const D = [.13, .13, .14], S = [.6, .62, .64];
    let g = new Geo(); g.box('paint', 0, .43, .0, .46, .06, .45, 0, hex('#26282c'), false); g.box('paint', 0, .55, .22, .44, .46, .045, 0, hex('#26282c'), false); for (const x of [-.19, .19]) for (const z of [-.18, .2]) g.box('paint', x, 0, z, .03, .43, .03, 0, D); for (const x of [-.19, .19]) g.box('paint', x, .43, .22, .03, .2, .03, 0, D); this.lib.chair = this.one(g);
    g = new Geo(); g.box('paint', 0, .12, -.02, .54, .33, .03, 0, D, false); g.box('paint', 0, 0, -.03, .2, .015, .16, 0, D); g.box('paint', 0, 0, -.045, .04, .16, .03, 0, D); g.box('paint', 0, 0, .3, .42, .018, .14, 0, [.2, .2, .21]); g.quad('paint', [-.25, .14, -.004], [.25, .14, -.004], [.25, .43, -.004], [-.25, .43, -.004], [.16, .3, .45]); this.lib.monitor = this.one(g);
    g = new Geo(); g.box('paint', 0, -.38, 0, .025, .38, .025, 0, S); g.cyl('paint', 0, -.5, 0, .1, .09, .13, 12, [.88, .87, .84]); for (let i = 0; i < 3; i++) { const a = i * 2.0944; g.box('paint', Math.cos(a) * .38, -.45, -Math.sin(a) * .38, .56, .012, .13, a, [.88, .87, .84], false); } this.lib.fan = this.one(g);
    const F = shapes(); for (const k in F) this.lib[k] = this.one(F[k]);
    this.mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .6, envMapIntensity: .7 }); this.fanMat = this.mat.clone(); this.fanMat.onBeforeCompile = s => { s.uniforms.uT = U.time; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', 'float an=uT*7.; vec3 transformed=vec3(position.x*cos(an)-position.z*sin(an),position.y,position.x*sin(an)+position.z*cos(an));'); };
  }
  one(g) { const d = g.b.paint, q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3)); q.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3)); q.setAttribute('color', new THREE.Float32BufferAttribute(d.c, 3)); q.setIndex(d.i); return q; }
  // chairs face -z in local space (the desk is ahead); monitors show their screen towards +z (the chair)
  make(k, list, im) { const mt = im ? (im['_' + k] ||= im.wrap(k === 'fan' ? this.fanMat : this.mat, k === 'fan' ? 'fan' : 'furn')) : k === 'fan' ? this.fanMat : this.mat, m = new THREE.InstancedMesh(this.lib[k], mt, list.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), one = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3(), sc = new THREE.Vector3(); list.forEach((c, i) => { M.compose(p.set(c[0], c[1], c[2]), Q.setFromAxisAngle(Y, c[3] === undefined ? i : c[3] + Math.PI), c[4] ? sc.set(c[4], 1, c[5]) : one); m.setMatrixAt(i, M); }); m.castShadow = false; m.receiveShadow = true; m.computeBoundingSphere(); m.name = k; return m; }
}
