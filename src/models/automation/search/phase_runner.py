"""
The search loop of ONE phase: sweep -> refine -> health gate -> accept / reject -> shortlist fallback.

Written once for all phases. Everything that touches estimation, files, the project or the UI is behind the
``SearchOperations`` protocol, everything about the candidate list behind ``CandidatePool``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional, Protocol

from .candidate_pool import CandidatePool
from .phases import SearchPhase


class PhaseOutcome(Enum):
    FINISHED = "finished"  # a full sweep over the whole pool found no improvement
    EXHAUSTED = "exhausted"  # the pool ran empty (every candidate was used up or rejected)


@dataclass
class SearchState:
    """Shared by all phases of one search."""

    current_model: Any
    score: float
    base_name: str
    iteration: int = 0


class SearchOperations(Protocol):
    async def sweep(
        self, phase: SearchPhase, candidates: list, *, state: SearchState, max_workers: int
    ) -> tuple[Any, Optional[Any]]:
        """
        Estimates one model per candidate; returns the best model (``state.current_model`` if none improved)
        and the parameter it was built from.
        """

    async def refine(self, best_model: Any, winning_parameter: Any) -> Optional[Any]:
        """Hessian re-estimation + pruning of the winner. None = singular, the winner must be rejected."""

    def assess(self, model: Any, baseline: Any) -> tuple[bool, str]:
        """Health gate: (healthy, reason)."""

    def metric_of(self, model: Any) -> float: ...

    def discard_iteration(self, model: Any, *, iteration: int, phase: SearchPhase) -> None: ...

    def on_iteration_start(self, *, iteration: int, workers: int) -> None: ...

    def on_improvement(
        self, *, phase: SearchPhase, model: Any, winning_parameter: Optional[Any], iteration: int, score: float
    ) -> None:
        """Called once a model became the new current model."""


class PhaseRunner:
    def __init__(self, pool: CandidatePool, operations: SearchOperations, logger: Optional[logging.Logger] = None):
        self._pool = pool
        self._ops = operations
        self._logger = logger or logging.getLogger(__name__)

    async def run(self, phase: SearchPhase, state: SearchState, *, max_workers: int) -> PhaseOutcome:
        pool, ops, log = self._pool, self._ops, self._logger
        force_full_sweep = True

        while True:
            old_score = state.score
            state.iteration += 1
            log.info(
                f"Main loop iteration: {state.iteration} {'in interaction phase' if phase.interaction_phase else ''}"
            )
            log.info(f"Amount of parameters: {len(pool)}")

            batch = pool.next_candidates(max_workers=max_workers, force_full_sweep=force_full_sweep)
            log.info(
                f"Evaluating {len(batch.candidates)} of {len(pool)} parameters "
                f"({'full sweep' if batch.is_full_sweep else 'shortlist'})."
            )
            ops.on_iteration_start(iteration=state.iteration, workers=max_workers)
            best_model, winner = await ops.sweep(phase, batch.candidates, state=state, max_workers=max_workers)

            # The sweep candidates are estimated without covariance. Only the Hessian re-estimation of the winner can
            # reveal a singular (unidentifiable) parameter block, so this is where it is rejected.
            if ops.metric_of(best_model) < old_score and winner is not None:
                refined = await ops.refine(best_model, winner)
                if refined is None:
                    log.warning(
                        f"Rejecting winner {best_model.name}: its Hessian re-estimation produced no usable covariance "
                        "(singular BHHH/Hessian matrix). Removing the candidate from the pool."
                    )
                    pool.reject(winner)
                    ops.discard_iteration(best_model, iteration=state.iteration, phase=phase)
                    if pool.is_empty:
                        log.info("No candidate parameters remaining, stopping.")
                        return PhaseOutcome.EXHAUSTED
                    continue
                best_model = refined

            new_score = ops.metric_of(best_model)

            # Health gate: a better metric alone is not enough to become the warm start of all following iterations.
            if new_score < old_score and best_model is not state.current_model:
                healthy, reason = ops.assess(best_model, state.current_model)
                if not healthy:
                    log.warning(f"Rejecting winner {best_model.name} ({new_score}): {reason}")
                    pool.reject(winner)
                    new_score = old_score
                    if pool.is_empty:
                        log.info("No candidate parameters remaining, stopping.")
                        return PhaseOutcome.EXHAUSTED

            if new_score >= old_score:
                ops.discard_iteration(best_model, iteration=state.iteration, phase=phase)
                if batch.is_full_sweep:
                    log.info(f"{new_score} >= {old_score} - no improvement in a full sweep, stopping.")
                    return PhaseOutcome.FINISHED
                log.info(f"{new_score} >= {old_score} - no improvement in the shortlist, verifying with a full sweep.")
                force_full_sweep = True
                continue

            force_full_sweep = False
            state.current_model = best_model
            state.score = new_score
            ops.on_improvement(
                phase=phase, model=best_model, winning_parameter=winner, iteration=state.iteration, score=new_score
            )
            log.info(f"Improvement found. New score: {new_score}, old score: {old_score}")
            if winner is not None:
                pool.accept(winner)
            if pool.is_empty:
                log.info("No candidate parameters remaining, stopping.")
                return PhaseOutcome.EXHAUSTED
