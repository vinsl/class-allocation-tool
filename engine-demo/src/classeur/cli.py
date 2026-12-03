"""Command line: `classeur demo`, `classeur generate`, `classeur allocate`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .excel import InputError, read_cohort, write_allocation, write_cohort
from .generate import class_names, synthetic_cohort
from .model import Problem
from .report import Report, evaluate
from .solver import InfeasibleError, SearchSettings, allocate, random_allocation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="classeur", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="generate a synthetic cohort and allocate it")
    demo.add_argument("--students", type=int, default=100)
    _common(demo)

    gen = sub.add_parser("generate", help="write a synthetic cohort workbook")
    gen.add_argument("output", type=Path)
    gen.add_argument("--students", type=int, default=100)
    gen.add_argument("--classes", type=int, default=4)
    gen.add_argument("--seed", type=int, default=0)

    run = sub.add_parser("allocate", help="allocate a cohort workbook")
    run.add_argument("input", type=Path)
    _common(run)

    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            write_cohort(synthetic_cohort(args.students, n_classes=args.classes, seed=args.seed), args.output)
            print(f"Wrote {args.students} synthetic students to {args.output}")
            return 0
        if args.command == "demo":
            students = synthetic_cohort(args.students, n_classes=args.classes, seed=args.seed)
        else:
            students = read_cohort(args.input)
        return _allocate(students, args)
    except (InputError, InfeasibleError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--classes", type=int, default=4)
    p.add_argument("--prefix", default="CE2", help="class label prefix, e.g. CM1")
    p.add_argument("--attempts", type=int, default=10)
    p.add_argument("--seed", type=int, default=0, help="same seed + same input = same result")
    p.add_argument("--output", "-o", type=Path, default=Path("allocation.xlsx"))


def _allocate(students: list, args: argparse.Namespace) -> int:
    problem = Problem(students, class_names(args.prefix, args.classes))
    for warning in problem.unresolved:
        print(f"warning: {warning}", file=sys.stderr)

    def progress(attempt: int, total: int, best: float) -> None:
        print(f"\rattempt {attempt}/{total}  best cost {best:.2f}", end="", file=sys.stderr)

    result = allocate(
        problem, settings=SearchSettings(attempts=args.attempts), seed=args.seed, on_progress=progress
    )
    print(file=sys.stderr)

    baseline = evaluate(problem, random_allocation(problem, args.seed))
    report = evaluate(problem, result.classes)
    _print_report(report, baseline)
    write_allocation(problem, result.classes, report, args.output)
    print(f"\nWorkbook written to {args.output}")
    return 0


def _print_report(report: Report, baseline: Report) -> None:
    base = baseline.by_category()
    print(f"\n{'check':<28}{'random':>10}{'classeur':>12}")
    for category, (ok, total) in report.by_category().items():
        b_ok, _ = base[category]
        print(f"{category:<28}{b_ok:>6}/{total:<3}{ok:>8}/{total:<3}")
    print(f"{'overall':<28}{baseline.satisfaction:>10.1%}{report.satisfaction:>12.1%}")
    if report.failures():
        print("\nto review:")
        for f in report.failures():
            print(f"  - {f.category}: {f.subject}")


if __name__ == "__main__":
    raise SystemExit(main())
