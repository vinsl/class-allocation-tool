import random

import pytest

from classeur.cost import CostModel
from classeur.model import Problem, Student
from classeur.report import evaluate
from classeur.solver import (
    InfeasibleError,
    SearchSettings,
    allocate,
    check_integrity,
    random_allocation,
)

FAST = SearchSettings(attempts=3)


def test_result_is_a_valid_allocation(problem):
    result = allocate(problem, settings=FAST, seed=1)
    check_integrity(problem, result.classes)  # raises on any violation


def test_forbidden_classes_are_never_used(problem):
    assert any(f is not None for f in problem.forbidden_of)
    result = allocate(problem, settings=FAST, seed=2)
    for k, members in enumerate(result.classes):
        assert all(problem.forbidden_of[i] != k for i in members)


def test_same_seed_same_result(problem):
    a = allocate(problem, settings=FAST, seed=42)
    b = allocate(problem, settings=FAST, seed=42)
    assert a.classes == b.classes and a.cost == b.cost


def test_optimised_beats_random_baseline(problem):
    model = CostModel(problem)
    baseline = random_allocation(problem, seed=0)
    result = allocate(problem, settings=FAST, seed=0)
    assert result.cost < model.total(baseline)
    assert evaluate(problem, result.classes).satisfaction > evaluate(problem, baseline).satisfaction


def test_class_costs_add_up_to_total(problem):
    """The solver re-scores only the two classes it touches; that is only
    correct if the global cost is exactly the sum of the class costs."""
    model = CostModel(problem)
    rng = random.Random(0)
    for _ in range(20):
        classes = random_allocation(problem, seed=rng.randrange(10**6))
        parts = sum(sum(model.breakdown(m, k).values()) for k, m in enumerate(classes))
        assert model.total(classes) == pytest.approx(parts)


def test_impossible_forbidden_constraints_raise():
    students = [
        Student(f"S{i} X", "F", "A", 3, 3, 3, 2, forbidden_class="C1" if i < 3 else None) for i in range(4)
    ]
    # Three students cannot all fit in C2, whose capacity is 2.
    with pytest.raises(InfeasibleError):
        allocate(Problem(students, ["C1", "C2"]), settings=FAST, seed=0)


def test_progress_is_reported(problem):
    seen = []
    allocate(problem, settings=FAST, seed=0, on_progress=lambda a, n, c: seen.append((a, n)))
    assert seen == [(1, 3), (2, 3), (3, 3)]
