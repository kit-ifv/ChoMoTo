from typing import Any

from pydantic import BaseModel

from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.availability_column import AvailabilityColumn
from src.models.data.column.strategies.choice_column import ChoiceColumn
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.data.column.strategies.ignored_column import IgnoredColumn
from src.models.data.column.strategies.influence_factors import (
    BinaryInfluenceFactor,
    CategoricalInfluenceFactor,
    NumericInfluenceFactor,
)
from src.models.data.column.strategies.person_id_column import PersonIDColumn


class StrategyModel(BaseModel):
    """
    This class holds the information needed to store the strategy as a json-file and later
    reconstruct the object.
    """

    type: ColumnType
    name: str
    state: dict[str, Any]


class StrategyMapper:
    """
    This class manages the conversion of a strategy to its model and back
    """

    _REGISTRY: dict[ColumnType, type[ColumnStrategy]] = {
        ColumnType.CHOICE: ChoiceColumn,
        ColumnType.AVAILABILITY: AvailabilityColumn,
        ColumnType.IGNORED: IgnoredColumn,
        ColumnType.BINARY: BinaryInfluenceFactor,
        ColumnType.NUMERIC: NumericInfluenceFactor,
        ColumnType.CATEGORICAL: CategoricalInfluenceFactor,
        ColumnType.PERSON_ID: PersonIDColumn,
    }

    @staticmethod
    def from_model(model: StrategyModel) -> ColumnStrategy:
        try:
            cls = StrategyMapper._REGISTRY[model.type]
        except KeyError:
            raise KeyError(f"Unknown column strategy: {model.type}")
        return cls.from_state(
            name=model.name,
            state=model.state,
        )

    @staticmethod
    def to_model(strategy: ColumnStrategy) -> StrategyModel:
        return StrategyModel(type=strategy.type, name=strategy.name, state=strategy.get_state())
