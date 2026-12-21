"""The metric (BIC/AIC) that the current search optimizes. Lower is better."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from src.models.project.choice_model import ChoiceModel


class OptimizationMetric:
    """
    Shared by every collaborator that needs "the" metric (eliminator, estimator, history), so none of them needs a
    reference to the estimator. The estimator sets ``name`` at the start of a run.

    :param reader: ``(model, metric_name) -> value``, e.g. a wrapper around ``get_model_metric``.
    """

    def __init__(self, reader: Callable[["ChoiceModel", str], float], name: str = "") -> None:
        self._reader = reader
        self.name = name

    def of(self, model: "ChoiceModel") -> float:
        return self._reader(model, self.name)

    def read(self, model: "ChoiceModel", name: str) -> float:
        """A specific metric regardless of the optimised one (the history records BIC and AIC)."""
        return self._reader(model, name)
