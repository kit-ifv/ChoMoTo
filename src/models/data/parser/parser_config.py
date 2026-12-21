from pathlib import Path

from pydantic import BaseModel


class CSVParserConfig(BaseModel):
    """This class stores the configuration for a CSV parser.

    :var path (Path): The file path of the CSV file to be parsed.
    :var separator (str): The separator used in the CSV file. Default is ",".
    """

    path: Path
    separator: str = ","


class ExcelParserConfig(BaseModel):
    """This class stores the configuration for an Excel parser.

    :var path (Path): The file path of the Excel parser to be parsed.
    """

    path: Path
