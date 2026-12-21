"""
The pool of parameters that the automatic search still may add to the model.

Owns everything that used to be loose local state of ``estimate_model``: the candidate list, the last measured
improvement per candidate (for the shortlist) and the blocked correlation groups / transformation families.
Pure bookkeeping: no estimation, no ChoiceModel, no I/O.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any, Callable, Hashable, Iterable, Optional


@dataclass(frozen=True)
class SweepBatch:
    candidates: list
    is_full_sweep: bool


class CandidatePool:
    def __init__(
        self,
        parameters: Iterable[Any],
        *,
        group_of: Callable[[Any], Optional[set]],
        family_of: Callable[[Any], Hashable],
        shortlist_fraction: float = 1.0,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """
        :param group_of: correlation group of a parameter (``None`` is treated as empty).
        :param family_of: identifies a parameter together with all its transformations (ln, box-cox, ...); a
            family is mutually exclusive in the final model.
        :param shortlist_fraction: fraction of the pool that a shortlist iteration evaluates (capped by workers).
        """
        self._parameters: list = list(parameters)
        self._group_of = group_of
        self._family_of = family_of
        self._shortlist_fraction = shortlist_fraction
        self._logger = logger or logging.getLogger(__name__)

        self._gains: dict[tuple, float] = {}
        self._blocked_groups: set = set()
        self._blocked_families: set = set()

    def __len__(self) -> int:
        return len(self._parameters)

    @property
    def is_empty(self) -> bool:
        return not self._parameters

    @property
    def parameters(self) -> list:
        return list(self._parameters)

    @property
    def blocked_groups(self) -> frozenset:
        return frozenset(self._blocked_groups)

    @property
    def blocked_families(self) -> frozenset:
        return frozenset(self._blocked_families)

    @staticmethod
    def key(parameter: Any) -> tuple:
        """Identifies a candidate (including its transformation, so ln/box-cox variants are separate entries)."""
        return (parameter.column_name, parameter.name, parameter.transformation_type)

    def next_candidates(self, *, max_workers: int, force_full_sweep: bool) -> SweepBatch:
        """The full pool, or the shortlist of the ``min(4 * max_workers, fraction * size)`` most promising ones."""
        # 4 was chosen heuristically - an optimal size remains an open question
        size = min(4 * max_workers, math.ceil(self._shortlist_fraction * len(self._parameters)))
        candidates = list(self._parameters) if force_full_sweep else self._shortlist(size)
        return SweepBatch(candidates=candidates, is_full_sweep=len(candidates) >= len(self._parameters))

    def _shortlist(self, size: int) -> list:
        """Highest last measured improvement first. Never evaluated candidates rank first, failed ones last."""
        ranked = sorted(self._parameters, key=lambda p: self._gains.get(self.key(p), float("inf")), reverse=True)
        return ranked[:size]

    def record_gain(self, parameter: Any, gain: Optional[float]) -> None:
        """Remembers how much the candidate improved the metric; ``None`` = estimation failed/unusable."""
        self._gains[self.key(parameter)] = float("-inf") if gain is None else gain

    def accept(self, winner: Any) -> None:
        """The winner became part of the model: block its family and correlation group, drop it from the pool."""
        self._blocked_families.add(self._family_of(winner))
        winner_groups = self._group_of(winner) or set()
        if winner_groups:
            self._blocked_groups |= winner_groups
            self._logger.info(f"Blocking correlation groups {winner_groups} (winner: {self._label(winner)})")
            self._logger.info(f"blocked members: {self._blocked_groups}")

        self._parameters = [
            p
            for p in self._parameters
            if p is not winner
            and self._family_of(p) not in self._blocked_families
            and (self._group_of(p) or set()).isdisjoint(self._blocked_groups)
        ]

    def reject(self, parameter: Optional[Any]) -> None:
        """The candidate won a sweep but was rejected (singular Hessian, unhealthy estimates): remove it for good,
        a re-run would fail the same way. ``None`` is a no-op."""
        if parameter is None:
            return
        self.record_gain(parameter, None)
        remaining = [p for p in self._parameters if p is not parameter]
        if len(remaining) == len(self._parameters):
            # ``parameter`` is not the pool's own object (e.g. the copy that lives in a model): match by key.
            # Without this the rejected candidate would stay in the pool and win the next sweep again.
            remaining = [p for p in remaining if self.key(p) != self.key(parameter)]
        self._parameters = remaining

    def replace(self, parameters: Iterable[Any]) -> None:
        """Starts the next search phase with a new candidate list. Blocked groups/families and gains are kept."""
        self._parameters = list(parameters)

    @staticmethod
    def _label(parameter: Any) -> str:
        return f"{parameter.column_name}_{parameter.name}" if parameter.name is not None else str(parameter.column_name)
