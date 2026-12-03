"""Synthetic cohorts. No real student data is used anywhere in this repository.

The generator mimics the shape of a real primary cohort: students come from a
few previous classes, mostly ask for friends from that same class, a handful
of pairs must be separated, and a few students have a class they must avoid.
"""

from __future__ import annotations

import random

from .model import Student

FIRST_F = (
    "Léa Chloé Inès Jade Louise Zoé Alice Lina Rose Anna Mila Ambre Julia Nora Emma "
    "Maya Lucie Sofia Clara Iris"
).split()
FIRST_M = (
    "Hugo Louis Noah Arthur Jules Adam Léo Gabriel Raphaël Nathan Tom Sacha Paul Liam Eliott Victor "
    "Malo Ethan Oscar Théo"
).split()
LAST = (
    "Martin Bernard Dubois Thomas Robert Richard Petit Durand Leroy Moreau Simon Laurent "
    "Lefèvre Michel Garcia David Bertrand Roux Vincent Fournier Morel Girard André Mercier "
    "Blanc Guérin Boyer Garnier Chevalier François Legrand Gauthier Perrin Robin Clément "
    "Morin Nicolas Henry Roussel Mathieu Smith Nguyen Brown Wilson Taylor Chen Kelly Murphy"
).split()


def _score(rng: random.Random, centre: float) -> int:
    return max(1, min(5, round(rng.gauss(centre, 0.9))))


def synthetic_cohort(
    n_students: int = 100,
    n_previous_classes: int = 4,
    n_classes: int = 4,
    previous_prefix: str = "CE1",
    next_prefix: str = "CE2",
    seed: int | None = 0,
) -> list[Student]:
    rng = random.Random(seed)

    names: list[tuple[str, str]] = []  # (full name, gender)
    seen: set[str] = set()
    while len(names) < n_students:
        gender = rng.choice("FM")
        first = rng.choice(FIRST_F if gender == "F" else FIRST_M)
        full = f"{first} {rng.choice(LAST)}"
        if full not in seen:
            seen.add(full)
            names.append((full, gender))

    previous = [f"{previous_prefix} {chr(ord('A') + c)}" for c in range(n_previous_classes)]
    prev_of = [previous[i % n_previous_classes] for i in range(n_students)]
    rng.shuffle(prev_of)
    by_prev = {p: [i for i in range(n_students) if prev_of[i] == p] for p in previous}

    withs: list[list[str]] = [[] for _ in range(n_students)]
    withouts: list[list[str]] = [[] for _ in range(n_students)]
    for i in range(n_students):
        if rng.random() < 0.85:  # most students name friends, usually classmates
            pool = by_prev[prev_of[i]] if rng.random() < 0.75 else range(n_students)
            friends = rng.sample([j for j in pool if j != i], k=rng.randint(1, 4))
            withs[i] = [names[j][0] for j in friends]
    for _ in range(max(1, n_students // 10)):
        a, b = rng.sample(range(n_students), 2)
        withouts[a].append(names[b][0])

    students = []
    for i, (name, gender) in enumerate(names):
        level = rng.gauss(3.0, 0.6)  # one underlying level drives the three subjects
        behaviour = 5 if rng.random() < 0.05 else _score(rng, 2.2)
        forbidden = f"{next_prefix} {rng.randint(1, n_classes)}" if rng.random() < 0.04 else None
        students.append(
            Student(
                name=name,
                gender=gender,
                previous_class=prev_of[i],
                english=_score(rng, level),
                french=_score(rng, level),
                maths=_score(rng, level),
                behaviour=behaviour,
                individual_plan=rng.random() < 0.3,
                with_requests=tuple(withs[i]),
                without_requests=tuple(withouts[i]),
                forbidden_class=forbidden,
            )
        )
    return students


def class_names(prefix: str, n_classes: int) -> list[str]:
    return [f"{prefix} {k}" for k in range(1, n_classes + 1)]
