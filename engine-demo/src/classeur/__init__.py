"""Classeur: balanced, explainable class allocation (public demonstration engine)."""

from .cost import CostModel, Weights
from .model import Problem, Student
from .report import Report, evaluate
from .solver import Allocation, InfeasibleError, SearchSettings, allocate, random_allocation

__all__ = [
    "Allocation",
    "CostModel",
    "InfeasibleError",
    "Problem",
    "Report",
    "SearchSettings",
    "Student",
    "Weights",
    "allocate",
    "evaluate",
    "random_allocation",
]
__version__ = "0.1.0"
