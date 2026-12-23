from __future__ import annotations

from typing import Any

from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType
from src.models.data.label import Label


class Characteristic(SingleBetaParameter):
    """
    Represents a characteristic-based beta parameter in a choice model that
    associates a specific categorical value with an alternative.
    """

    _IS_REFERENCE_KEY = "is_reference"

    def __init__(
        self,
        *,
        name: str,
        column_name: str,
        is_shared: bool = False,
        specific_alternative: str | None = None,
        label: Label | None = None,
        is_reference: bool = False,
    ):
        """
        Initializes a Characteristic instance.

        :param name: The specific categorical value this characteristic represents.
        :param column_name: The name of the column associated with this characteristic.
        :param is_shared: Indicates if the characteristic is shared across all alternatives.
        :param specific_alternative: The specific alternative this characteristic applies to, if any.
        :param label: An optional label for the characteristic.
        :param is_reference: Indicates if this characteristic is the reference category.
        """
        super().__init__(
            column_name=column_name, is_shared=is_shared, specific_alternative=specific_alternative, label=label
        )
        self.is_reference = is_reference
        self.name = name

    def generate_name(self, alternative: Alternative) -> str:
        """
        For beta parameters that are characteristics the name always has the format
        "b_influence_characteristic__alternative",
        or "b_influence_characteristic" if the beta parameter is shared among all alternatives.

        :param alternative: The alternative for which the name is being generated.
        :return: A string representing the name of the beta parameter.


        """
        if self.is_shared:
            return self._BETA_PARAMETER_PREFIX + self.column_name + self._NAME_SEPARATOR + self.name
        else:
            return (
                self._BETA_PARAMETER_PREFIX
                + self.column_name
                + self._NAME_SEPARATOR
                + self.name
                + self._NAME_SEPARATOR
                + alternative.alias.save_name
            )

    def generate_formula(self, alternative: "Alternative") -> str:
        formula: str = f'{self.generate_name(alternative)} * ({self.column_name}=="{self.name}")'
        return formula

    def get_state(self) -> dict[str, Any]:
        return {self._LABEL_KEY: self.label, self._IS_REFERENCE_KEY: self.is_reference}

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
        return cls(
            name=name,
            column_name=column_name,
            is_shared=is_shared,
            specific_alternative=specific_alternative,
            label=state[Characteristic._LABEL_KEY],
            is_reference=state[Characteristic._IS_REFERENCE_KEY],
        )

    def as_characteristic(self) -> Characteristic | None:
        return self

    def get_type(self) -> BetaParameterType:
        return BetaParameterType.CHARACTERISTIC

    def generate_interaction_name_part(self) -> str:
        return self.column_name + self._NAME_SEPARATOR + self.name

    def generate_interaction_formula_part(self) -> str:
        return f'({self.column_name}=="{self.name}")'

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, Characteristic):
            return (
                self.column_name == other.column_name
                and self.name == other.name
                and self.is_reference == other.is_reference
            )
        return False

    def __hash__(self) -> int:
        return hash((self.column_name, self.name))
