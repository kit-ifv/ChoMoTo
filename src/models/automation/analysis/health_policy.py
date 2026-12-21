"""Health gate: decides whether a model may be accepted as baseline the following iteration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from .estimate_tables import ESTIMATE_TITLE, EstimateTables, is_finite

DIAGNOSIS_KEY = "Estimation diagnosis"
UNFAVORABLE = "unfavorable"


@dataclass(frozen=True)
class HealthPolicy:
    """
    A model may only become the new base (= warm start of all following iterations) if its estimates are sane.
    Quasi-separated or weakly identified parameters typically show up as huge betas and/or huge or non-finite
    standard errors, even if the optimizer reports a nominally successful convergence.
    Both bounds are heuristics and scale-dependent: adjust them to the scaling of your variables.
    """

    max_abs_beta: float = 15.0
    max_std_error: float = 50.0  # kept for configuration compatibility; see ModelHealthChecker.problem_parameters


@dataclass(frozen=True)
class HealthReport:
    healthy: bool
    reason: str = ""

    def __iter__(self):  # allows ``healthy, reason = checker.assess(...)``
        yield self.healthy
        yield self.reason


class ModelHealthChecker:
    """
    A model passes if
      1. it has a result,
      2. its estimation diagnosis is not "unfavorable", and
      3. it introduces no NEW problematic parameter compared to the baseline.

    Only problems that are new relative to the baseline count, so legitimately odd parameters that every model
    inherits (e.g. a fixed reference constant without a standard error) cannot block all candidates forever.

    Missing s.e./t-ratio tables are NOT a problem: regular sweep runs do not compute a Hessian. Use
    ``is_singular_covariance`` only on runs that requested a Hessian.
    """

    def __init__(self, policy: HealthPolicy = HealthPolicy(), logger: Optional[logging.Logger] = None) -> None:
        self._policy = policy
        self._logger = logger or logging.getLogger(__name__)
        self._missing_estimates_warned = False

    def assess(
        self, result: Optional[object], baseline_result: Optional[object] = None, *, is_baseline: bool = False
    ) -> HealthReport:
        """
        :param result: model result to assess.
        :param baseline_result: result of the model it was derived from; problems that already exist there are ignored.
        :param is_baseline: True if ``result`` IS the baseline (nothing can be "new" then).
        """
        if result is None:
            return HealthReport(False, "no estimation result")
        if UNFAVORABLE in self._diagnosis(result):
            return HealthReport(False, "unfavorable convergence")

        problems: dict[str, str] = {}
        if not is_baseline:
            problems = self.problem_parameters(result)
            if baseline_result is not None:
                inherited = self.problem_parameters(baseline_result)
                problems = {n: r for n, r in problems.items() if n not in inherited}

        if problems:
            shown = "; ".join(f"{n}: {r}" for n, r in list(problems.items())[:5])
            more = f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""
            return HealthReport(False, f"unhealthy estimates - {shown}{more}")
        return HealthReport(True)

    def problem_parameters(self, result: object) -> dict[str, str]:
        """Parameters with a non-finite or too large estimate, or a non-finite standard error."""
        tables = EstimateTables.from_result(result)
        if not tables.has_estimates:
            if not self._missing_estimates_warned:
                self._logger.warning(
                    f"Health gate inactive: no '{ESTIMATE_TITLE}' table found in the result. "
                    f"Available tables: {tables.titles}."
                )
                self._missing_estimates_warned = True
            return {}

        problems: dict[str, str] = {}
        for name, value in tables.betas.items():
            if not is_finite(value):
                problems[name] = "non-finite estimate"
            elif abs(float(value)) > self._policy.max_abs_beta:
                problems[name] = f"|beta|={abs(float(value)):.1f} > {self._policy.max_abs_beta:g}"

        for name, std_error in tables.std_errors.items():
            if name not in problems and not is_finite(std_error):
                problems[name] = "non-finite s.e. (singular Hessian?)"
        return problems

    @staticmethod
    def is_singular_covariance(result: Optional[object]) -> bool:
        """
        True if estimates exist but no s.e./t-ratio table contains a finite value (how Apollo reports a singular
        BHHH/Hessian matrix: the run "succeeds" but every s.e./t-ratio is NA, which the OutputReader drops).
        """
        if result is None:
            return False
        tables = EstimateTables.from_result(result)
        return tables.has_estimates and not tables.has_usable_covariance

    @staticmethod
    def _diagnosis(result: object) -> str:
        try:
            return str(result.meta_data[DIAGNOSIS_KEY]).lower()
        except (AttributeError, KeyError, TypeError):
            return ""
