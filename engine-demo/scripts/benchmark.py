"""Compare a random deal with Classeur on several synthetic cohorts.

python scripts/benchmark.py            # 10 cohorts of 100 students, 4 classes
"""

from __future__ import annotations

import argparse
import statistics
import time

from classeur.generate import class_names, synthetic_cohort
from classeur.model import Problem
from classeur.report import evaluate
from classeur.solver import allocate, random_allocation


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohorts", type=int, default=10)
    parser.add_argument("--students", type=int, default=100)
    parser.add_argument("--classes", type=int, default=4)
    args = parser.parse_args()

    rows = []
    for seed in range(args.cohorts):
        students = synthetic_cohort(args.students, n_classes=args.classes, seed=seed)
        problem = Problem(students, class_names("CE2", args.classes))
        start = time.perf_counter()
        result = allocate(problem, seed=seed)
        elapsed = time.perf_counter() - start
        rnd = evaluate(problem, random_allocation(problem, seed))
        opt = evaluate(problem, result.classes)
        rows.append((rnd, opt, elapsed))
        print(
            f"cohort {seed:>2}: random {rnd.satisfaction:6.1%}"
            f"   classeur {opt.satisfaction:6.1%}   {elapsed:4.1f}s"
        )

    print(
        f"\nmean     : random {statistics.mean(r.satisfaction for r, _, _ in rows):6.1%}"
        f"   classeur {statistics.mean(o.satisfaction for _, o, _ in rows):6.1%}"
    )
    print("\nper check (passed / total, summed over cohorts):")
    totals: dict[str, list[int]] = {}
    for rnd, opt, _ in rows:
        for cat, (ok, n) in rnd.by_category().items():
            t = totals.setdefault(cat, [0, 0, 0])
            t[0] += ok
            t[2] += n
        for cat, (ok, _) in opt.by_category().items():
            totals[cat][1] += ok
    for cat, (r, o, n) in totals.items():
        print(f"  {cat:<26} random {r / n:6.1%}   classeur {o / n:6.1%}")


if __name__ == "__main__":
    main()
