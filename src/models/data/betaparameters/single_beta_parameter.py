from __future__ import annotations

from typing import Final, Any

from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType
from src.models.data.label import Label


class SingleBetaParameter(BetaParameter):
    """This class represents a single beta-parameter."""

    _TIMES_CROSSED_SINGLE: Final[int] = 1
    _BETA_PARAMETER_PREFIX: Final[str] = "b_"
    _NAME_SEPARATOR: Final[str] = "_"
    _LABEL_KEY: Final[str] = "label"

    def __init__(
        self,
        *,
        column_name: str,
        is_shared: bool = True,
        specific_alternative: str | None = None,
        label: Label | None = None,
    ):
        """
        Creates a new single-beta-parameter instance.
        :param column_name: the name of the beta-parameter
        :param is_shared: whether the beta-parameter is shared
        :param specific_alternative: the name of the specific alternative it belongs to or
        None if it doesn't belong to any
        :param label: the label the beta parameter belongs to or None if it doesn't belong to any
        """
        super().__init__(column_name=column_name, is_shared=is_shared, specific_alternative=specific_alternative)
        self._label = label

    def generate_name(self, alternative: Alternative) -> str:
        """
        For single beta parameters the name always has the format "b_influence_alternative", or "b_influence"
        if the beta parameter is shared among all alternatives.
        """
        if self.is_shared:
            return self._BETA_PARAMETER_PREFIX + self.column_name
        else:
            return self._BETA_PARAMETER_PREFIX + self.column_name + self._NAME_SEPARATOR + alternative.alias.save_name

    def generate_formula(self, alternative: Alternative) -> str:
        expression = self.transform_expression(self.base_column_name)
        return f"{self.generate_name(alternative)}*{expression}"

    def generate_interaction_name_part(self) -> str:
        """Name fragment used when this parameter is part of an interaction effect."""
        return self.column_name

    def generate_interaction_formula_part(self) -> str:
        """Formula fragment used when this parameter is part of an interaction effect."""
        return self.transform_expression(self.base_column_name)

    @property
    def label(self) -> Label | None:
        return self._label

    @label.setter
    def label(self, label: Label | None) -> None:
        self._label = label

    def get_type(self) -> BetaParameterType:
        return BetaParameterType.SINGLE

    def get_state(self) -> dict[str, Any]:
        from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager

        label = None if self._label is BetaParameterManager.DEFAULT_LABEL else self._label
        return {self._LABEL_KEY: label, **self._get_transformation_state()}

    @classmethod
    def from_state(
            cls,
            *,
            column_name: str,
            is_shared: bool,
            specific_alternative: str | None,
            state: dict[str, Any],
            name: str | None = None,
    ) -> BetaParameter:
        from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager

        if state[SingleBetaParameter._LABEL_KEY] is None:
            label = BetaParameterManager.DEFAULT_LABEL
        else:
            label = Label.model_validate(state[SingleBetaParameter._LABEL_KEY])

        parameter = SingleBetaParameter(
            column_name=column_name,
            is_shared=is_shared,
            specific_alternative=specific_alternative,
            label=label,
        )
        parameter._restore_transformation(state)
        return parameter