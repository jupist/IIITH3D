// Rides the bicycle up and down the ramps and into the stairs beside them, then checks every door plate names a room behind its door.
export async function run(W) {
  const out = [], ok = (n, c, d) => out.push([!!c, n, d]), go = { KeyW: 1 }, f = n => Array.from({ length: n }, () => [.8, go]);
  const ride = (id, a, b, s, y = 0) => { const B = W.plan.find(p => p.id === id), p = B.L(...a), q = B.L(...b); return W.ride(p[0], p[1], Math.atan2(-(q[0] - p[0]), q[1] - p[1]), s, { y }); }, last = r => r[r.length - 1];
  let r = ride('himalaya', [-37.5, 38], [-37.5, 20], f(9)); ok('D block ramp, up', last(r).e > .55, last(r)); r = ride('himalaya', [-37.5, 28], [-37.5, 20], f(6)); ok('D block ramp, from a standstill', last(r).e > .55, last(r));
  r = ride('himalaya', [-37.5, 22], [-37.5, 38], f(6), .6); ok('D block ramp, down', last(r).e < .02 && last(r).v > 3, last(r)); r = ride('himalaya', [-22.5, 33], [-22.5, 24], f(5)); ok('front steps stop it', last(r).e < .2, last(r));
  r = ride('himalaya', [-107, 29.85], [-119, 29.85], f(7)); ok('Kohli ramp, up', last(r).e > .55, last(r)); W.bike.dismount();
  const F = await (await fetch('/data/floors.json')).json(); for (const B of W.plan) for (const [i, name, no, u, v] of B.signs || []) { const g = F[B.id].floors[i], k = g.doors.findIndex(d => d[0] === u && d[1] === v), near = g.near[k].flat().map(x => g.rooms[x]); if (!near.some(q => q[0] === name && q[1] === no) && !(name === 'Lift' && g.rooms.some(q => q[0] === name && Math.hypot(q[2] - u, q[3] - v) < 1.8))) ok(`plate ${B.id} ${i} ${name} ${no}`, false, [u, v]); else ok('plate', true); }
  return { ok: out.filter(o => o[0]).length, fail: out.filter(o => !o[0]) };
}
