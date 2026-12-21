"""Collects one row per estimated model and writes the comparison table."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

import pandas as pd

if TYPE_CHECKING:
    from src.models.project.choice_model import ChoiceModel


class HistoryRecorder:
    def __init__(self, metric_of: Callable[["ChoiceModel", str], float]) -> None:
        self._metric_of = metric_of
        self._rows: list[dict[str, Any]] = []

    @property
    def rows(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self._rows]

    def record(
        self,
        *,
        iteration_count: int,
        model_id: int,
        choice_model: "ChoiceModel",
        interaction_phase: bool = False,
        is_winner: bool = False,
    ) -> None:
        self._rows.append(
            {
                "model_id": iteration_count * 1000 + model_id,
                "iteration_count": iteration_count,
                "BIC": self._metric_of(choice_model, "BIC"),
                "AIC": self._metric_of(choice_model, "AIC"),
                "model_name": choice_model.name,
                "interaction_phase": interaction_phase,
                "is_iteration_winner": is_winner,
            }
        )

    def save(self, path: Path) -> None:
        pd.DataFrame(self._rows).to_csv(path, index=False)
