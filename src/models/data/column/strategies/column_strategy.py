from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from src.models.data.column.column_type import ColumnType

if TYPE_CHECKING:
    from src.models.data.column.strategies.choice_column import ChoiceColumn
    from src.models.data.column.strategies.influence_factors import (
        BinaryInfluenceFactor,
        CategoricalInfluenceFactor,
        InfluenceFactor,
        NumericInfluenceFactor,
    )


class ColumnStrategy(ABC):
    """
    Implements the general strategy to handle columns.

    It creates a base for concrete implementations for all types of columns.
    This class is part of the Strategy Pattern used to handle different column behaviors.
    """

    def __init__(self, name):
        self._name = name

    @property
    def name(self):
        """The name of the column."""
        return self._name

    @property
    @abstractmethod
    def type(self) -> ColumnType:
        """The type of the column strategy."""
        pass

    def as_choice(self) -> ChoiceColumn | None:
        """
        Provides access to the actual ChoiceColumn object if the strategy is a ChoiceColumn.

        :return ChoiceColumn | None: The object as ChoiceColumn, or None if it is not of this type.
        """
        return None

    def as_influence_factor(self) -> InfluenceFactor | None:
        """
        Provides access to the actual InfluenceFactor object if the strategy is an InfluenceFactor.


        :return InfluenceFactor | None: The object as InfluenceFactor (Binary, Numeric, Categorical),
            or None if it is not of this type.
        """
        return None

    def as_binary(self) -> BinaryInfluenceFactor | None:
        """
        Provides access to the actual BinaryInfluenceFactor object if the strategy is a BinaryInfluenceFactor.

        :return BinaryInfluenceFactor | None: The object as BinaryInfluenceFactor, or None.
        """
        return None

    def as_numeric(self) -> NumericInfluenceFactor | None:
        """
        Provides access to the actual NumericInfluenceFactor object if the strategy is a NumericInfluenceFactor.

        :return NumericInfluenceFactor | None: The object as NumericInfluenceFactor, or None.
        """
        return None

    def as_categorical(self) -> CategoricalInfluenceFactor | None:
        """
        Provides access to the actual CategoricalInfluenceFactor object if the strategy is a CategoricalInfluenceFactor.

        Returns:
            CategoricalInfluenceFactor | None: The object as CategoricalInfluenceFactor, or None.
        """
        return None

    @abstractmethod
    def get_state(self) -> dict[str, Any]:
        """
        This method returns a simplified dictionary containing all the information needed to
        store the strategy as a json-file and later reconstruct the object.
        :return: The state of the strategy.
        """

    @classmethod
    @abstractmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> ColumnStrategy:
        """
        This method uses the given dictionary to reconstruct the actual ColumnStrategy object.
        :param name: The name of the column.
        :param state: The state of the strategy.
        :return: The reconstructed ColumnStrategy object.
        """
