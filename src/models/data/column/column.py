from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from src.models.data.column.column_strategy_factory import ColumnStrategyFactory
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.data.column.strategies.strategy_saving import StrategyMapper, StrategyModel
from src.models.data.parser.column_parser import ColumnParser
from src.models.data.parser.parser_factory import ColumnParserFactory
from src.models.data.parser.parser_type import ParserType


class ColumnModel(BaseModel):
    """
    The class that represents a model of a column.
    """

    index: int
    strategy: StrategyModel
    initial_type: ColumnType
    parser_type: ParserType
    parser_config: Any


class Column:
    """
    Represents a single column in the survey data.
    """

    def __init__(self, *, index: int, column_parser: ColumnParser, initial_type: ColumnType, strategy: ColumnStrategy):
        """
        Creates a new column.
        :param index: The index of the column in the survey data.
        :param column_parser: The parser to read the column in the survey data.
        :param initial_type: The initial type of the column in the survey data.
        :param strategy: The column strategy to use.
        """
        self._index = index
        self._column_parser = column_parser
        self._initial_column_type = initial_type
        self._column_strategy = strategy
        self._unique_value_amount: int = len(column_parser.read_unique_values(index))

    def load_values(self, amount: int) -> list[str]:
        """
        The list doesn't contain the header (first row) of the survey data.

        :param amount: The number of values to load.

        :return: list[str]: A list of string values from the column.
        """
        return self._column_parser.read_column_entries(index=self._index, amount=amount)

    @property
    def index(self) -> int:
        return self._index

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Column):
            return False
        return self._column_strategy.name == other.column_strategy.name

    def __hash__(self) -> int:
        return hash(self._column_strategy.name)

    def convert_to(self, column_type: ColumnType):
        """
        Converts the current type of the column to a different one.
        If the conversion is allowed and possible is not checked in this method.
        It is assumed that the caller has already verified that the conversion is valid.

        :arg column_type: The target type to convert to.


        """
        self._column_strategy = ColumnStrategyFactory.create_strategy(
            name=self._column_strategy.name,
            column_type=column_type,
            column_parser=self._column_parser,
            column_index=self._index,
        )
        return True

    def get_values_count(self) -> dict[str, int]:
        return self._column_parser.count_values(self._column_strategy.name)

    def get_possible_conversions(self) -> set[ColumnType]:
        """
        Returns a set of all ColumnTypes that are possible for the current column.
        This only checks whether a conversion is possible based on the column’s content.
        It does not, for example, verify whether another ChoiceColumn already exists.

        :return: set[ColumnType]: A set of valid target types for conversion.
        """
        return {
            candidate_type
            for candidate_type in ColumnType
            if candidate_type.is_compatible_with(self._initial_column_type)
        }

    @property
    def column_strategy(self) -> ColumnStrategy:
        """
        The current strategy of the column.

        :return: ColumnStrategy: The strategy object defining the column's behavior.
        """
        return self._column_strategy

    @classmethod
    def from_model(
        cls,
        *,
        index: int,
        column_parser_type: ParserType,
        config,
        initial_column_type: ColumnType,
        strategy: StrategyModel,
    ) -> Column:
        """
        Loads a column that was saved in the project.
        :param index: The index of the column in the survey data.
        :param column_parser_type: The type of the parser to read the column in the survey data.
        :param config: The configuration of the parser.
        :param initial_column_type: The initial type of the column in the survey data.
        :param strategy: The model of the column strategy to use.
        :return: The reconstructed column.
        """
        return Column(
            index=index,
            column_parser=ColumnParserFactory.load(parser_type=column_parser_type, config=config),
            initial_type=initial_column_type,
            strategy=StrategyMapper.from_model(strategy),
        )

    @classmethod
    def create(cls, *, index: int, column_parser: ColumnParser) -> Column:
        """
        Creates a new column and extracts all the necessary information from the survey data.
        :param index: The index of the column in the survey data.
        :param column_parser: The parser to read the column in the survey data.
        :return: The created column.
        """
        # how the type is assed is set in the column_parser
        initial_column_type: ColumnType = column_parser.read_column_type(index)

        # categorical should technically be initial Numeric so it can be changed later
        strategy_column_type: ColumnType = initial_column_type
        if initial_column_type is ColumnType.CATEGORICAL:
            strategy_column_type = ColumnType.CATEGORICAL
            initial_column_type = ColumnType.NUMERIC

        column_strategy = ColumnStrategyFactory.create_strategy(
            name=column_parser.read_header(index),
            column_type=strategy_column_type,
            column_parser=column_parser,
            column_index=index,
        )
        return Column(
            index=index,
            column_parser=column_parser,
            initial_type=initial_column_type,
            strategy=column_strategy,
        )

    def to_model(self) -> ColumnModel:
        """
        Serializes the column into a model that contains all the information necessary to recreate it.
        :return: The model of the column.
        """
        return ColumnModel(
            index=self._index,
            strategy=StrategyMapper.to_model(self._column_strategy),
            initial_type=self._initial_column_type,
            parser_type=self._column_parser.get_parser_type(),
            parser_config=self._column_parser.get_parser_config(),
        )

    @property
    def initial_column_type(self):
        """The initial type determined by the parser"""
        return self._initial_column_type

    @property
    def unique_value_amount(self) -> int:
        """The amount of unique values in the column"""
        return self._unique_value_amount
