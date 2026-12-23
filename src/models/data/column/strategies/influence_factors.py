from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.models.data.alternative import Alternative
from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.beta_parameter_saving import BetaParameterMapper, BetaParameterModel
from src.models.data.betaparameters.characteristic import Characteristic
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.data.label import Label
from src.models.data.range import Range


class InfluenceFactor(ColumnStrategy, ABC):
    """
    Implements the base strategy for handling every influence factor.

    This is the abstract base for Binary, Numeric, and Categorical influence factors.
    """

    def __init__(self, name: str):
        super().__init__(name=name)
        self.specific_alternative: Alternative | None = None
        """
        The single specific alternative that the influence factor belongs to,
        or None if it isn't assigned to a specific alternative.
        """

        self.label: Label | None = None
        """
        The label to which the influence factor belongs if grouped, or None.
        """

    @property
    @abstractmethod
    def related_beta_parameter(self) -> set[BetaParameter]:
        """
        For Binary and Numeric factors, this is a set containing a SingleBetaParameter.
        For Categorical factors, this contains all Characteristics.
        :return set[BetaParameter]: The beta parameters related to the influence factor.
        """
        pass

    def as_influence_factor(self) -> InfluenceFactor:
        return self


class BinaryInfluenceFactor(InfluenceFactor):
    """
    Implements a concrete strategy to handle binary influence factors.

    Represents columns with only 0's and 1's as values.
    """

    def __init__(self, name: str):
        super().__init__(name=name)
        self._beta_parameter: BetaParameter = SingleBetaParameter(column_name=name)

    @property
    def type(self) -> ColumnType:
        return ColumnType.BINARY

    def as_binary(self) -> BinaryInfluenceFactor:
        return self

    @property
    def related_beta_parameter(self) -> set[BetaParameter]:
        return {self._beta_parameter}

    def get_state(self) -> dict[str, Any]:
        alt_model: AlternativeModel | None = None
        if self.specific_alternative is not None:
            alt_model = AlternativeMapper.to_model(self.specific_alternative)
        return {
            "beta_parameter": BetaParameterMapper.to_model(self._beta_parameter),
            "specific_alternative": alt_model,
        }

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> BinaryInfluenceFactor:
        from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
        from src.models.data.column.column import ColumnModel  # This import is necessary for the rebuild.

        AlternativeModel.model_rebuild(
            force=True, _parent_namespace_depth=2  # Try searching higher up the stack
        )  # Rebuild due to import order.
        influence: BinaryInfluenceFactor = BinaryInfluenceFactor(name=name)
        if state["specific_alternative"] is not None:
            influence.specific_alternative = AlternativeMapper.from_model(
                AlternativeModel.model_validate(state["specific_alternative"])
            )
        if state["beta_parameter"] is not None:
            influence._beta_parameter = BetaParameterMapper.from_model(
                BetaParameterModel.model_validate(state["beta_parameter"])
            )
        influence.label = influence._beta_parameter.label
        return influence


class NumericInfluenceFactor(InfluenceFactor):
    """
    Implements a concrete strategy to handle numeric influence factors.

    Represents columns with only numerical values as entries.
    """

    def __init__(self, name: str, value_range: Range):
        super().__init__(name=name)
        self._range = value_range
        self._beta_parameter: BetaParameter = SingleBetaParameter(column_name=name)

    @property
    def min_value(self) -> float:
        """Returns the lower bound of the value range."""
        return self._range.min

    @property
    def max_value(self) -> float:
        """Returns the upper bound of the value range."""
        return self._range.max

    def as_numeric(self) -> NumericInfluenceFactor:
        return self

    @property
    def type(self) -> ColumnType:
        return ColumnType.NUMERIC

    @property
    def related_beta_parameter(self) -> set[BetaParameter]:
        return {self._beta_parameter}

    def get_state(self) -> dict[str, Any]:
        alt_model: AlternativeModel | None = None
        if self.specific_alternative is not None:
            alt_model = AlternativeMapper.to_model(self.specific_alternative)
        return {
            "beta_parameter": BetaParameterMapper.to_model(self._beta_parameter),
            "range": self._range,
            "specific_alternative": alt_model,
        }

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> NumericInfluenceFactor:
        from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
        from src.models.data.column.column import ColumnModel

        AlternativeModel.model_rebuild(
            force=True, _parent_namespace_depth=2  # Try searching higher up the stack
        )  # Rebuild due to import order.
        value_range = Range(min=state["range"]["min"], max=state["range"]["max"])
        influence: NumericInfluenceFactor = NumericInfluenceFactor(name=name, value_range=value_range)
        if state["specific_alternative"] is not None:
            influence.specific_alternative = AlternativeMapper.from_model(
                AlternativeModel.model_validate(state["specific_alternative"])
            )
        if state["beta_parameter"] is not None:
            influence._beta_parameter = BetaParameterMapper.from_model(
                BetaParameterModel.model_validate(state["beta_parameter"])
            )
        influence.label = influence._beta_parameter.label
        return influence


