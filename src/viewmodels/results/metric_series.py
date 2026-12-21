import math
from collections.abc import Callable
from dataclasses import dataclass

from src.viewmodels.results.model_comparison import ModelComparison


@dataclass(frozen=True)
class ModelStatistics:
    """The numeric fit statistics of one model. Missing values are None."""

    name: str
    aic: float | None
    bic: float | None
    ll: float | None

    @classmethod
    def from_comparison(cls, comparison: ModelComparison) -> "ModelStatistics":
        return cls(comparison.name, _to_number(comparison.aic), _to_number(comparison.bic), _to_number(comparison.ll))


@dataclass(frozen=True)
class MetricSeries:
    """The progress of one metric across the models. For every metric, lower is better."""

    title: str
    models: list[ModelStatistics]
    values: list[float | None]

    @property
    def best_index(self) -> int | None:
        """The index of the model with the lowest value, or None if there are no values."""
        candidates = [(value, index) for index, value in enumerate(self.values) if value is not None]
        return min(candidates)[1] if candidates else None


# Title -> how to read the value. A new graph only needs a new entry.
_METRICS: dict[str, Callable[[ModelStatistics], float | None]] = {
    "AIC": lambda model: model.aic,
    "BIC": lambda model: model.bic,
}


def build_metric_series(comparisons: list[ModelComparison]) -> list[MetricSeries]:
    """Creates one series per metric. Models without any statistics are left out."""
    models = [ModelStatistics.from_comparison(comparison) for comparison in comparisons]
    models = [m for m in models if (m.aic, m.bic, m.ll) != (None, None, None)]
    if not models:
        return []
    return [MetricSeries(title, models, [read(m) for m in models]) for title, read in _METRICS.items()]


def _to_number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None
