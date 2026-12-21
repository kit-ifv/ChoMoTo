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
from src.models.data.parser.column_parser import ColumnParser


class ColumnStrategyFactory:
    """
    Implements the Factory Pattern to create specific ColumnStrategy objects.

    This class encapsulates the logic for instantiating the correct strategy
    based on the ColumnType and retrieving necessary data from the parser.
    """

    @staticmethod
    def create_strategy(
        name: str,
        column_type: ColumnType,
        column_parser: ColumnParser,
        column_index: int,
    ) -> ColumnStrategy | None:
        """
        Creates a concrete ColumnStrategy instance based on the provided type.

        It fetches additional required data (like value ranges or unique values)
        directly from the ColumnParser if the strategy type requires it.

        :param name: The name of the column (header).
        :param column_type: The target type of the strategy to create.
        :param column_parser: The parser instance to fetch data from.
        :param column_index: The index of the column in the dataset.

        :return: ColumnStrategy: An instance of the specific strategy implementation.
        """
        match column_type:
            case ColumnType.BINARY:
                return BinaryInfluenceFactor(name=name)

            case ColumnType.AVAILABILITY:
                return AvailabilityColumn(name=name)

            case ColumnType.IGNORED:
                return IgnoredColumn(name=name)

            case ColumnType.NUMERIC:
                value_range = column_parser.read_numeric_range(column_index)
                return NumericInfluenceFactor(name=name, value_range=value_range)

            case ColumnType.CATEGORICAL:
                unique_values = set(column_parser.read_unique_values(column_index))
                return CategoricalInfluenceFactor.create(name=name, unique_values=unique_values)

            case ColumnType.CHOICE:
                unique_values = set(column_parser.read_unique_values(column_index))
                return ChoiceColumn.create(name=name, unique_values=unique_values)

            case ColumnType.PERSON_ID:
                return PersonIDColumn(name=name)

            case _:
                return None
