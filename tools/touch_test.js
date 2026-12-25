// Phone walking stick, tried with simulated touches. In the dev page: (import('/tools/touch_test.js')).default()
// It keeps its own clock and steps the controller at 60 Hz, so it works in a background tab too.
export default function run() {
  const { pl, ui } = window.W, cv = ui.A.cv, out = [], keep = { x: pl.p.x, z: pl.p.z, yaw: pl.yaw, turn: pl.turn, on: pl.on, st: ui.started }; ui.started = true; pl.on = true; const own = Object.getOwnPropertyDescriptor(performance, 'now'); let clock = performance.now() + 5000; performance.now = () => clock; pl.fly = false; pl.k = {}; const wait = ms => { for (let i = 0; i < Math.round(ms * .06); i++) { clock += 1000 / 60; pl.update(1 / 60); } }, T = (id, x, y) => new Touch({ identifier: id, target: cv, clientX: x, clientY: y }), fire = (n, ...t) => cv.dispatchEvent(new TouchEvent(n, { changedTouches: t, touches: t, cancelable: true, bubbles: true }));
  const X = innerWidth * .2, Y = innerHeight * .7, deg = a => +(a * 57.2958).toFixed(1), ok = (n, c, v) => out.push([c ? 'ok' : 'FAIL', n, v]);
  const go = (dx, dy, ms, drag) => { pl.to(-24, -128, 0); pl.tr = 0; wait(60); const a = pl.yaw, p = pl.p.clone(); fire('touchstart', T(1, X, Y)); fire('touchmove', T(1, X + dx, Y + dy)); if (drag) { const x = innerWidth * .7; fire('touchstart', T(2, x, Y)); for (let i = 1; i <= 18; i++) { fire('touchmove', T(2, x + drag * i / 18, Y)); wait(50); } fire('touchend', T(2, x + drag, Y)); } else wait(ms); const v = pl.v.clone(), y = pl.yaw; fire('touchend', T(1, X + dx, Y + dy)); wait(350); const late = pl.yaw; wait(200); return { turn: deg(y - a), moved: +p.distanceTo(pl.p).toFixed(2), off: deg(Math.atan2(Math.sin(Math.atan2(-v.x, -v.z) - y), Math.cos(Math.atan2(-v.x, -v.z) - y))), drift: deg(pl.yaw - late) }; };
  pl.turn = true; let r = go(0, -50, 700); ok('straight ahead keeps the view still', Math.abs(r.turn) < 1 && r.moved > 1, r);
  r = go(37, -37, 900); ok('up and right turns right and walks', r.turn < -20 && r.moved > 1 && Math.abs(r.off) < 35, r);
  r = go(-37, -37, 900); ok('up and left turns left', r.turn > 20 && Math.abs(r.off) < 35, r);
  r = go(50, 0, 900); ok('full right swings round', r.turn < -60, r); ok('stops turning when let go', Math.abs(r.drift) < 1, r.drift);
  r = go(5, -50, 700); ok('a slightly crooked thumb does not turn', Math.abs(r.turn) < 2, r);
  r = go(37, -37, 900, -160); ok('a right thumb drag wins while it lasts', r.turn > 20, r);
  pl.turn = false; r = go(50, 0, 700); ok('setting off: sideways only moves', Math.abs(r.turn) < 1 && r.moved > .8, r);
  pl.turn = keep.turn; pl.to(keep.x, keep.z, keep.yaw); pl.on = keep.on; ui.started = keep.st; if (own) Object.defineProperty(performance, 'now', own); else delete performance.now; pl.lookT = 0; return out; }
