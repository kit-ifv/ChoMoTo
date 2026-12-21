from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Type, TypeVar

from src.models.data.column.column_type import ColumnType
from src.models.data.parser.parser_type import ParserType
from src.models.data.range import Range

T = TypeVar("T", bound="ColumnParser")


class SingletonParserMeta(type(ABC)):
    """Metaclass to ensure only one instance of a specific parser exists."""

    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]

    @classmethod
    def reset_instances(mcs):
        """Call this when switching projects to allow new paths to be loaded."""
        mcs._instances = {}


class ColumnParser(ABC, metaclass=SingletonParserMeta):
    """This abstract class is an interface that defines the column parser methods.

    This methods will be used by the model to get needed data from survey data files given by the user.
    """

    @classmethod
    def get_instance(cls: Type[T], survey_data_path: Path) -> T:
        """
        Returns the singleton instance of the specific child class.
        If it doesn't exist, it initializes it with the provided path.
        """
        return cls(survey_data_path)

    def __init__(self, survey_data_path: Path):
        self._survey_data_path = survey_data_path

    @property
    def survey_data_path(self) -> Path:
        """The path to the survey data file."""
        return self._survey_data_path

    @property
    @abstractmethod
    def column_count(self) -> int:
        """This method returns the number of columns in the data frame.

        :return: the number of columns in the data frame.
        """

    @property
    @abstractmethod
    def row_count(self) -> int:
        """This method returns the number of rows in the data frame.

        :return: the number of rows in the data frame.
        """

    @abstractmethod
    def read_header(self, index: int) -> str:
        """This method returns the header of the column with specified index in the data frame.

        :param index: index of the column to be read.

        :return: the header of the column with specified index.
        """

    @abstractmethod
    def read_column_entries(self, index: int, amount: int) -> list[str]:
        """This method returns the specified amount of entries from the column with specified index in the data frame.

        :param index: the index of the column to be read.
        :param amount: the amount of entries to be returned.

        :return: a list of first "amount" entries from the column with specified index.
        """

    @abstractmethod
    def read_unique_values(self, index: int) -> set[str]:
        """This method returns all the unique values in the column with specified index in the data frame.

        :param index: the index of the column to be read.

        :return: a set of all unique values in the column with specified index.
        """

    @abstractmethod
    def read_column_type(self, index: int) -> ColumnType:
        """This method returns the column type of the column with specified index in the data frame.

        :param index: the index of the column to be read.

        :return: the ColumnType of the column with specified index based on column entries.
        """

    @abstractmethod
    def read_numeric_range(self, index: int) -> Range:
        """This method returns the range of all numbers in the column with specified index in the data frame.

        :param index: the index of the column to be read.

        :return: the Range of the column with specified index based on column entries.
        """

    @abstractmethod
    def get_parser_type(self) -> ParserType:
        """This method returns the type of the parser."""

    @abstractmethod
    def get_parser_config(self) -> Any:
        """This method returns the parser configuration."""

    @abstractmethod
    def count_values(self, col_name: str) -> dict[str, int]:
        """This method counts how often a value occurs in the given column with specified index.
        It returns a dictionary with the column head and number of occurrences.

        :param col_name: the name of the column to be read.
        :return: the dictionary with the column head and number of occurrences.
        """
