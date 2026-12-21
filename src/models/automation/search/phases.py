"""
Search phases: what differs between adding single parameters and adding interaction effects.

The main loop (see ``PhaseRunner``) is identical for every phase. A phase only knows
  - how its pool is built (``build_pool``),
  - how a candidate model is built from a parameter (``build_candidates``),
  - which parameter a winning model belongs to (``winner_of``),
  - how its models are named and whether files are handled in the "interaction" layout.
This replaces the ``interaction_phase`` flag that was threaded through the estimator.

All project-specific helpers are injected (``build_model``, ``activate_parameter``, ...), so the phases are
testable without the Apollo/ChoiceModel infrastructure.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional, Protocol, Sequence

NAME_FORMAT = "%s_I%d_M%d"


@dataclass(frozen=True)
class Candidate:
    """A parameter together with the model that tests it."""

    parameter: Any
    model: Any


@dataclass(frozen=True)
class PhaseContext:
    """What a following phase needs to build its pool."""

    latest_model: Any  # model that the new parameters are built on (project.latest_model)
    winners: Sequence[Any]  # winning parameters of the previous phase (automation_progress.iteration_winners)


def describe_parameter(parameter: Any) -> str:
    return f"{parameter.column_name}_{parameter.name}" if parameter.name is not None else str(parameter.column_name)


class SearchPhase(Protocol):
    name: str
    # Only for the file handling of estimator_utilities (delete_iteration / delete_loosers) and the history table.
    interaction_phase: bool

    def model_base_name(self, base_name: str) -> str: ...

    def build_pool(self, context: PhaseContext) -> Optional[list]:
        """Candidate list of this phase, or None if the phase has nothing to test."""

    def build_candidates(
        self, parameters: Sequence[Any], *, current_model: Any, base_name: str, iteration: int
    ) -> list[Candidate]:
        """One candidate model per buildable parameter (parameters that cannot be activated are skipped)."""

    def winner_of(self, best_model: Any, candidates: Sequence[Candidate]) -> Optional[Any]:
        """The parameter that ``best_model`` (one of the candidates, or the unchanged base) was built from."""


class SingleParameterPhase:
    name = "single"
    interaction_phase = False

    def __init__(
        self,
        *,
        build_model: Callable[[Any, str], Any],
        activate_parameter: Callable[[Any, Any], None],
        transformation_entry: Callable[[Any], Optional[dict]],
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """
        :param build_model: ``(previous_model, name) -> new model``.
        :param activate_parameter: ``(parameter, model) -> None``, activates the parameter on all alternatives.
        :param transformation_entry: ``parameter -> entry for model.interaction_transformations`` or None for a
            linear parameter.
        """
        self._build_model = build_model
        self._activate_parameter = activate_parameter
        self._transformation_entry = transformation_entry
        self._logger = logger or logging.getLogger(__name__)

    def model_base_name(self, base_name: str) -> str:
        return base_name

    def build_pool(self, context: PhaseContext) -> Optional[list]:
        raise NotImplementedError("The pool of the first phase is built by the preprocessing of the estimator.")

    def build_candidates(
        self, parameters: Sequence[Any], *, current_model: Any, base_name: str, iteration: int
    ) -> list[Candidate]:
        candidates: list[Candidate] = []
        for parameter in parameters:
            model = self._build_model(current_model, NAME_FORMAT % (base_name, iteration, len(candidates) + 1))
            # the tested parameter is stored in the description to be retrieved after the parallel execution
            model.description = describe_parameter(parameter)

            transformations = list(current_model.interaction_transformations or [])
            entry = self._transformation_entry(parameter)
            if entry is not None and entry not in transformations:
                transformations.append(entry)
            model.interaction_transformations = transformations

            self._activate_parameter(parameter, model)
            candidates.append(Candidate(parameter, model))
        return candidates

    def winner_of(self, best_model: Any, candidates: Sequence[Candidate]) -> Optional[Any]:
        if not any(candidate.model is best_model for candidate in candidates):
            return None  # no improvement: the base model "won"
        wanted = best_model.description
        for parameters in best_model.column_services.beta_parameter_proxy.single_beta_parameters.values():
            for parameter in parameters:
                if describe_parameter(parameter) == wanted:
                    return parameter
        self._logger.warning(f"No parameter found for description: {wanted}")
        return None


class InteractionPhase:
    name = "interaction"
    interaction_phase = True
    _SUFFIX = "_CROSSING"

    def __init__(
        self,
        *,
        build_model: Callable[[Any, str], Any],
        effect_type: type,
        effect_factory: Callable[..., Any],
        tuple_builder: Callable[..., list],
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """
        :param effect_type: class of interaction effects (``InteractionEffect``), used to filter the pool.
        :param effect_factory: ``InteractionEffect.create`` (keywords parameter1, parameter2, alternative, is_shared).
        :param tuple_builder: ``build_parameter_tuples`` (keywords base_parameters, logger).
        """
        self._build_model = build_model
        self._effect_type = effect_type
        self._effect_factory = effect_factory
        self._tuple_builder = tuple_builder
        self._logger = logger or logging.getLogger(__name__)

    def model_base_name(self, base_name: str) -> str:
        return f"{base_name}{self._SUFFIX}"

    def build_pool(self, context: PhaseContext) -> Optional[list]:
        """All pairwise crossings of the winners of the previous phase, on every allowed alternative."""
        if not context.winners:
            self._logger.info("No base parameters to cross, skipping interaction effects.")
            return None

        parameter_tuples = self._tuple_builder(base_parameters=context.winners, logger=self._logger)
        if not parameter_tuples:
            self._logger.info("No parameter pairs to test, skipping interaction effects.")
            return None

        effects: list = []
        for parameter1, parameter2 in parameter_tuples:
            built = self._build_effects(parameter1, parameter2, context.latest_model)
            if built:
                effects.extend(built)
        if not effects:
            self._logger.info("No valid interaction effects could be created, skipping interaction effects.")
            return None
        return effects

    def _build_effects(self, parameter1: Any, parameter2: Any, model: Any) -> Optional[list]:
        alternatives = list(model.column_data.get_choice_column().alternatives)
        allowed = [
            alt
            for alt in alternatives
            if parameter1.is_allowed_alternative(alt) and parameter2.is_allowed_alternative(alt)
        ]
        self._logger.info(
            f"Interaction effect '{parameter1.column_name}' x '{parameter2.column_name}': "
            f"{len(allowed)}/{len(alternatives)} allowed alternatives."
        )
        if not allowed:
            self._logger.info(
                f"Skipping interaction effect for {parameter1.column_name} x {parameter2.column_name}: "
                f"no alternative allows both base parameters."
            )
            return None

        # Shared only if both base parameters are truly shared (bound to no specific alternative). Otherwise, one
        # alternative-specific effect per allowed alternative.
        fully_shared = (
            parameter1.is_shared
            and parameter2.is_shared
            and parameter1.specific_alternative is None
            and parameter2.specific_alternative is None
        )
        self._logger.info(
            f"Interaction effect '{parameter1.column_name}' x '{parameter2.column_name}' "
            f"created as {'shared' if fully_shared else 'alternative-specific'}."
        )
        if fully_shared:
            return [
                self._effect_factory(
                    parameter1=parameter1, parameter2=parameter2, alternative=allowed[0], is_shared=True
                )
            ]
        return [
            self._effect_factory(parameter1=parameter1, parameter2=parameter2, alternative=alt, is_shared=False)
            for alt in allowed
        ]

    def build_candidates(
        self, parameters: Sequence[Any], *, current_model: Any, base_name: str, iteration: int
    ) -> list[Candidate]:
        candidates: list[Candidate] = []
        for parameter in parameters:
            if not isinstance(parameter, self._effect_type):
                self._logger.info(f"False Parameter Type: {parameter.name} in interaction phase.")
                continue
            model = self._build_model(current_model, NAME_FORMAT % (base_name, iteration, len(candidates) + 1))
            # InteractionEffect.column_name is already the combined name (e.g. 'GROUP_2_x_ln_TRAIN_CO_plus1')
            model.description = parameter.column_name
            # IMPORTANT: activate on the CANDIDATE model's alternatives, never on the base model's.
            alternatives = list(model.column_data.get_choice_column().alternatives)
            if not self._activate(parameter, alternatives):
                continue  # the caller can clean up failed candidates afterward; never mutate ``parameters``
            candidates.append(Candidate(parameter, model))
        return candidates

    def _activate(self, parameter: Any, alternatives: list) -> bool:
        p1, p2 = parameter.parameter1, parameter.parameter2
        allowed = [alt for alt in alternatives if p1.is_allowed_alternative(alt) and p2.is_allowed_alternative(alt)]
        if not allowed:
            self._logger.info(
                f"Skipping interaction effect for {p1.column_name} x {p2.column_name}: "
                f"no alternative allows both base parameters."
            )
            return False

        if parameter.is_shared:
            for alt in allowed:
                alt.add_interaction_effect(parameter)
            self._logger.info(f"Parameter '{p1.column_name}' x '{p2.column_name}' shared ")
            return True

        for alt in allowed:
            if alt.name == parameter.specific_alternative:
                alt.add_interaction_effect(parameter)
                self._logger.info(f"Parameter {p1.column_name} x {p2.column_name} activated for {alt.name}")
                return True
        self._logger.info(f"No alternative {parameter.specific_alternative} in given alternatives.")
        return False

    def winner_of(self, best_model: Any, candidates: Sequence[Candidate]) -> Optional[Any]:
        return next((c.parameter for c in candidates if c.model is best_model), None)
