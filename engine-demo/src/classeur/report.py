"""Plain-language checks on an allocation, for the people who review it.

The cost is useful to compare two allocations of the same cohort, but it means
nothing to a teacher. This module turns an allocation into yes/no checks
("is Léa with at least one friend she asked for?") and a satisfaction rate:
the share of checks that pass.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .cost import GENDER_FLOOR, PREVIOUS_CLASS_CEILING, SCORES, Targets
from .model import Problem

MEAN_TOLERANCE = 0.25  # class average within ±0.25 of the cohort average (1-5 scale)


@dataclass(frozen=True)
class Check:
    category: str
    subject: str  # a student, a pair or a class
    passed: bool


@dataclass(frozen=True)
class ClassStats:
    name: str
    size: int
    boys_share: float
    means: dict[str, float]
    individual_plans: int
    behaviour_5: int
    top_previous_class: str
    top_previous_share: float


@dataclass(frozen=True)
class Report:
    checks: list[Check]
    classes: list[ClassStats]

    @property
    def satisfaction(self) -> float:
        return sum(c.passed for c in self.checks) / len(self.checks) if self.checks else 1.0

    def by_category(self) -> dict[str, tuple[int, int]]:
        """category -> (passed, total)"""
        out: dict[str, tuple[int, int]] = {}
        for c in self.checks:
            ok, total = out.get(c.category, (0, 0))
            out[c.category] = (ok + c.passed, total + 1)
        return out

    def failures(self) -> list[Check]:
        return [c for c in self.checks if not c.passed]


def evaluate(problem: Problem, classes: list[list[int]]) -> Report:
    st, names = problem.students, problem.class_names
    where = {i: k for k, members in enumerate(classes) for i in members}
    targets = Targets.of(problem)
    checks: list[Check] = []

    for i, wanted in enumerate(problem.with_of):
        if wanted:
            ok = any(where[j] == where[i] for j in wanted)
            checks.append(Check("Friend request (WITH)", st[i].name, ok))

    for i, avoid in enumerate(problem.without_of):
        for j in avoid:
            if j > i:
                pair = f"{st[i].name} / {st[j].name}"
                checks.append(Check("Kept apart (WITHOUT)", pair, where[i] != where[j]))

    for i, k in enumerate(problem.forbidden_of):
        if k is not None:
            checks.append(Check("Forbidden class", st[i].name, where[i] != k))

    stats: list[ClassStats] = []
    for k, members in enumerate(classes):
        cs = [st[i] for i in members]
        size = len(cs)
        boys = sum(s.gender == "M" for s in cs) / size
        means = {a: sum(getattr(s, a) for s in cs) / size for a in SCORES}
        top, count = Counter(s.previous_class for s in cs).most_common(1)[0]
        stats.append(
            ClassStats(
                name=names[k],
                size=size,
                boys_share=boys,
                means=means,
                individual_plans=sum(s.individual_plan for s in cs),
                behaviour_5=sum(s.behaviour == 5 for s in cs),
                top_previous_class=top,
                top_previous_share=count / size,
            )
        )
        checks.append(Check("Gender balance", names[k], min(boys, 1 - boys) >= GENDER_FLOOR))
        checks.append(Check("Mixed previous classes", names[k], count / size <= PREVIOUS_CLASS_CEILING))
        for a in SCORES:
            close = abs(means[a] - targets.means[a]) <= MEAN_TOLERANCE
            checks.append(Check(f"Balanced {a}", names[k], close))

    return Report(checks, stats)
