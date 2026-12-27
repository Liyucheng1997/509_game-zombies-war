// Assets arrive as script files so the game also runs straight from disk: each calls __PK(name, {file: base64}).
const F = new Map(); const wait = {}; window.__PK = (n, o) => { for (const k in o) F.set(k, o[k]); wait[n]?.(); };
export function load(names, base, onp) { let i = 0; const next = () => new Promise((ok, no) => { if (i >= names.length) return ok(); const n = names[i++]; wait[n] = () => { onp?.(i / names.length); next().then(ok, no); }; const s = document.createElement('script'); s.src = `${base}${n}.js`; s.onerror = () => { console.warn('pack missing', n); wait[n](); }; document.head.appendChild(s); }); return next(); }
export function bytes(k) { const b = F.get(k); if (b === undefined) throw new Error('missing asset ' + k); const s = atob(b), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); F.delete(k); return a; }
export const has = (k) => F.has(k); export const keys = (p) => [...F.keys()].filter(k => k.startsWith(p));
export const json = (k) => JSON.parse(new TextDecoder().decode(bytes(k)));
export const url = (k, type = 'image/webp') => URL.createObjectURL(new Blob([bytes(k)], { type }));
export const bitmap = (k, o = {}) => createImageBitmap(new Blob([bytes(k)], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...o });
