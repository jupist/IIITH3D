import fs from 'node:fs'; import path from 'node:path';
// dev server only: W.save() posts rendered views here so they can be reviewed as files (tools/cache/shots is git-ignored)
const shots = { name: 'shots', apply: 'serve', configureServer(s) { s.middlewares.use('/__shot', (q, r) => { const n = (new URL(q.url, 'http://x').searchParams.get('n') || '').replace(/[^\w.-]/g, ''); if (q.method !== 'POST' || !n) { r.statusCode = 400; return r.end(); } const d = path.join(import.meta.dirname, 'tools/cache/shots'); fs.mkdirSync(d, { recursive: true }); const f = fs.createWriteStream(path.join(d, n + '.jpg')); q.pipe(f); f.on('finish', () => r.end('ok')); }); } };
export default {
  define: { __DATA_V__: JSON.stringify(Date.now().toString(36)) },
  plugins: [shots], server: { watch: { ignored: ['**/tools/cache/**', '**/tools/.venv/**'] } } };
