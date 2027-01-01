from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Final

from src.models.automation.transformation_type import TransformationType
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType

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
    _TRANSFORMATION_KEY: Final[str] = "transformation"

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

    def set_transformation(self, transformation_type: TransformationType) -> None:
        self.transformation_type = transformation_type

    @property
    def base_column_name(self) -> str:
        """
        The survey column the transformation is applied to. The automation names transformed parameters after an
        alias of the column (e.g. ``boxcox_income``), parameters transformed by the user keep the plain column name.
        """
        return self.transformation_type.extract_base_func(self.column_name)

    @property
    def transformation_parameter(self) -> str | None:
        """
        The name of the additionally estimated parameter of the transformation (e.g. the Box-Cox lambda) or None.
        It is derived from the transformation type, so it can never be missing for a transformation that needs one.
        """
        param_func = self.transformation_type.param_func
        if not self.transformation_type.requires_params or param_func is None:
            return None
        return param_func(self.base_column_name)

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
        return self.transform_expression(self.base_column_name)

    def __eq__(self, o: object) -> bool:
        if isinstance(o, BetaParameter):
            return self.column_name == o.column_name and self.name == o.name
        return False

    def __hash__(self) -> int:
        return hash((self.column_name, self.name))

    def transform_expression(self, expression: str) -> str:
        match self.transformation_type:
            case TransformationType.LINEAR:
                return expression
            case TransformationType.LOG:
                return f"log(({expression}) + 1)"
            case TransformationType.BOXCOX:
                lam = self.transformation_parameter
                x = f"(({expression}) + 1)"
                return f"(if (abs({lam}) < 1e-6) log({x}) else ({x} ^ {lam} - 1) / {lam})"

    def _get_transformation_state(self) -> dict[str, str]:
        """The transformation entry that subclasses add to their state."""
        return {self._TRANSFORMATION_KEY: self.transformation_type.name}

    def _restore_transformation(self, state: dict[str, Any]) -> None:
        """Applies a saved transformation. States saved without one stay linear."""
        type_name = state.get(self._TRANSFORMATION_KEY)
        if type_name is not None:
            self.set_transformation(TransformationType[type_name])