class CategoricalInfluenceFactor(InfluenceFactor):
    """
    Implements a concrete strategy to handle categorical influence factors.

    Represents columns with different categories/strings as values.
    """

    def __init__(self, name: str, characteristics: set[Characteristic], reference: Characteristic | None = None):
        super().__init__(name=name)
        self._characteristics = characteristics
        self._reference: Characteristic | None = reference

    @classmethod
    def create(cls, name: str, unique_values: set[str]) -> CategoricalInfluenceFactor:
        """
        Creates a categorical influence factor. And sets the characteristics.
        :param name: The name of the column it belongs to.
        :param unique_values: The unique values of the column it belongs to.
        :return: The categorical influence factor.
        """
        characteristics: set[Characteristic] = {
            Characteristic(name=unique_value, column_name=name) for unique_value in unique_values
        }
        return CategoricalInfluenceFactor(name=name, characteristics=characteristics)

    @property
    def reference(self) -> Characteristic | None:
        """The current reference characteristic of the influence factor."""
        return self._reference

    @reference.setter
    def reference(self, new_reference: Characteristic):
        """
        Sets the reference characteristic.

        This setter has a side effect: It sets the attribute `is_reference` of the
        old reference characteristic to False and to True for the new characteristic.
        """
        if new_reference not in self._characteristics:
            return

        if self._reference:
            self._reference.is_reference = False

        self._reference = new_reference
        new_reference.is_reference = True

    def as_categorical(self) -> CategoricalInfluenceFactor:
        return self

    @property
    def type(self) -> ColumnType:
        return ColumnType.CATEGORICAL

    @property
    def related_beta_parameter(self) -> set[Characteristic]:
        return set(self._characteristics)

    def get_state(self) -> dict[str, Any]:
        alt_model: AlternativeModel | None = None
        if self.specific_alternative is not None:
            alt_model = AlternativeMapper.to_model(self.specific_alternative)
        if self._reference is not None:
            return {
                "characteristics": [BetaParameterMapper.to_model(char) for char in self._characteristics],
                "reference": BetaParameterMapper.to_model(self._reference),
                "specific_alternative": alt_model,
            }
        else:
            return {
                "characteristics": [BetaParameterMapper.to_model(char) for char in self._characteristics],
                "specific_alternative": alt_model,
                "reference": None,
            }

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> CategoricalInfluenceFactor:
        from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
        from src.models.data.column.column import ColumnModel  # This import is necessary for the rebuild.

        AlternativeModel.model_rebuild(
            force=True, _parent_namespace_depth=2  # Try searching higher up the stack
        )  # Rebuild due to import order.
        characteristics: set[Characteristic] = {
            BetaParameterMapper.from_model(char).as_characteristic() for char in state["characteristics"]
        }
        influence_factor: CategoricalInfluenceFactor = CategoricalInfluenceFactor(name, characteristics)
        if state["reference"] is not None:
            reference_model = BetaParameterModel.model_validate(state["reference"])
            influence_factor.reference = BetaParameterMapper.from_model(reference_model)
        else:
            influence_factor._reference = None
        if state["specific_alternative"] is not None:
            influence_factor.specific_alternative = AlternativeMapper.from_model(
                AlternativeModel.model_validate(state["specific_alternative"])
            )
        return influence_factor

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, CategoricalInfluenceFactor):
            return other.name == self.name and other.reference == self.reference
        return False

    def __hash__(self) -> int:
        return hash((self.name, self.reference))
