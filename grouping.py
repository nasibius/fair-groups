"""Team 3, D5: fewest conflict-free project groups of at most four students (model of D4)."""
import functools, itertools, math, random

ALL, WEEK, CAP = frozenset(range(6)), frozenset(range(5)), 4  # D = Mon-Sat, W = Mon-Fri
# grid[d][j] = 1 if the student is free in hour 9+j on day d (6 x 12 = 72 cells)

def free_blocks(grid, days):
    """beta(s): free two-hour blocks (d, 9+j) on the days in D', stored as a bit string."""
    return sum(1 << (d * 11 + j) for d in days for j in range(11)
               if grid[d][j] and grid[d][j + 1])

def conflict_graph(grids, avoid, rule):
    """Edge = fewer than r shared blocks, or an avoid request in either direction."""
    days, r = rule
    beta = [free_blocks(g, days) for g in grids]
    adj = [set() for _ in grids]
    for u, v in itertools.combinations(range(len(grids)), 2):
        if bin(beta[u] & beta[v]).count('1') < r: adj[u].add(v); adj[v].add(u)
    for u, v in avoid: adj[u].add(v); adj[v].add(u)
    return adj, beta

def max_clique(adj):
    """Bron-Kerbosch with pivoting: returns a largest clique."""
    best = []
    def bk(R, P, X):
        nonlocal best
        if not P and not X and len(R) > len(best): best = R
        if not P or len(R) + len(P) <= len(best): return
        u = max(P | X, key=lambda w: len(adj[w] & P))
        for v in list(P - adj[u]):
            bk(R + [v], P & adj[v], X & adj[v]); P = P - {v}; X = X | {v}
    bk([], set(range(len(adj))), set())
    return best

def degree_bound(adj):
    """Proposition 4: k >= sum of 1/min(4, n - deg v)."""
    n = len(adj)
    return math.ceil(sum(1 / min(CAP, n - len(a)) for a in adj) - 1e-9)

def greedy(adj, beta=None):
    """Welsh-Powell with capacity: largest degree first, first group that fits."""
    groups, masks = [], []
    for v in sorted(range(len(adj)), key=lambda x: -len(adj[x])):
        for i, g in enumerate(groups):
            if len(g) < CAP and not adj[v] & g and (beta is None or masks[i] & beta[v]):
                g.add(v)
                if beta: masks[i] &= beta[v]
                break
        else:
            groups.append({v}); masks.append(beta[v] if beta else 0)
    return groups

def exact(adj, k, clique, beta=None, limit=2_000_000):
    """Backtracking in DSATUR order: always place the student with the fewest possible groups.
    Looks for at most k conflict-free groups of at most 4 (sharing a block if beta is given).
    Returns the groups, None if none exist, or 'timeout' after `limit` steps."""
    n = len(adj); where = [-1] * n; groups, masks, steps = [], [], [0]
    def fits(v, i):
        return (len(groups[i]) < CAP and not adj[v] & groups[i]
                and (beta is None or masks[i] & beta[v]))
    def join(v, i):
        old = masks[i]; groups[i].add(v); where[v] = i
        if beta: masks[i] &= beta[v]
        return old
    def leave(v, i, old):
        groups[i].remove(v); where[v] = -1; masks[i] = old
    def open_group(v):
        groups.append({v}); masks.append(beta[v] if beta else 0); where[v] = len(groups) - 1
    for v in clique:                                     # a clique needs separate groups
        open_group(v)
    def place(left):
        steps[0] += 1
        if steps[0] > limit: raise TimeoutError
        free = [v for v in range(n) if where[v] < 0]
        seats = (k - len(groups)) * CAP                  # seats someone could still fill
        for i, g in enumerate(groups):
            seats += min(CAP - len(g), sum(fits(v, i) for v in free))
        if seats < left: return False
        if left == 0: return True
        best = None
        for v in free:                                   # DSATUR: fewest options first
            opts = [i for i in range(len(groups)) if fits(v, i)]
            new = len(groups) < k and (beta is None or beta[v] != 0)
            if not opts and not new: return False
            key = (len(opts) + new, -len(adj[v]))
            if best is None or key < best[0]: best = (key, v, opts, new)
        _, v, opts, new = best
        for i in opts:
            old = join(v, i)
            if place(left - 1): return True
            leave(v, i, old)
        if new:
            open_group(v)
            if place(left - 1): return True
            groups.pop(); masks.pop(); where[v] = -1
        return False
    try:
        return [set(g) for g in groups] if place(n - len(clique)) else None
    except TimeoutError:
        return 'timeout'

def cover(adj, k, beta=None, low=3, people=None, m=1):
    """Exact cover by whole groups (Algorithm X): choose at most k conflict-free groups of
    size low..4 (with at least m common blocks if beta is given) so that each student in
    `people`
    is in exactly one. Always covers the student with the fewest possible groups first."""
    people = frozenset(range(len(adj)) if people is None else people)
    def allowed(q):
        if any(b in adj[a] for a, b in itertools.combinations(q, 2)): return False
        shared = functools.reduce(lambda x, s: x & beta[s], q, -1) if beta else 0
        return beta is None or bin(shared).count('1') >= m
    cands = [frozenset(q) for size in range(low, CAP + 1)
             for q in itertools.combinations(sorted(people), size) if allowed(q)]
    through = {v: [q for q in cands if v in q] for v in people}
    def search(left, chosen):
        if not left: return chosen
        g = k - len(chosen)
        if not low * g <= len(left) <= CAP * g: return None    # seats must match students
        v = min(left, key=lambda x: sum(1 for q in through[x] if q <= left))
        for q in through[v]:
            if q <= left:
                sol = search(left - q, chosen + [q])
                if sol: return sol
        return None
    sol = search(people, [])
    return [set(q) for q in sol] if sol else None

