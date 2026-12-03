import pytest

from classeur.generate import class_names, synthetic_cohort
from classeur.model import Problem


@pytest.fixture(scope="session")
def problem() -> Problem:
    return Problem(synthetic_cohort(60, n_classes=3, seed=7), class_names("CE2", 3))
