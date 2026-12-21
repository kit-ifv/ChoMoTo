from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from src.models.data.column.column_type import ColumnType
from src.models.data.range import Range

from .column_parser import ColumnParser


class PandaParser(ColumnParser, ABC):
    """This class represents an abstract survey data parser, that is using pandas DataFrames for data management.

    This class implements the methods of the ColumnParser abstract class
    and defines a new methods for its child classes. The columns are 0-indexed, without counting the index column.


    :var _data_frame (DataFrame): A pandas DataFrame containing the survey data.
    """

    def __init__(self, survey_data_path: Path, data_frame: pd.DataFrame):
        """Initialize a PandaParser object.

        :param survey_data_path: The path to the survey data file.
        :param data_frame: A pandas DataFrame containing the survey data.
        """
        super().__init__(survey_data_path=survey_data_path)
        self._data_frame = data_frame

    @property
    def column_count(self) -> int:
        return self._data_frame.shape[1]

    @property
    def row_count(self) -> int:
        return self._data_frame.shape[0]

    @staticmethod
    def _normalize_headers(columns):
        return [str(col).replace(" ", "_") for col in columns]

    def read_header(self, index: int) -> str:
        return self._data_frame.columns[index]

    def read_column_entries(self, index: int, amount: int) -> list[str]:
        return list(map(str, self._data_frame.iloc[:, index]))[:amount]

    def read_unique_values(self, index: int) -> set[str]:
        return set(map(str, self._data_frame.iloc[:, index]))

    def read_column_type(self, index: int) -> ColumnType:
        dtype = self._data_frame.iloc[:, index].dtype
        match dtype.kind:
            case "b":
                return ColumnType.BINARY
            case "i":
                unique_data = set(self._data_frame.iloc[:, index])
                if unique_data.issubset({0, 1}):
                    return ColumnType.BINARY
                elif len(unique_data) <= 10:
                    return ColumnType.CATEGORICAL
                else:
                    return ColumnType.NUMERIC
            case "f":
                return ColumnType.NUMERIC
            case _:
                return ColumnType.CATEGORICAL

    def read_numeric_range(self, index: int) -> Range:
        return Range(min=float(self._data_frame.iloc[:, index].min()), max=float(self._data_frame.iloc[:, index].max()))

    @abstractmethod
    def read(self) -> bool:
        """Load data from a survey data file into `data_frame` based on the path stored in the object.
        Checks if there is an id_column in the datafile. If yes - parser uses the given id_column,
        else - parser creates a new id_column for the dataframe.

        The existence of an id_column is checked through 3 properties: uniqueness, value_type (int) and sequentialness

        :return: True, if the data was read successfully and False if the file was not found.
        """

    @property
    def data_frame(self) -> pd.DataFrame:
        return self._data_frame

    def count_values(self, col_name: str) -> dict[str, int]:
        column = self._data_frame[col_name]
        counts = column.value_counts()
        return {str(key): int(value) for key, value in counts.items()}
