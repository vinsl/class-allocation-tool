"""Domain model: students, the allocation problem, and name resolution.

Everything the solver needs is precomputed once in `Problem`, so the hot loop
works on integer indices and plain lists rather than on names and dicts.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

MAX_WITH_REQUESTS = 4


@dataclass(frozen=True)
class Student:
    name: str
    gender: str  # "F" or "M"
    previous_class: str
    english: int  # 1-5
    french: int  # 1-5
    maths: int  # 1-5
    behaviour: int  # 1-5, 5 = most support needed
    individual_plan: bool = False
    with_requests: tuple[str, ...] = ()
    without_requests: tuple[str, ...] = ()
    forbidden_class: str | None = None

    def __post_init__(self) -> None:
        if self.gender not in ("F", "M"):
            raise ValueError(f"{self.name}: gender must be 'F' or 'M', got {self.gender!r}")
        for attr in ("english", "french", "maths", "behaviour"):
            value = getattr(self, attr)
            if not 1 <= value <= 5:
                raise ValueError(f"{self.name}: {attr} must be between 1 and 5, got {value}")


def normalise(text: str) -> str:
    """Matching key for a name: trimmed, lower-case, accents removed, single spaces."""
    decomposed = unicodedata.normalize("NFKD", text)
    no_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(no_accents.lower().split())


class NameIndex:
    """Resolves the free-text names teachers type into cohort indices.

    Accepts "Dupont Léa" for "Léa Dupont" (reversed tokens) and ignores accents
    and spacing. A key shared by two students is ambiguous and never resolves.
    """

    def __init__(self, names: list[str]) -> None:
        self._index: dict[str, int | None] = {}
        for i, name in enumerate(names):
            key = normalise(name)
            keys = {key, " ".join(reversed(key.split()))}
            for k in keys:
                self._index[k] = None if k in self._index and self._index[k] != i else i

    def resolve(self, name: str) -> int | None:
        return self._index.get(normalise(name)) if name else None


@dataclass
class Problem:
    """A cohort plus the class configuration, compiled for the solver."""

    students: list[Student]
    class_names: list[str]
    capacities: list[int] = field(init=False)
    with_of: list[tuple[int, ...]] = field(init=False)
    without_of: list[frozenset[int]] = field(init=False)
    forbidden_of: list[int | None] = field(init=False)
    unresolved: list[str] = field(init=False)

    def __post_init__(self) -> None:
        n, k = len(self.students), len(self.class_names)
        if k < 1:
            raise ValueError("At least one class is required")
        if n < k:
            raise ValueError(f"{n} students cannot fill {k} classes")

        q, r = divmod(n, k)
        self.capacities = [q + 1 if c < r else q for c in range(k)]

        names = NameIndex([s.name for s in self.students])
        classes = NameIndex(self.class_names)
        self.unresolved = []

        self.with_of = []
        without_sets: list[set[int]] = [set() for _ in range(n)]
        self.forbidden_of = []
        for i, s in enumerate(self.students):
            resolved: list[int] = []
            for ref in s.with_requests:
                j = self._resolve(names, ref, s.name, "WITH")
                if j is not None and j != i and j not in resolved:
                    resolved.append(j)
            self.with_of.append(tuple(resolved[:MAX_WITH_REQUESTS]))

            for ref in s.without_requests:
                j = self._resolve(names, ref, s.name, "WITHOUT")
                if j is not None and j != i:
                    # Symmetrise: if A must not be with B, B must not be with A.
                    without_sets[i].add(j)
                    without_sets[j].add(i)

            self.forbidden_of.append(
                self._resolve(classes, s.forbidden_class, s.name, "forbidden class")
                if s.forbidden_class
                else None
            )
        self.without_of = [frozenset(w) for w in without_sets]

    def _resolve(self, index: NameIndex, ref: str | None, owner: str, kind: str) -> int | None:
        j = index.resolve(ref or "")
        if j is None and ref:
            self.unresolved.append(f"{owner}: {kind} '{ref}' not found or ambiguous")
        return j

    @property
    def n_students(self) -> int:
        return len(self.students)

    @property
    def n_classes(self) -> int:
        return len(self.class_names)
