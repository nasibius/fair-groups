"""Team 3, D6: tests and results. All classes are SIMULATED (not survey data)."""
import math, statistics, time
from collections import Counter
from grouping import *

mean = statistics.mean
RULES = {'(D,1)': (ALL, 1), '(W,1)': (WEEK, 1), '(D,2)': (ALL, 2), '(W,2)': (WEEK, 2),
         '(D,3)': (ALL, 3), '(W,3)': (WEEK, 3), '(W,4)': (WEEK, 4), '(W,5)': (WEEK, 5),
         '(W,6)': (WEEK, 6)}
STRICTER = [('(D,1)', '(W,1)'), ('(D,1)', '(D,2)'), ('(W,1)', '(W,2)'), ('(D,2)', '(W,2)'),
            ('(D,2)', '(D,3)'), ('(D,3)', '(W,3)'), ('(W,2)', '(W,3)'), ('(W,3)', '(W,4)'),
            ('(W,4)', '(W,5)'), ('(W,5)', '(W,6)')]           # pairs ordered by Proposition 2

def grid_from(free):                       # free = set of (day, hour); other cells busy
    return [[int((d, 9 + j) in free) for j in range(12)] for d in range(6)]

def all_free(n):
    return [[[1] * 12 for _ in range(6)] for _ in range(n)]

def run(grids, avoid, rule):               # solve, then check both groupings independently
    r = analyse(grids, avoid, rule)
    check(grids, avoid, rule, r['groups1'])
    if r['groups2']:
        check(grids, avoid, rule, r['groups2'], meet=True)
    return r

def class_report(grids, avoid):
    """All rules, Proposition 2 check, the approved rule, and a 3-4 grouping under it."""
    n = len(grids)
    res = {name: run(grids, avoid, rule) for name, rule in RULES.items()}
    for a, b in STRICTER:                                     # Proposition 2
        if res[a]['proved'] and res[b]['proved']:
            assert res[a]['kstar'] <= res[b]['kstar']
            assert res[b]['kM'] is None or res[a]['kM'] <= res[b]['kM']
    best, groups = choose_rule(res, n)
    out = dict(res=res, rule=best, groups=groups)
    if best:
        check(grids, avoid, RULES[best], groups, meet=True, low=3)
        out.update(M=common(groups, res[best]['beta']), sizes=sorted(map(len, groups)))
    return out

