from __future__ import annotations

from pydantic import BaseModel

from src.models.data.column.column import Column, ColumnModel
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.choice_column import ChoiceColumn
from src.models.data.parser.column_parser import ColumnParser


class ColumnDataModel(BaseModel):
    columns: list[ColumnModel]
    row_count: int


class ColumnData:
    """
    Contains the columns of the survey data.
    """

    def __init__(self, columns: list[Column], row_count: int):
        """
        Creates the ColumnData object that contains the columns of the survey data.
        :param columns: The columns of the survey data.
        """
        self._columns: list[Column] = columns
        self.row_count = row_count

    @property
    def columns(self) -> list[Column]:
        """The list of columns from the survey data."""
        return self._columns

    def all_references_selected(self) -> bool:
        """
        Returns if a reference category is selected for all categorical influence factors.

        :return: True if a reference category is selected for all categorical influence factors, False otherwise.
        """
        for column in self.columns:
            category = column.column_strategy.as_categorical()
            if category is not None:
                if category.reference is None:
                    return False
        return True

    def get_influence_factors(self) -> list[Column]:
        """
        Returns all the columns that are influence factors - have type Binary, Categorical or Numeric.

        :return: A list with Columns, that are influence factors
        """
        return list(
            self.get_columns_by_type(column_type=ColumnType.CATEGORICAL)
            + self.get_columns_by_type(column_type=ColumnType.NUMERIC)
            + self.get_columns_by_type(column_type=ColumnType.BINARY)
        )

    def get_values_count(self, col_id: int) -> dict[str, int]:
        return self._columns[col_id].get_values_count()

    def get_columns_by_type(self, column_type: ColumnType) -> list[Column]:
        """
        Returns all the columns that have the strategy belonging to the given type.

        :arg column_type: The type of column strategy to filter by.

        :return: list[Column]: A list of columns matching the specified type.
        """
        return [column for column in self._columns if column.column_strategy.type.value == column_type.value]

    def get_choice_column(self) -> ChoiceColumn | None:
        """
        Returns the choice column.

        :return: ChoiceColumn | None: The ChoiceColumn object, or None if it was not set yet.
        """
        for column in self._columns:
            if column.column_strategy.type == ColumnType.CHOICE:
                return column.column_strategy.as_choice()
        return None

    def get_person_id_column(self) -> Column | None:
        """
        Returns the person id column.

        :return: Column | None: The Column object of the person id column, or None if it was not set yet.
        """
        for column in self._columns:
            if column.column_strategy.type == ColumnType.PERSON_ID:
                return column
        return None

    @classmethod
    def create(cls, column_parser: ColumnParser) -> ColumnData:
        """
        Generates the list of Columns using the given ColumnParser.
        :param column_parser: The parser used to initialize the columns.
        :return: the created ColumnData
        """
        return ColumnData(
            columns=[
                Column.create(index=index, column_parser=column_parser) for index in range(column_parser.column_count)
            ],
            row_count=column_parser.row_count,
        )

    @classmethod
    def from_model(cls, columns: list[ColumnModel], row_count: int) -> ColumnData:
        """Reconstructs the ColumnData object from the given model.
        :param columns: The list of ColumnModels
        :param row_count: The number of rows in the survey data.
        :return: The reconstructed ColumnData object.
        """

        return ColumnData(
            columns=[
                Column.from_model(
                    index=column.index,
                    column_parser_type=column.parser_type,
                    config=column.parser_config,
                    initial_column_type=column.initial_type,
                    strategy=column.strategy,
                )
                for column in columns
            ],
            row_count=row_count,
        )

    def to_model(self) -> ColumnDataModel:
        """
        Serializes the object into a model that contains the columns of the survey data.
        :return: The serialized object.
        """
        return ColumnDataModel(columns=[Column.to_model(column) for column in self.columns], row_count=self.row_count)
