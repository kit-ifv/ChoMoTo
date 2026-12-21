"""Configuration of one backward-elimination run."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Callable, Optional

if TYPE_CHECKING:
    from src.models.project.choice_model import ChoiceModel

T_MANDATORY: float = 1.64
T_OPTIONAL: float = 1.96


class MetricGuard(Enum):
    """Condition on the optimization metric (BIC/AIC, lower is better) that a removal must satisfy."""

    NONE = "none"  # removal is unconditional
    NOT_WORSE = "not_worse"  # rejected only if the metric gets worse (non-finite metrics pass)
    IMPROVE = "improve"  # rejected unless the metric gets strictly better


class FailureMode(Enum):
    """What happens if a removal is impossible, the run fails/has no usable t-ratios or the guard rejects it."""

    STOP = "stop"  # end the elimination, keep the current model
    SKIP = "skip"  # blacklist the parameter and try the next worse one


@dataclass(frozen=True)
class EliminationPolicy:
    """
    Parameters with |t| < ``mandatory_t`` are in the mandatory tier (checked against ``mandatory_guard``).
    If ``optional_t`` is set, parameters with ``mandatory_t <= |t| < optional_t`` form the optional tier (checked
    against ``optional_guard``). Parameters above the highest threshold are never removed. Boxcox lambdas are never
    removed. Non-finite t-ratios count as 0 and are therefore removed first.
    """

    mandatory_t: float
    name_factory: Callable[[int], str]
    optional_t: Optional[float] = None
    mandatory_guard: MetricGuard = MetricGuard.NONE
    optional_guard: MetricGuard = MetricGuard.NOT_WORSE
    on_failure: FailureMode = FailureMode.SKIP
    scope: Callable[[str], bool] = lambda estimate_name: True
    on_accept: Optional[Callable[["ChoiceModel"], None]] = None

    @property
    def threshold(self) -> float:
        return self.optional_t if self.optional_t is not None else self.mandatory_t

    def guard_for(self, t_ratio: float) -> MetricGuard:
        return self.mandatory_guard if t_ratio < self.mandatory_t else self.optional_guard


def final_prune_policy(base_name: str, iteration: int) -> EliminationPolicy:
    """
    Global backward elimination: |t| < 1.64 always removed, 1.64 <= |t| < 1.96 only if the metric does not worsen.
    Failures blacklist the parameter and continue with the next worse one.
    """
    return EliminationPolicy(
        mandatory_t=T_MANDATORY,
        optional_t=T_OPTIONAL,
        name_factory=lambda step: f"{base_name}_FINALPRUNE_I{iteration}_M{step}",
        mandatory_guard=MetricGuard.NONE,
        optional_guard=MetricGuard.NOT_WORSE,
        on_failure=FailureMode.SKIP,
    )


def block_prune_policy(
    winning_model_name: str,
    column_name: str,
    on_accept: Optional[Callable[["ChoiceModel"], None]] = None,
) -> EliminationPolicy:
    """
    Pruning of the parameter block that a sweep winner introduced: only estimates of ``column_name``, only
    |t| < 1.64, every removal must strictly improve the metric, the first failure ends the pruning.
    """
    return EliminationPolicy(
        mandatory_t=T_MANDATORY,
        optional_t=None,
        name_factory=lambda step: f"{winning_model_name}_pruned_{step}",
        mandatory_guard=MetricGuard.IMPROVE,
        on_failure=FailureMode.STOP,
        scope=lambda estimate_name: column_name in estimate_name,
        on_accept=on_accept,
    )
