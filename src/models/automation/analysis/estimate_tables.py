"""
Read-only view on the estimate tables of a model result.

Single place that knows how Apollo output tables are named and how to read them. Pure: no logger, no calculator,
no ChoiceModel dependency - it only needs an object with an ``estimates`` attribute (the ``Result``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

# Normalized titles
ESTIMATE_TITLE = "estimate"
ROBUST_STD_ERROR_TITLE = "rob.s.e."
STD_ERROR_TITLE = "s.e."
ROBUST_T_RATIO_TITLE = "rob.t-ratio(0)"
T_RATIO_TITLE = "t-ratio(0)"

# Preference order: robust/Hessian-based first, classical/BHHH-based as fallback.
STD_ERROR_TITLES: tuple[str, ...] = (ROBUST_STD_ERROR_TITLE, STD_ERROR_TITLE)
T_RATIO_TITLES: tuple[str, ...] = (ROBUST_T_RATIO_TITLE, T_RATIO_TITLE)
COVARIANCE_TITLES: tuple[str, ...] = STD_ERROR_TITLES + T_RATIO_TITLES

BOXCOX_LAMBDA_PREFIX = "lambda_boxcox_"


def normalize_title(title: object) -> str:
    return str(title).lower().replace(" ", "")


def is_finite(value: object) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def is_boxcox_lambda(estimate_name: str) -> bool:
    return BOXCOX_LAMBDA_PREFIX in estimate_name


@dataclass(frozen=True)
class EstimateTables:
    """{normalized title: {parameter name: value}} of one model result."""

    tables: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_result(cls, result: Optional[object]) -> "EstimateTables":
        tables: dict[str, Mapping[str, Any]] = {}
        for entry in getattr(result, "estimates", None) or []:
            title = entry.get("title") if isinstance(entry, dict) else getattr(entry, "title", None)
            values = entry.get("values") if isinstance(entry, dict) else getattr(entry, "values", None)
            if title is None or not values:
                continue
            tables[normalize_title(title)] = values
        return cls(tables)

    @property
    def titles(self) -> list[str]:
        return sorted(self.tables)

    def table(self, title: str) -> Mapping[str, Any]:
        return self.tables.get(title) or {}

    @property
    def betas(self) -> Mapping[str, Any]:
        return self.table(ESTIMATE_TITLE)

    @property
    def std_errors(self) -> Mapping[str, Any]:
        """Robust standard errors if available, otherwise the classical ones, otherwise empty."""
        return self._first_non_empty(STD_ERROR_TITLES)

    @property
    def t_ratios(self) -> Mapping[str, Any]:
        """Robust t-ratios if available, otherwise the classical ones, otherwise empty."""
        return self._first_non_empty(T_RATIO_TITLES)

    @property
    def has_estimates(self) -> bool:
        return bool(self.betas)

    @property
    def has_usable_t_ratios(self) -> bool:
        return any(is_finite(t) for t in self.t_ratios.values())

    @property
    def has_usable_covariance(self) -> bool:
        """True if at least one s.e./t-ratio table contains a finite value (the information matrix was invertible)."""
        return any(is_finite(v) for title in COVARIANCE_TITLES for v in self.table(title).values())

    def _first_non_empty(self, titles: tuple[str, ...]) -> Mapping[str, Any]:
        return next((self.tables[t] for t in titles if self.tables.get(t)), {})
