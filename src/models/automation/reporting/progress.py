"""What the automatic estimator reports to the outside (UI progress, winners of the iterations)."""

from __future__ import annotations

from typing import Any, Protocol, Sequence


class ProgressReporter(Protocol):
    """Structural type: the existing ``AutomationProgress`` already satisfies it, nothing has to inherit from it."""

    @property
    def iteration_winners(self) -> Sequence[Any]:
        """Winning parameters so far; the interaction phase crosses them."""

    def update_metric(self, *, metric: str) -> None: ...

    def update_score(self, *, score: float) -> None: ...

    def update_preprocessing(self, *, correlation_status: bool, lasso_filter_status: bool) -> None: ...

    def update_iteration_start(self, *, current_iteration: int, cores_count: int) -> None: ...

    def add_winning_parameter(self, parameter: Any) -> None: ...

    def update_if_done(self) -> None: ...
