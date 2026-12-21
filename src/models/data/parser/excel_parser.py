import pandas as pd

from .panda_parser import PandaParser
from .parser_config import ExcelParserConfig
from .parser_type import ParserType


class ExcelParser(PandaParser):
    """This class reads an Excel file and stores its data in a pandas DataFrame.

    This class provides the functionality to read an Excel file from a given file path.
    It handles missing files and allows further processing of the data through pandas DataFrame.
    """

    _EMPTY_SPACE_REPLACEMENT = "_"

    def __init__(self, config: ExcelParserConfig):
        """
        Initialize an Excel parser instance with an empty dataframe.

        :param config: The configuration of the parser, containing the path of the survey data file.
        """
        super().__init__(survey_data_path=config.path, data_frame=pd.DataFrame())
        self.read()

    def read(self) -> bool:
        try:
            df = pd.read_excel(self.survey_data_path)
            df.columns = self._normalize_headers(df.columns)

            if df.empty:
                self._data_frame = df
                return True

            first_col_name = df.columns[0]
            first_col_data = df[first_col_name]

            is_int = pd.api.types.is_integer_dtype(first_col_data)

            is_sequential = False

            if is_int and not first_col_data.empty:
                start_val = first_col_data.iloc[0]
                expected_sequence = range(start_val, start_val + len(df))
                is_sequential = (first_col_data == expected_sequence).all()

            if is_int and is_sequential:
                self._data_frame = df.set_index(first_col_name, drop=True)
            else:
                self._data_frame = df

            return True
        except (FileNotFoundError, ValueError):
            return False

    def get_parser_type(self) -> ParserType:
        return ParserType.PANDA_EXCEL

    def get_parser_config(self) -> ExcelParserConfig:
        return ExcelParserConfig(path=self.survey_data_path)
