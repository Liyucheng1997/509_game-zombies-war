// node simplify.mjs in.bin out.bin : reads parts {v,n,uv,extra,idx} and returns simplified index lists for several targets (attribute aware, seams kept)
import { readFileSync, writeFileSync } from 'fs'; import { MeshoptSimplifier as S } from 'meshoptimizer';
await S.ready; const b = readFileSync(process.argv[2]); let o = 0; const i32 = () => { const v = b.readInt32LE(o); o += 4; return v; }; const f = (n) => { const a = new Float32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + n * 4)); o += n * 4; return a; }, u = (n) => { const a = new Uint32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + n * 4)); o += n * 4; return a; };
const np = i32(), out = []; const w = (x) => { const q = Buffer.alloc(4); q.writeInt32LE(x); out.push(q); };
for (let p = 0; p < np; p++) {
  const nv = i32(), nt = i32(), na = i32(), nl = i32(), T = u(nl), pos = f(nv * 3), at = f(nv * na), wt = f(na), lk = u(nv), idx = u(nt * 3); let cur = idx; w(nl);
  for (const t of T) { const lock = new Uint8Array(nv); for (let i = 0; i < nv; i++) lock[i] = lk[i]; let r = idx, err = 0; if (t < nt) { [r, err] = S.simplifyWithAttributes(idx, pos, 3, at, na, Array.from(wt), lock, t * 3, .2, []); if (r.length > t * 3 * 1.35) [r, err] = S.simplifySloppy ? S.simplifyWithAttributes(idx, pos, 3, at, na, Array.from(wt).map(x => x * .15), null, t * 3, 1, []) : [r, err]; } w(r.length); out.push(Buffer.from(new Uint32Array(r).buffer)); console.log(p, nt, '->', r.length / 3, err.toFixed(4)); }
}
writeFileSync(process.argv[3], Buffer.concat(out));
