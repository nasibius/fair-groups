/* Team 3 grouping engine: a line-by-line JavaScript port of grouping.py, including Python's
   random number generator, so class #s here is the same simulated class as simulate(n, s). */
'use strict';
const CAP = 4, ALL = [0, 1, 2, 3, 4, 5], WEEK = [0, 1, 2, 3, 4];
const RULES = [['(D,1)', ALL, 1], ['(W,1)', WEEK, 1], ['(D,2)', ALL, 2], ['(W,2)', WEEK, 2],
  ['(D,3)', ALL, 3], ['(W,3)', WEEK, 3], ['(W,4)', WEEK, 4], ['(W,5)', WEEK, 5], ['(W,6)', WEEK, 6]];

/* ---------- Python's random.Random (Mersenne Twister, CPython algorithms) ---------- */
function PyRandom(seed) {
  const N = 624, mt = new Uint32Array(N); let mti = N + 1;
  function initGenrand(s) {
    mt[0] = s >>> 0;
    for (mti = 1; mti < N; mti++) { const p = mt[mti - 1] ^ (mt[mti - 1] >>> 30); mt[mti] = (Math.imul(1812433253, p) + mti) >>> 0; }
  }
  function initByArray(key) {
    initGenrand(19650218); let i = 1, j = 0;
    for (let k = Math.max(N, key.length); k; k--) {
      const p = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = ((mt[i] ^ Math.imul(p, 1664525)) + key[j] + j) >>> 0; i++; j++;
      if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
      if (j >= key.length) j = 0;
    }
    for (let k = N - 1; k; k--) {
      const p = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = ((mt[i] ^ Math.imul(p, 1566083941)) - i) >>> 0; i++;
      if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
    }
    mt[0] = 0x80000000;
  }
  function genrand() {
    let y;
    if (mti >= N) {
      for (let kk = 0; kk < N; kk++) {
        y = (mt[kk] & 0x80000000) | (mt[(kk + 1) % N] & 0x7fffffff);
        mt[kk] = mt[(kk + 397) % N] ^ (y >>> 1) ^ ((y & 1) ? 0x9908b0df : 0);
      }
      mti = 0;
    }
    y = mt[mti++]; y ^= y >>> 11; y ^= (y << 7) & 0x9d2c5680; y ^= (y << 15) & 0xefc60000; y ^= y >>> 18;
    return y >>> 0;
  }
  const words = []; let s = Math.abs(seed);
  do { words.push(s % 4294967296); s = Math.floor(s / 4294967296); } while (s > 0);
  initByArray(words);
  const bits = n => 32 - Math.clz32(n);
  const getrandbits = k => genrand() >>> (32 - k);
  const randbelow = n => { const k = bits(n); let r = getrandbits(k); while (r >= n) r = getrandbits(k); return r; };
  return {
    random() { const a = genrand() >>> 5, b = genrand() >>> 6; return (a * 67108864 + b) / 9007199254740992; },
    randrange(a, b) { return b === undefined ? randbelow(a) : a + randbelow(b - a); },
    choice(seq) { return seq[randbelow(seq.length)]; },
    sample(pop, k) {              // CPython's pool method (used when the population is small)
      const n = pop.length, pool = pop.slice(), out = [];
      for (let i = 0; i < k; i++) { const j = randbelow(n - i); out.push(pool[j]); pool[j] = pool[n - i - 1]; }
      return out;
    }
  };
}