def tight_cover(adj, k):
    """Tight case: the t students who conflict with everyone sit alone, so the other n - t
    must exactly fill k - t groups of four. Returns groups, None, or 'n/a' if not tight."""
    n = len(adj); alone = [v for v in range(n) if len(adj[v]) == n - 1]
    rest = set(range(n)) - set(alone)
    if CAP * (k - len(alone)) != len(rest): return 'n/a'
    sol = cover(adj, k - len(alone), low=CAP, people=rest)
    return sol + [{v} for v in alone] if sol else None

def solve(adj, beta=None, lower=0):
    """Try k = L, L+1, ...; the first k that works is optimal. Returns (k, groups, proved)."""
    n, K = len(adj), max_clique(adj)
    L = max(len(K), math.ceil(n / CAP), degree_bound(adj), lower)
    G = greedy(adj, beta)
    for k in range(L, len(G)):
        sol = exact(adj, k, K, beta)
        if sol == 'timeout' and beta is None:
            sol = tight_cover(adj, k)
            sol = 'timeout' if sol == 'n/a' else sol
        if sol == 'timeout': return len(G), G, False
        if sol: return k, sol, True
    return len(G), G, True

def common(groups, beta):
    """|M(V)| for each group: number of blocks all members share."""
    return [bin(functools.reduce(lambda m, s: m & beta[s], g, -1)).count('1') for g in groups]

def analyse(grids, avoid, rule):
    adj, beta = conflict_graph(grids, avoid, rule)
    n, deg = len(adj), [len(a) for a in adj]
    k1, g1, ok1 = solve(adj)                       # Problem 1
    noblock = sum(b == 0 for b in beta)            # A3: such students go to the instructor
    k2, g2, ok2 = solve(adj, beta, k1 if ok1 else 0) if not noblock else (None, None, True)
    return dict(E=sum(deg) // 2, Delta=max(deg), omega=len(max_clique(adj)),
                L=max(len(max_clique(adj)), math.ceil(n / CAP), degree_bound(adj)),
                kstar=k1, groups1=g1, kM=k2, groups2=g2, proved=ok1 and ok2,
                prop3=max(deg) < math.ceil(n / CAP), alone=deg.count(n - 1), noblock=noblock,
                adj=adj, beta=beta)

def choose_rule(results, n):
    """Approved rule with the minimum size built in: the strictest rule (most conflict edges)
    for which ceil(n/4) groups of 3-4 students, each sharing a free block, exist. Under that
    rule we then prefer a grouping in which every group shares at least two blocks."""
    for name in sorted(results, key=lambda x: -results[x]['E']):
        r = results[name]
        groups = cover(r['adj'], math.ceil(n / CAP), r['beta'], low=3)
        if groups:
            better = cover(r['adj'], math.ceil(n / CAP), r['beta'], low=3, m=2)
            return name, better or groups
    return None, None

def check(grids, avoid, rule, groups, meet=False, low=1):
    """Independent check from the raw cells (does not use the edge list)."""
    days, r = rule
    def blocks(s):
        return {(d, j) for d in days for j in range(11) if grids[s][d][j] and grids[s][d][j + 1]}
    assert sorted(v for g in groups for v in g) == list(range(len(grids)))
    for g in groups:
        assert low <= len(g) <= CAP
        for u, v in itertools.combinations(g, 2):
            assert (u, v) not in avoid and (v, u) not in avoid and len(blocks(u) & blocks(v)) >= r
        assert not meet or set.intersection(*(blocks(s) for s in g))

def simulate(n=30, seed=0, job=0.35, commute=0.5, nosat=0.3, noise=0.08, avoid_p=0.1):
    """SIMULATED class (not survey data); parameters are our own guesses."""
    rng = random.Random(seed)
    def lectures():                                          # one section timetable
        busy = set()
        for d in range(5):
            for start in rng.sample([9, 11, 13, 15], rng.choice([2, 3])):
                busy |= {(d, start - 9), (d, start - 8)}
        return busy
    sections = [lectures() for _ in range(2)]
    def session():                                           # one 2-hour weekday session
        d, j = rng.randrange(5), rng.randrange(0, 9)
        return {(d, j), (d, j + 1)}
    electives = [session() | session() for _ in range(6)]   # 6 electives, 2 sessions each
    grids = []
    for _ in range(n):
        busy = set(rng.choice(sections))
        for e in rng.sample(electives, 2): busy |= e          # two elective courses
        if rng.random() < job:                                # part-time job, 3 shifts
            for d in rng.sample(range(6), 3):
                s = 17 if d < 5 else rng.choice([9, 13])
                busy |= {(d, h - 9) for h in range(s, s + 4)}
        if rng.random() < commute:                             # long commute: weekday evenings
            busy |= {(d, j) for d in range(5) for j in range(9, 12)}
        if rng.random() < nosat:                                 # Saturday not available
            busy |= {(5, j) for j in range(12)}
        busy |= {(d, j) for d in range(6) for j in range(12) if rng.random() < noise}
        grids.append([[0 if (d, j) in busy else 1 for j in range(12)] for d in range(6)])
    avoid = {(s, rng.choice([t for t in range(n) if t != s]))      # 10% name one classmate
             for s in range(n) if rng.random() < avoid_p}
    return grids, avoid
