import pytest

from classeur.model import NameIndex, Problem, Student, normalise


def student(name, **kw):
    defaults = dict(gender="F", previous_class="CE1 A", english=3, french=3, maths=3, behaviour=2)
    return Student(name=name, **{**defaults, **kw})


def test_normalise_ignores_case_accents_and_spacing():
    assert normalise("  Léa   DUBOIS ") == "lea dubois"


def test_name_index_accepts_reversed_order():
    index = NameIndex(["Léa Dubois", "Hugo Martin"])
    assert index.resolve("dubois lea") == 0
    assert index.resolve("Hugo  Martin") == 1
    assert index.resolve("Nobody") is None


def test_ambiguous_names_never_resolve():
    index = NameIndex(["Léa Dubois", "Lea Dubois"])
    assert index.resolve("Léa Dubois") is None


def test_capacities_differ_by_at_most_one():
    p = Problem([student(f"S{i} X") for i in range(10)], ["C1", "C2", "C3"])
    assert sorted(p.capacities) == [3, 3, 4]


def test_without_is_symmetric_and_with_is_cleaned():
    p = Problem(
        [
            student(
                "Ana A",
                with_requests=("Ana A", "Ben B", "ben b", "Ghost G"),
                without_requests=("Cy C",),
            ),
            student("Ben B"),
            student("Cy C"),
        ],
        ["C1", "C2"],
    )
    assert p.with_of[0] == (1,)  # self, duplicate and unknown names dropped
    assert 2 in p.without_of[0] and 0 in p.without_of[2]
    assert any("Ghost G" in w for w in p.unresolved)


def test_invalid_scores_are_rejected():
    with pytest.raises(ValueError, match="between 1 and 5"):
        student("Bad Score", maths=7)


def test_more_classes_than_students_is_rejected():
    with pytest.raises(ValueError):
        Problem([student("Only One")], ["C1", "C2"])
