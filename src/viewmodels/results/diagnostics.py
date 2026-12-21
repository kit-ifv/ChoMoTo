from dataclasses import dataclass, field

from src.viewmodels.results.model_comparison import NO_VALUE


@dataclass(frozen=True)
class Diagnostics:
    """The estimation diagnostics of a single model."""

    relative_convergence: str = NO_VALUE
    aic: str = NO_VALUE
    bic: str = NO_VALUE
    time_taken: str = NO_VALUE
    times_available: dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_model(cls, model) -> "Diagnostics":
        """Creates the diagnostics of a model. Missing models or results lead to empty values."""
        if not model or not model.model_result:
            return cls()

        result = model.model_result
        meta = result.meta_data
        times: dict[str, float] = next((r.values for r in result.overview if r.title == "Times available"), {})
        return cls(
            relative_convergence=meta.get("Estimation diagnosis", NO_VALUE),
            aic=meta.get("AIC", NO_VALUE),
            bic=meta.get("BIC", NO_VALUE),
            time_taken=meta.get("Time taken (hh:mm:ss)", NO_VALUE),
            times_available=times,
        )