/* ---------- simulate(): a simulated class, not survey data ---------- */
function simulate(n = 30, seed = 0, o = {}) {
  const job = o.job ?? 0.35, commute = o.commute ?? 0.5, nosat = o.nosat ?? 0.3, noise = o.noise ?? 0.08, avoidP = o.avoid_p ?? 0.1;
  const rng = PyRandom(seed), key = (d, j) => d * 12 + j;
  const lectures = () => {
    const busy = new Set();
    for (let d = 0; d < 5; d++) {
      const c = rng.choice([2, 3]);
      for (const st of rng.sample([9, 11, 13, 15], c)) { busy.add(key(d, st - 9)); busy.add(key(d, st - 8)); }
    }
    return busy;
  };
  const sections = [lectures(), lectures()];
  const session = () => { const d = rng.randrange(5), j = rng.randrange(0, 9); return [key(d, j), key(d, j + 1)]; };
  const electives = []; for (let i = 0; i < 6; i++) electives.push([...session(), ...session()]);
  const grids = [];
  for (let s = 0; s < n; s++) {
    const busy = new Set(rng.choice(sections));
    for (const e of rng.sample(electives, 2)) e.forEach(c => busy.add(c));
    if (rng.random() < job) {
      for (const d of rng.sample([0, 1, 2, 3, 4, 5], 3)) {
        const st = d < 5 ? 17 : rng.choice([9, 13]);
        for (let h = st; h < st + 4; h++) busy.add(key(d, h - 9));
      }
    }
    if (rng.random() < commute) for (let d = 0; d < 5; d++) for (let j = 9; j < 12; j++) busy.add(key(d, j));
    if (rng.random() < nosat) for (let j = 0; j < 12; j++) busy.add(key(5, j));
    for (let d = 0; d < 6; d++) for (let j = 0; j < 12; j++) if (rng.random() < noise) busy.add(key(d, j));
    const g = []; for (let d = 0; d < 6; d++) { const row = []; for (let j = 0; j < 12; j++) row.push(busy.has(key(d, j)) ? 0 : 1); g.push(row); }
    grids.push(g);
  }
  const avoid = new Set();
  for (let s = 0; s < n; s++) if (rng.random() < avoidP) {
    const others = []; for (let t = 0; t < n; t++) if (t !== s) others.push(t);
    avoid.add(s + ',' + rng.choice(others));
  }
  return { grids, avoid: [...avoid].map(x => x.split(',').map(Number)) };
}

/* ---------- graph model ---------- */
const pc = x => { x -= (x >>> 1) & 0x55555555; x = (x & 0x33333333) + ((x >>> 2) & 0x33333333); return (((x + (x >>> 4)) & 0x0f0f0f0f) * 0x01010101) >>> 24; };
const bcount = b => pc(b[0]) + pc(b[1]) + pc(b[2]);
const band = (a, b) => [a[0] & b[0], a[1] & b[1], a[2] & b[2]];
const bnz = b => (b[0] | b[1] | b[2]) !== 0;
const FULL = [0x3fffff, 0x3fffff, 0x3fffff];
/* block (d, j) = free in hours 9+j and 10+j, i.e. the two hours from 9+j to 11+j */
function freeBlocks(grid, days) {
  const b = [0, 0, 0];
  for (const d of days) for (let j = 0; j < 11; j++) if (grid[d][j] && grid[d][j + 1]) b[d >> 1] |= 1 << ((d & 1) * 11 + j);
  return b;
}
function blockList(b) {
  const out = [];
  for (let d = 0; d < 6; d++) for (let j = 0; j < 11; j++) if ((b[d >> 1] >>> ((d & 1) * 11 + j)) & 1) out.push([d, j]);
  return out;
}
function conflictGraph(grids, avoid, days, r) {
  const n = grids.length, beta = grids.map(g => freeBlocks(g, days)), adj = [];
  for (let u = 0; u < n; u++) adj.push(new Uint8Array(n));
  for (let u = 0; u < n; u++) for (let v = u + 1; v < n; v++) if (bcount(band(beta[u], beta[v])) < r) adj[u][v] = adj[v][u] = 1;
  for (const [u, v] of avoid) adj[u][v] = adj[v][u] = 1;
  const deg = adj.map(a => a.reduce((s, x) => s + x, 0));
  return { adj, beta, deg, n };
}
const edges = G => G.deg.reduce((a, b) => a + b, 0) / 2;

