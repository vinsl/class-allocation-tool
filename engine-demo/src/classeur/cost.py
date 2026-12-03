"""Weighted cost function. Lower is better.

Every criterion is expressed per class, so the global cost is the sum of the
class costs. A move or a swap only touches two classes, which lets the solver
re-score those two instead of the whole allocation.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass

from .model import Problem

GENDER_FLOOR = 0.35  # a class below 35% boys or girls is penalised
PREVIOUS_CLASS_CEILING = 0.60  # a class with over 60% from one former class is penalised
SCORES = ("behaviour", "english", "french", "maths")


@dataclass(frozen=True)
class Weights:
    """Relative influence of each criterion. Not probabilities; 0 disables one."""

    behaviour: float = 2.0
    english: float = 0.5
    french: float = 0.5
    maths: float = 0.5
    gender_mix: float = 2.0
    individual_plans: float = 4.0
    behaviour_5_spread: float = 2.0
    no_with_satisfied: float = 8.0
    without_together: float = 12.0
    forbidden_class: float = 15.0
    gender_imbalance: float = 8.0
    previous_class_dominance: float = 6.0

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class Targets:
    """Cohort-wide values each class should resemble."""

    means: dict[str, float]
    boys_share: float
    plans_share: float
    behaviour_5_per_class: float

    @classmethod
    def of(cls, problem: Problem) -> Targets:
        st, n = problem.students, problem.n_students
        return cls(
            means={a: sum(getattr(s, a) for s in st) / n for a in SCORES},
            boys_share=sum(s.gender == "M" for s in st) / n,
            plans_share=sum(s.individual_plan for s in st) / n,
            behaviour_5_per_class=sum(s.behaviour == 5 for s in st) / problem.n_classes,
        )


class CostModel:
    def __init__(self, problem: Problem, weights: Weights | None = None) -> None:
        self.problem = problem
        self.weights = weights or Weights()
        self.targets = Targets.of(problem)
        # Flat per-student rows so the hot loop avoids attribute lookups.
        prev_ids = {c: n for n, c in enumerate(sorted({s.previous_class for s in problem.students}))}
        self._rows = [
            (
                s.behaviour,
                s.english,
                s.french,
                s.maths,
                s.gender == "M",
                s.individual_plan,
                s.behaviour == 5,
                prev_ids[s.previous_class],
            )
            for s in problem.students
        ]

    def total(self, classes: list[list[int]]) -> float:
        return sum(self.class_cost(members, k) for k, members in enumerate(classes))

    def class_cost(self, members: list[int], k: int) -> float:
        return sum(self.breakdown(members, k).values())

    def breakdown(self, members: list[int], k: int) -> dict[str, float]:
        """Cost of class `k` holding `members`, split by criterion."""
        if not members:
            return {}
        w, t, p, rows = self.weights, self.targets, self.problem, self._rows
        size = len(members)
        in_class = set(members)

        sums = [0, 0, 0, 0]
        boys = plans = b5 = no_with = without = forbidden = 0
        previous: Counter[int] = Counter()
        for i in members:
            beh, en, fr, ma, boy, plan, is_b5, prev = rows[i]
            sums[0] += beh
            sums[1] += en
            sums[2] += fr
            sums[3] += ma
            boys += boy
            plans += plan
            b5 += is_b5
            previous[prev] += 1
            wanted = p.with_of[i]
            if wanted and not any(j in in_class for j in wanted):
                no_with += 1
            for j in p.without_of[i]:
                if j > i and j in in_class:
                    without += 1
            if p.forbidden_of[i] == k:
                forbidden += 1

        parts: dict[str, float] = {}
        # Balance: class averages and shares should match the cohort.
        # Squared deviations are scaled by class size so that a criterion's
        # influence does not shrink as classes get bigger.
        for attr, total in zip(SCORES, sums, strict=True):
            parts[attr] = getattr(w, attr) * size * (total / size - t.means[attr]) ** 2
        boys_share = boys / size
        parts["gender_mix"] = w.gender_mix * size * (boys_share - t.boys_share) ** 2
        parts["individual_plans"] = w.individual_plans * size * (plans / size - t.plans_share) ** 2
        parts["behaviour_5_spread"] = w.behaviour_5_spread * (b5 - t.behaviour_5_per_class) ** 2

        # Relationships and the hard rule (also filtered out by the solver).
        parts["no_with_satisfied"] = w.no_with_satisfied * no_with
        parts["without_together"] = w.without_together * without
        parts["forbidden_class"] = w.forbidden_class * forbidden

        # Thresholds: only kick in past a limit, then grow with the excess.
        minority = min(boys_share, 1 - boys_share)
        parts["gender_imbalance"] = w.gender_imbalance * size * max(0.0, GENDER_FLOOR - minority)
        top_share = max(previous.values()) / size
        parts["previous_class_dominance"] = (
            w.previous_class_dominance * size * max(0.0, top_share - PREVIOUS_CLASS_CEILING)
        )
        return parts
