from __future__ import annotations

from typing import Final, Any, Self

from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType


class InteractionEffect(BetaParameter):
    """This class represents a beta parameter that contains multiple influence factors that were crossed."""

    _BETA_PARAMETER_PREFIX: Final[str] = "b_"
    _CROSS_SEPARATOR: Final[str] = "_x_"
    _ALTERNATIVE_SEPARATOR: Final[str] = "_"
    _PARAMETER1_KEY: Final[str] = "parameter1"
    _PARAMETER2_KEY: Final[str] = "parameter2"

    def __init__(
        self,
        *,
        column_name: str,
        is_shared: bool,
        specific_alternative: str | None,
        parameter1: BetaParameter,
        parameter2: BetaParameter,
    ):
        """
        Creates a new interaction-effect instance. Prefer InteractionEffect.create(...) unless you are
        reconstructing a saved instance (see from_state).
        :param column_name: The name of the beta-parameter, derived from both crossed parameters.
        :param is_shared: Whether the beta-parameter is shared.
        :param specific_alternative: The specific alternative it belongs to or None if it doesn't belong to any.
        :param parameter1: The first crossed parameter.
        :param parameter2: The second crossed parameter.
        """
        super().__init__(column_name=column_name, is_shared=is_shared, specific_alternative=specific_alternative)
        self.parameter1 = parameter1
        self.parameter2 = parameter2

    @staticmethod
    def create(
        *, parameter1: BetaParameter, parameter2: BetaParameter, alternative: "Alternative", is_shared: bool
    ) -> "InteractionEffect":
        column_name = (
            parameter1.generate_interaction_name_part()
            + InteractionEffect._CROSS_SEPARATOR
            + parameter2.generate_interaction_name_part()
        )
        return InteractionEffect(
            column_name=column_name,
            is_shared=is_shared,
            specific_alternative=None if is_shared else alternative.name,
            parameter1=parameter1,
            parameter2=parameter2,
        )

    def generate_name(self, alternative: "Alternative") -> str:
        """
        For interaction effects the name has the format "b_influence_x_influence", or
        "b_influence_x_influence_alternative" if the interaction is not shared among all alternatives.
        """
        base_name = self._BETA_PARAMETER_PREFIX + self.column_name
        if self.is_shared:
            return base_name
        return base_name + self._ALTERNATIVE_SEPARATOR + alternative.alias.save_name

    def generate_formula(self, alternative: Alternative) -> str:
        return (
            f"{self.generate_name(alternative)}*"
            f"{self.parameter1.generate_interaction_formula_part()}*"
            f"{self.parameter2.generate_interaction_formula_part()}"
        )

    def get_type(self) -> BetaParameterType:
        return BetaParameterType.INTERACTION_EFFECT

    def is_allowed_alternative(self, alternative: "Alternative") -> bool:
        if not super().is_allowed_alternative(alternative):
            return False
        return self.parameter1.is_allowed_alternative(alternative) and self.parameter2.is_allowed_alternative(
            alternative
        )

    def get_state(self) -> dict[str, Any]:
        from src.models.data.betaparameters.beta_parameter_saving import BetaParameterMapper

        return {
            self._PARAMETER1_KEY: BetaParameterMapper.to_model(self.parameter1),
            self._PARAMETER2_KEY: BetaParameterMapper.to_model(self.parameter2),
        }

    @classmethod
    def from_state(
            cls,
            *,
            column_name: str,
            is_shared: bool,
            specific_alternative: str | None,
            state: dict[str, Any],
            name: str | None = None,
    ) -> Self:
        from src.models.data.betaparameters.beta_parameter_saving import BetaParameterMapper

        return cls(
            column_name=column_name,
            is_shared=is_shared,
            specific_alternative=specific_alternative,
            parameter1=BetaParameterMapper.from_model(state[cls._PARAMETER1_KEY]),
            parameter2=BetaParameterMapper.from_model(state[cls._PARAMETER2_KEY]),
        )