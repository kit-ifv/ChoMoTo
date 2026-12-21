from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Final

from src.models.automation.transformation_type import TransformationType
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType
from src.models.data.label import Label

if TYPE_CHECKING:
    from src.models.data.alternative import Alternative
    from src.models.data.betaparameters.characteristic import Characteristic


class BetaParameter(ABC):
    """
    This class is the component in the composite pattern. It represents either a SingleBetaParameter
    or a characteristic (leafs) or a InteractionEffect (composite) and allows the application to treat
    them the same way
    """

    _FORMULA_SEPARATOR: Final[str] = "*"

    def __init__(
        self, *, column_name: str, is_shared: bool, specific_alternative: str | None = None, name: str | None = None
    ):
        """
        The constructor for the BetaParameter class.
        :param column_name: The name of the Column the beta-parameter is constructed from.
        :param is_shared: Whether the beta-parameter is shared or not.
        :param specific_alternative: The name of the specific alternative the beta-parameter belongs to. If any.
        :param name: The name of the characteristic if the underlying influence factor is categorical.
        """
        self.column_name = column_name
        self.is_shared = is_shared
        self._specific_alternative = specific_alternative
        self.name = name
        self.transformation_type = TransformationType.LINEAR

    @abstractmethod
    def generate_name(self, alternative: "Alternative") -> str:
        """
        This method generates the name of the beta-parameter that will be used in the script. The name is built
        out of the name of the influence factor(s) and the alternative, where alternative might be None.
        :param alternative: The alternative the beta parameter belongs to.
        :return: The name of the beta-parameter that is used in the script.
        """

    @abstractmethod
    def generate_formula(self, alternative: "Alternative") -> str:
        """
        This method generates the string that is passed into the formula that is used in the script to
        calculate the choice model.
        :param alternative: The alternative the beta parameter belongs to.
        :return: The string for the formula.
        """

    @abstractmethod
    def get_state(self) -> dict[str, Any]:
        """
        This method creates a dictionary that represents the state of the beta-parameter that contains all the
        information needed to recreate this exact beta-parameter.
        :return: The dictionary that represents the state of the beta-parameter.
        """

    @classmethod
    @abstractmethod
    def from_state(
        cls,
        *,
        column_name: str,
        is_shared: bool,
        specific_alternative: str | None,
        state: dict[str, Any],
        name: str | None = None,
    ) -> BetaParameter:
        """
        This method recreates a BetaParameter instance that is equal to the one that was saved earlier.
        :param name: the name of the characteristic if it exists.
        :param column_name: the name of the beta-parameter
        :param is_shared: whether the beta-parameter is shared
        :param specific_alternative: the name of the specific alternative it belongs to or
        None if it doesn't belong to any
        :param state: the state of the beta-parameter
        :return: the recreated beta-parameter
        """

    @abstractmethod
    def get_type(self) -> BetaParameterType:
        """
        This method gets the type of the beta-parameter. It is needed to save and later reload the correct format.
        :return: The type of the beta-parameter.
        """

    def is_allowed_alternative(self, alternative: Alternative) -> bool:
        """
        This method checks whether the beta-parameter is allowed to be calculated for a given alternative.
        :param alternative: The alternative to be checked
        :return: whether the beta-parameter is allowed to be calculated for a given alternative.
        """

        characteristic = self.as_characteristic()
        # there are only restrictions defined for categorial columns
        if characteristic is not None and (
            characteristic.is_reference or (alternative.is_reference and not self.is_shared)
        ):
            return False

        if self._specific_alternative is not None and self._specific_alternative != alternative.name:
            return False
        return True

    @property
    def specific_alternative(self) -> str | None:
        """
        Gets the specific alternative the beta-parameter belongs to or None if it doesn't belong to any.
        :return: the name of the specific alternative or None
        """
        return self._specific_alternative

    @specific_alternative.setter
    def specific_alternative(self, value: str):
        """setter for specific_alternative"""
        self._specific_alternative = value

    def as_characteristic(self) -> Characteristic | None:
        """Provides the actual Characteristic object if the BetaParameter is a Characteristic

        :return: the Characteristic object or None if the BetaParameter is not a Characteristic
        """
        return None

    def generate_interaction_name_part(self) -> str:
        """Name fragment used when this parameter is part of an interaction effect."""
        return self.column_name

    def generate_interaction_formula_part(self) -> str:
        """Formula fragment used when this parameter is part of an interaction effect."""
        return self.column_name

    def __eq__(self, o: object) -> bool:
        if isinstance(o, BetaParameter):
            return self.column_name == o.column_name and self.name == o.name
        return False

    def __hash__(self) -> int:
        return hash((self.column_name, self.name))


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

    def generate_formula(self, alternative: "Alternative") -> str:
        formula: str = self.generate_name(alternative) + self._FORMULA_SEPARATOR + self.column_name
        return formula

    def generate_interaction_name_part(self) -> str:
        """Name fragment used when this parameter is part of an interaction effect."""
        return self.column_name

    def generate_interaction_formula_part(self) -> str:
        """Formula fragment used when this parameter is part of an interaction effect."""
        return self.column_name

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

        if self._label is not None:
            if self._label is BetaParameterManager.DEFAULT_LABEL:
                return {self._LABEL_KEY: None}
        return {self._LABEL_KEY: self.label}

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
        return SingleBetaParameter(
            column_name=column_name,
            is_shared=is_shared,
            specific_alternative=specific_alternative,
            label=label,
        )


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

    def generate_formula(self, alternative: "Alternative") -> str:
        """For interaction effects, creates the formula for the script."""
        return (
            self.generate_name(alternative)
            + self._FORMULA_SEPARATOR
            + self.parameter1.generate_interaction_formula_part()
            + self._FORMULA_SEPARATOR
            + self.parameter2.generate_interaction_formula_part()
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
    ) -> BetaParameter:
        from src.models.data.betaparameters.beta_parameter_saving import BetaParameterMapper

        return InteractionEffect(
            column_name=column_name,
            is_shared=is_shared,
            specific_alternative=specific_alternative,
            parameter1=BetaParameterMapper.from_model(state[cls._PARAMETER1_KEY]),
            parameter2=BetaParameterMapper.from_model(state[cls._PARAMETER2_KEY]),
        )
