from enum import Enum


class ParserType(Enum):
    """
    This enum holds the different types of parsers. Future types can be added at each time.

    """

    PANDA_CSV = "PandaCSV"
    PANDA_EXCEL = "PandaExcel"