if __name__ == '__main__':
    t0 = time.perf_counter()
    # Test 1: the hand example (Fri/Sat, cells 16-18, s2 named s5; Mon-Thu busy, so W = {Fri})
    rows = ['111011', '110111', '011110', '111101', '111111', '110011']
    hand = [grid_from({(4 + c // 3, 16 + c % 3) for c, x in enumerate(r) if x == '1'})
            for r in rows]
    rep = class_report(hand, {(1, 4)})
    assert [rep['res'][x]['kstar'] for x in ('(D,1)', '(W,1)', '(D,2)', '(W,2)')] == [2, 2, 3, 4]
    assert rep['rule'] == '(W,1)' and rep['sizes'] == [3, 3]
    print('Test 1 passed: hand example k* = 2, 2, 3, 4; approved rule (W,1); groups 3 + 3')

    # Test 2: known answers
    for n in (13, 30, 33):
        assert run(all_free(n), set(), (ALL, 1))['kstar'] == math.ceil(n / 4)
    apart = [grid_from({(d, 9), (d, 10)}) for d in range(6)]   # student d free only on day d
    assert run(apart, set(), (ALL, 1))['kstar'] == 6
    star = run(all_free(10), {(0, v) for v in range(1, 10)}, (ALL, 1))
    assert (star['omega'], star['L'], star['kstar']) == (2, 4, 4)
    print('Test 2 passed: no conflicts 4/8/9, all pairs conflict 6, star 4')

    # Test 3: 100 simulated classes of 30 students (baseline settings)
    base = [class_report(*simulate(30, seed)) for seed in range(100)]
    print('Test 3: rule, |E|, Delta, prop3, k*=8, mean k*, range, kM>k*, alone, k*>L, unproved')
    for name in RULES:
        rs = [c['res'][name] for c in base]; k = [r['kstar'] for r in rs]
        print(f"  {name} {mean(r['E'] for r in rs):5.1f} {mean(r['Delta'] for r in rs):4.1f} "
              f"{sum(r['prop3'] for r in rs):3d} {k.count(8):3d} {mean(k):5.2f} "
              f"{min(k)}-{max(k)} "
              f"{sum(r['kM'] > r['kstar'] for r in rs)} {mean(r['alone'] for r in rs):.2f} "
              f"{sum(r['kstar'] > r['L'] for r in rs)} {sum(not r['proved'] for r in rs)}")
    loose = []
    for c in base:                                  # same preference for two blocks under (D,1)
        a, b = c['res']['(D,1)']['adj'], c['res']['(D,1)']['beta']
        loose.append(cover(a, 8, b, m=2) or cover(a, 8, b))
    loose_M = [common(g, c['res']['(D,1)']['beta']) for g, c in zip(loose, base)]
    print('Test 4: approved rule per class:', sorted(Counter(c['rule'] for c in base).items()))
    print(f"  classes with 8 groups of 3-4 under it: {sum(c['rule'] is not None for c in base)}; "
          f"sizes {Counter(tuple(c['sizes']) for c in base)}")
    approved_M = [m for c in base for m in c['M']]
    print(f"  common blocks per group: approved rule mean {mean(approved_M):.1f}, "
          f"worst group mean {mean(min(c['M']) for c in base):.1f}; (D,1) mean "
          f"{mean(m for M in loose_M for m in M):.1f}, worst {mean(min(M) for M in loose_M):.1f}")
    print(f"  groups with only one common block: approved rule {approved_M.count(1)} of "
          f"{len(approved_M)}; classes where every group has two or more: "
          f"{sum(min(c['M']) >= 2 for c in base)} of 100; (D,1): "
          f"{sum(M.count(1) for M in loose_M)} groups, "
          f"{sum(min(M) >= 2 for M in loose_M)} classes")

    # Test 5: sensitivity to the simulation settings (20 new classes per scenario)
    print('Test 5: scenario | k* under (D,1): mean, range, =ceil(n/4) | fair rule exists | rules')
    for label, n, kw in [('baseline', 30, {}),
                         ('more avoid requests (30%)', 30, dict(avoid_p=0.3)),
                         ('no Saturday for anyone', 30, dict(nosat=1.0)),
                         ('busier (jobs 70%, 15% random busy)', 30, dict(job=0.7, noise=0.15)),
                         ('much busier (jobs 90%, commute 80%, 30% busy)', 30,
                          dict(job=0.9, commute=0.8, noise=0.3)),
                         ('extremely busy (+45% busy, Saturday 60% off)', 30,
                          dict(job=0.9, commute=0.9, noise=0.45, nosat=0.6)),
                         ('class of 20', 20, {})]:
        reps = [class_report(*simulate(n, 1000 + s, **kw)) for s in range(20)]
        k1 = [c['res']['(D,1)']['kstar'] for c in reps]
        open_runs = [(s, x) for s, c in enumerate(reps) for x in RULES
                     if not c['res'][x]['proved']]
        assert all(c['res']['(D,1)']['proved'] for c in reps)
        print(f"  {label}: {mean(k1):.2f} {min(k1)}-{max(k1)} {k1.count(math.ceil(n / 4))}/20 | "
              f"{sum(c['rule'] is not None for c in reps)}/20 | "
              f"{sorted(Counter(c['rule'] for c in reps if c['rule']).items())} | "
              f"unproved runs: {open_runs} | students with no free block under (D,1): "
              f"{sum(c['res']['(D,1)']['noblock'] for c in reps)}")
    print(f'All groupings passed the checker. Total time {time.perf_counter() - t0:.0f}s')
