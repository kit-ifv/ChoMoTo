"""One backward-elimination loop that serves block pruning and final pruning (see EliminationPolicy)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, Optional

from src.models.automation.analysis import EstimateTables
from src.models.automation.analysis.estimate_tables import is_boxcox_lambda, is_finite

from .elimination_policy import EliminationPolicy, FailureMode, MetricGuard
from .model_editor import ModelEditor

if TYPE_CHECKING:
    from src.models.project.choice_model import ChoiceModel

    from ..model_runner import ModelRunner


@dataclass(frozen=True)
class EliminationResult:
    model: "ChoiceModel"
    removed: tuple[str, ...] = ()
    # estimates in scope with |t| < mandatory_t that are still in the model (constants, failed removals, ...)
    unresolved: dict[str, float] = field(default_factory=dict)


class BackwardEliminator:
    def __init__(
        self,
        runner: "ModelRunner",
        editor: ModelEditor,
        metric_of: Callable[["ChoiceModel"], float],
        build_model: Callable[["ChoiceModel", str], "ChoiceModel"],
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """
        :param metric_of: optimization metric of a model, lower is better.
        :param build_model: ``(previous_model, name) -> new model`` (a copy that can be edited).
        """
        self._runner = runner
        self._editor = editor
        self._metric_of = metric_of
        self._build_model = build_model
        self._logger = logger or logging.getLogger(__name__)

    async def run(self, start: "ChoiceModel", policy: EliminationPolicy) -> EliminationResult:
        """
        :param start: a model that was already estimated WITH Hessian. Without usable
            t-ratios nothing can be pruned and ``start`` is returned unchanged.
        """
        current = start
        unprunable: set[str] = set()
        removed: list[str] = []
        attempts = 0

        while True:
            all_t = EstimateTables.from_result(current.model_result).t_ratios
            t_ratios = {
                name: (abs(float(t)) if is_finite(t) else 0.0)
                for name, t in all_t.items()
                if name not in unprunable and policy.scope(name) and not is_boxcox_lambda(name)
            }
            if not t_ratios:
                self._logger.info("Backward elimination: no removable estimates with t-ratios left. Finished.")
                break

            selected = None
            stop = False
            for name, t_stat in sorted(t_ratios.items(), key=lambda item: item[1]):
                if t_stat >= policy.threshold:
                    break
                candidate = self._build_model(current, policy.name_factory(attempts + 1))
                removal = self._editor.remove_estimate_and_cleanup(candidate, name)
                if removal.changed:
                    for column in removal.dropped_transformations:
                        self._logger.info(f"Backward elimination: removed unused transformation/lambda of '{column}'.")
                    selected = (candidate, name, t_stat)
                    break
                self._logger.info(f"Backward elimination: '{name}' (t-ratio {t_stat:.4f}) cannot be removed.")
                if policy.on_failure is FailureMode.STOP:
                    stop = True
                    break
                unprunable.add(name)

            if stop or selected is None:
                self._logger.info("Backward elimination: no removable insignificant parameter left. Finished.")
                break

            candidate, name, t_stat = selected
            attempts += 1
            tier_limit = policy.mandatory_t if t_stat < policy.mandatory_t else policy.threshold
            self._logger.info(
                f"Backward elimination step {attempts}: removing '{name}' (t-ratio {t_stat:.4f} < {tier_limit})"
            )
            await self._runner.run_one(candidate, previous_model=current, calculate_hessian=True)

            reason = self._rejection_reason(candidate, current, name, t_stat, policy)
            if reason:
                self._logger.warning(f"Backward elimination: {reason}")
                if policy.on_failure is FailureMode.STOP:
                    break
                unprunable.add(name)
                continue

            if policy.on_accept is not None:
                policy.on_accept(candidate)
            current = candidate
            removed.append(name)

        remaining = EstimateTables.from_result(current.model_result).t_ratios
        unresolved = {
            name: abs(float(t))
            for name, t in remaining.items()
            if is_finite(t) and abs(float(t)) < policy.mandatory_t and policy.scope(name) and not is_boxcox_lambda(name)
        }
        return EliminationResult(model=current, removed=tuple(removed), unresolved=unresolved)

    def _rejection_reason(
        self, candidate: "ChoiceModel", current: "ChoiceModel", name: str, t_stat: float, policy: EliminationPolicy
    ) -> str:
        """Empty string if the candidate may replace ``current``."""
        tables = EstimateTables.from_result(candidate.model_result)
        # A run can "succeed" without a usable Hessian (singular information matrix): all s.e./t-ratios are NA.
        # Such a model must never become the current model, the next step would find no t-ratios.
        if candidate.model_result is None or not tables.has_usable_t_ratios:
            return f"estimation after removing '{name}' failed or produced no usable t-ratios."

        new_metric, old_metric = self._metric_of(candidate), self._metric_of(current)
        guard = policy.guard_for(t_stat)
        if guard is MetricGuard.IMPROVE and new_metric >= old_metric:
            return f"removing '{name}' does not improve the metric ({old_metric:.2f} -> {new_metric:.2f})."
        if (
            guard is MetricGuard.NOT_WORSE
            and is_finite(new_metric)
            and is_finite(old_metric)
            and new_metric > old_metric
        ):
            return f"removing '{name}' worsens the metric ({old_metric:.2f} -> {new_metric:.2f})."

        # safety net against endless loops: the removed estimate must be gone from the new result
        if name in tables.t_ratios:
            return f"'{name}' is still estimated after removal."
        return ""