function maxClique(G) {                                     // Bron-Kerbosch with pivoting
  let best = [];
  const bk = (R, P, X) => {
    if (!P.length && !X.length && R.length > best.length) best = R;
    if (!P.length || R.length + P.length <= best.length) return;
    let u = -1, ub = -1;
    for (const w of P.concat(X)) { let c = 0; for (const p of P) c += G.adj[w][p]; if (c > ub) { ub = c; u = w; } }
    for (const v of P.filter(p => !G.adj[u][p])) {
      bk(R.concat([v]), P.filter(p => G.adj[v][p]), X.filter(x => G.adj[v][x]));
      P = P.filter(p => p !== v); X = X.concat([v]);
    }
  };
  bk([], [...Array(G.n).keys()], []);
  return best;
}
function degreeBound(G) {                                   // Proposition 4
  let s = 0; for (const d of G.deg) s += 1 / Math.min(CAP, G.n - d);
  return Math.ceil(s - 1e-9);
}
const clash = (G, v, g) => g.some(w => G.adj[v][w]);
function greedy(G, useBeta) {                               // Welsh-Powell with capacity
  const groups = [], masks = [], order = [...Array(G.n).keys()].sort((a, b) => G.deg[b] - G.deg[a]);
  for (const v of order) {
    let placed = false;
    for (let i = 0; i < groups.length; i++) {
      if (groups[i].length < CAP && !clash(G, v, groups[i]) && (!useBeta || bnz(band(masks[i], G.beta[v])))) {
        groups[i].push(v); if (useBeta) masks[i] = band(masks[i], G.beta[v]); placed = true; break;
      }
    }
    if (!placed) { groups.push([v]); masks.push(useBeta ? G.beta[v] : FULL); }
  }
  return groups;
}
function exact(G, k, clique, useBeta, limit = 2000000) {   // backtracking in DSATUR order
  const n = G.n, where = new Int32Array(n).fill(-1), groups = [], masks = []; let steps = 0;
  const fits = (v, i) => groups[i].length < CAP && !clash(G, v, groups[i]) && (!useBeta || bnz(band(masks[i], G.beta[v])));
  const openGroup = v => { groups.push([v]); masks.push(useBeta ? G.beta[v] : FULL); where[v] = groups.length - 1; };
  for (const v of clique) openGroup(v);
  const place = left => {
    if (++steps > limit) throw 'timeout';
    const free = []; for (let v = 0; v < n; v++) if (where[v] < 0) free.push(v);
    let seats = (k - groups.length) * CAP;
    for (let i = 0; i < groups.length; i++) { let c = 0; for (const v of free) if (fits(v, i)) c++; seats += Math.min(CAP - groups[i].length, c); }
    if (seats < left) return false;
    if (left === 0) return true;
    let best = null;
    for (const v of free) {
      const opts = []; for (let i = 0; i < groups.length; i++) if (fits(v, i)) opts.push(i);
      const nw = groups.length < k && (!useBeta || bnz(G.beta[v]));
      if (!opts.length && !nw) return false;
      const key0 = opts.length + (nw ? 1 : 0), key1 = -G.deg[v];
      if (!best || key0 < best.k0 || (key0 === best.k0 && key1 < best.k1)) best = { k0: key0, k1: key1, v, opts, nw };
    }
    const { v, opts, nw } = best;
    for (const i of opts) {
      const old = masks[i]; groups[i].push(v); where[v] = i; if (useBeta) masks[i] = band(masks[i], G.beta[v]);
      if (place(left - 1)) return true;
      groups[i].pop(); where[v] = -1; masks[i] = old;
    }
    if (nw) {
      openGroup(v);
      if (place(left - 1)) return true;
      groups.pop(); masks.pop(); where[v] = -1;
    }
    return false;
  };
  try { return place(n - clique.length) ? groups.map(g => g.slice()) : null; }
  catch (e) { if (e === 'timeout') return 'timeout'; throw e; }
}
function cover(G, k, useBeta, low = 3, people = null, m = 1) {   // exact cover (Algorithm X)
  const P = people ? people.slice().sort((a, b) => a - b) : [...Array(G.n).keys()];
  const cands = [];
  const rec = (start, q, shared) => {
    if (q.length >= low && (!useBeta || bcount(shared) >= m)) cands.push(q.slice());
    if (q.length === CAP) return;
    for (let i = start; i < P.length; i++) {
      const v = P[i]; if (clash(G, v, q)) continue;
      const sh = useBeta ? band(shared, G.beta[v]) : shared;
      if (useBeta && bcount(sh) < m) continue;              // shared blocks only shrink
      q.push(v); rec(i + 1, q, sh); q.pop();
    }
  };
  rec(0, [], FULL);
  cands.sort((x, y) => x.length - y.length);              // same order as Python: by size, then lexicographic
  const through = {}; for (const v of P) through[v] = [];
  cands.forEach((q, idx) => q.forEach(v => through[v].push(idx)));
  const inLeft = new Uint8Array(G.n); P.forEach(v => inLeft[v] = 1);
  const ok = idx => cands[idx].every(v => inLeft[v]);
  const search = (leftCount, chosen) => {
    if (!leftCount) return chosen;
    const g = k - chosen.length;
    if (!(low * g <= leftCount && leftCount <= CAP * g)) return null;
    let v = -1, vb = Infinity;
    for (const x of P) if (inLeft[x]) { let c = 0; for (const idx of through[x]) if (ok(idx)) c++; if (c < vb) { vb = c; v = x; } }
    for (const idx of through[v]) if (ok(idx)) {
      const q = cands[idx]; q.forEach(w => inLeft[w] = 0);
      const sol = search(leftCount - q.length, chosen.concat([q]));
      q.forEach(w => inLeft[w] = 1);
      if (sol) return sol;
    }
    return null;
  };
  const sol = search(P.length, []);
  return sol ? sol.map(q => q.slice()) : null;
}
function tightCover(G, k) {
  const alone = []; for (let v = 0; v < G.n; v++) if (G.deg[v] === G.n - 1) alone.push(v);
  const rest = []; for (let v = 0; v < G.n; v++) if (G.deg[v] !== G.n - 1) rest.push(v);
  if (CAP * (k - alone.length) !== rest.length) return 'n/a';
  const sol = cover(G, k - alone.length, false, CAP, rest);
  return sol ? sol.concat(alone.map(v => [v])) : null;
}
function solve(G, useBeta = false, lower = 0) {             // try k = L, L+1, ...
  const K = maxClique(G);
  const L = Math.max(K.length, Math.ceil(G.n / CAP), degreeBound(G), lower);
  const Gr = greedy(G, useBeta);
  for (let k = L; k < Gr.length; k++) {
    let sol = exact(G, k, K, useBeta);
    if (sol === 'timeout' && !useBeta) { sol = tightCover(G, k); if (sol === 'n/a') sol = 'timeout'; }
    if (sol === 'timeout') return { k: Gr.length, groups: Gr, proved: false, L, omega: K.length, clique: K };
    if (sol) return { k, groups: sol, proved: true, L, omega: K.length, clique: K };
  }
  return { k: Gr.length, groups: Gr, proved: true, L, omega: K.length, clique: K };
}
const commonBlocks = (G, g) => g.reduce((m, s) => band(m, G.beta[s]), FULL);
function chooseRule(graphs, n) {                            // the fair rule
  const order = graphs.map((G, i) => i).sort((a, b) => edges(graphs[b]) - edges(graphs[a]));
  for (const i of order) {
    const groups = cover(graphs[i], Math.ceil(n / CAP), true, 3);
    if (groups) {
      const better = cover(graphs[i], Math.ceil(n / CAP), true, 3, null, 2);
      return { index: i, groups: better || groups, two: !!better };
    }
  }
  return null;
}
function check(grids, avoid, days, r, groups, meet, low) {  // independent check from raw cells
  const blocks = s => { const out = new Set(); for (const d of days) for (let j = 0; j < 11; j++) if (grids[s][d][j] && grids[s][d][j + 1]) out.add(d * 11 + j); return out; };
  const all = groups.flat().sort((a, b) => a - b);
  if (all.length !== grids.length || all.some((v, i) => v !== i)) return 'not every student exactly once';
  const av = new Set(avoid.map(([a, b]) => a + ',' + b));
  for (const g of groups) {
    if (g.length < low || g.length > CAP) return 'group size';
    for (let a = 0; a < g.length; a++) for (let b = a + 1; b < g.length; b++) {
      const u = g[a], v = g[b];
      if (av.has(u + ',' + v) || av.has(v + ',' + u)) return 'avoid request broken';
      const bu = blocks(u); let c = 0; for (const x of blocks(v)) if (bu.has(x)) c++;
      if (c < r) return 'too few shared blocks';
    }
    if (meet) { let inter = blocks(g[0]); for (const s of g.slice(1)) { const bs = blocks(s); inter = new Set([...inter].filter(x => bs.has(x))); } if (!inter.size) return 'no common block'; }
  }
  return 'ok';
}

const ENGINE = { CAP, RULES, PyRandom, simulate, conflictGraph, edges, maxClique, degreeBound, greedy, exact, cover, solve, chooseRule, check, commonBlocks, blockList, bcount };
if (typeof module !== 'undefined') module.exports = ENGINE;
