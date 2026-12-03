# Fair project groups at no extra cost

MATH 301 (Fundamentals of Discrete Mathematics), Team 3, Baku Higher Oil School, Fall 2026.

We split a class into the fewest project groups of at most four students, with no conflict inside any group and a common free time for every group, using bounded graph coloring.

**Live page:** https://nasibius.github.io/fair-groups/ (an interactive puzzle, the program running in the browser, our results and the code).

| File | What it is |
|---|---|
| `grouping.py` | The solver: conflict graphs, bounds, DSATUR backtracking, exact cover, the fair rule, an independent checker |
| `run_all.py` | Every test and experiment in our report: `python3 run_all.py` (about 6.5 minutes, standard library only) |
| `engine.js` | The same solver in JavaScript, used by the live page; it gives the same answers as `grouping.py` on all 100 report classes |
| `index.html` | The project page |

All classes are simulated, not real survey data.

Team: Mehemmedsalih Nasibli, Nasib Suleymanov, Aykhan Damirchiyev, Ravan Guliyev, Omar Alirzayev. Lecturer: Samra Aghayeva.
