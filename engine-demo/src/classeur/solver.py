"""Search: difficulty-ordered greedy build, then local search, best of N attempts.

The forbidden-class rule is hard: it is filtered out of every placement, move
and swap, and checked again before a result is returned. Everything else is a
weighted trade-off handled by the cost function.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from .cost import CostModel, Weights
from .model import Problem


class InfeasibleError(RuntimeError):
    """No allocation can respect the hard constraints for this input."""


@dataclass
class Allocation:
    classes: list[list[int]]  # student indices per class
    cost: float
    attempt: int
    seed: int | None


@dataclass(frozen=True)
class SearchSettings:
    attempts: int = 10
    max_passes: int = 30  # local-search passes per attempt
    swap_candidates: int = 10  # partners tried per student and pass


Progress = Callable[[int, int, float], None]  # (attempt, attempts, best cost)


def allocate(
    problem: Problem,
    weights: Weights | None = None,
    settings: SearchSettings | None = None,
    seed: int | None = None,
    on_progress: Progress | None = None,
) -> Allocation:
    """Run `settings.attempts` independent attempts and keep the cheapest."""
    settings = settings or SearchSettings()
    model = CostModel(problem, weights)
    rng = random.Random(seed)
    best: Allocation | None = None

    for attempt in range(1, settings.attempts + 1):
        classes = _greedy(model, rng)
        if classes is not None:
            _local_search(model, classes, rng, settings)
            check_integrity(problem, classes)
            cost = model.total(classes)
            if best is None or cost < best.cost:
                best = Allocation(classes, cost, attempt, seed)
        if on_progress:
            on_progress(attempt, settings.attempts, best.cost if best else float("inf"))

    if best is None:
        raise InfeasibleError("No attempt produced an allocation respecting forbidden classes")
    return best


def random_allocation(problem: Problem, seed: int | None = None) -> list[list[int]]:
    """Baseline: shuffle and deal into classes of the right size. No optimisation."""
    order = list(range(problem.n_students))
    random.Random(seed).shuffle(order)
    classes, start = [], 0
    for cap in problem.capacities:
        classes.append(order[start : start + cap])
        start += cap
    return classes


def check_integrity(problem: Problem, classes: list[list[int]]) -> None:
    """Every student placed exactly once, sizes balanced, no forbidden placement."""
    placed = sorted(i for members in classes for i in members)
    if placed != list(range(problem.n_students)):
        raise AssertionError("Allocation lost or duplicated students")
    sizes = [len(m) for m in classes]
    if max(sizes) - min(sizes) > 1:
        raise AssertionError(f"Unbalanced class sizes: {sizes}")
    for k, members in enumerate(classes):
        for i in members:
            if problem.forbidden_of[i] == k:
                raise AssertionError(f"{problem.students[i].name} placed in forbidden class")


# --- construction -----------------------------------------------------------


def _difficulty(problem: Problem, i: int) -> tuple[int, ...]:
    """Most constrained students first, so they still have a choice of class."""
    return (
        problem.forbidden_of[i] is not None,
        len(problem.with_of[i]) + len(problem.without_of[i]),
        len(problem.without_of[i]),
        problem.students[i].behaviour,
    )


def _greedy(model: CostModel, rng: random.Random) -> list[list[int]] | None:
    p = model.problem
    order = list(range(p.n_students))
    rng.shuffle(order)  # random tie order between equally difficult students
    order.sort(key=lambda i: _difficulty(p, i), reverse=True)

    classes: list[list[int]] = [[] for _ in range(p.n_classes)]
    costs = [0.0] * p.n_classes
    for i in order:
        best_k, best_cost, best_delta = -1, 0.0, float("inf")
        for k, members in enumerate(classes):
            if len(members) >= p.capacities[k] or p.forbidden_of[i] == k:
                continue
            new_cost = model.class_cost(members + [i], k)
            delta = new_cost - costs[k] + rng.random() * 1e-6
            if delta < best_delta:
                best_k, best_cost, best_delta = k, new_cost, delta
        if best_k < 0:
            return None
        classes[best_k].append(i)
        costs[best_k] = best_cost
    return classes


# --- improvement -------------------------------------------------------------


def _local_search(
    model: CostModel, classes: list[list[int]], rng: random.Random, settings: SearchSettings
) -> None:
    """First-improvement moves and swaps until a full pass changes nothing."""
    p = model.problem
    low = min(p.capacities)
    costs = [model.class_cost(m, k) for k, m in enumerate(classes)]
    where = {i: k for k, members in enumerate(classes) for i in members}

    def accept(a: int, b: int, new_a: list[int], new_b: list[int]) -> bool:
        ca, cb = model.class_cost(new_a, a), model.class_cost(new_b, b)
        if ca + cb < costs[a] + costs[b] - 1e-9:
            classes[a], classes[b], costs[a], costs[b] = new_a, new_b, ca, cb
            return True
        return False

    for _ in range(settings.max_passes):
        improved = False
        students = list(range(p.n_students))
        rng.shuffle(students)
        for i in students:
            a = where[i]
            # Move: allowed while every class stays within one student of the others.
            if len(classes[a]) > low:
                for b in rng.sample(range(p.n_classes), p.n_classes):
                    if b == a or len(classes[b]) > low or p.forbidden_of[i] == b:
                        continue
                    if accept(a, b, [x for x in classes[a] if x != i], classes[b] + [i]):
                        where[i], a, improved = b, b, True
                        break
            # Swap with a sample of students from other classes.
            for j in rng.sample(students, min(settings.swap_candidates, len(students))):
                b = where[j]
                if b == a or p.forbidden_of[i] == b or p.forbidden_of[j] == a:
                    continue
                new_a = [x if x != i else j for x in classes[a]]
                new_b = [x if x != j else i for x in classes[b]]
                if accept(a, b, new_a, new_b):
                    where[i], where[j], a, improved = b, a, b, True
        if not improved:
            break
