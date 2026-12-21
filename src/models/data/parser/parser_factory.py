from src.models.data.parser.column_parser import ColumnParser, SingletonParserMeta
from src.models.data.parser.csv_parser import CSVParser
from src.models.data.parser.excel_parser import ExcelParser
from src.models.data.parser.parser_config import CSVParserConfig, ExcelParserConfig
from src.models.data.parser.parser_type import ParserType


class ColumnParserFactory:
    """This class creates parsers needed to read the survey-data file"""

    _REGISTRY: dict[ParserType, type[ColumnParser]] = {
        ParserType.PANDA_CSV: CSVParser,
        ParserType.PANDA_EXCEL: ExcelParser,
    }

    @classmethod
    def create(cls, *, parser_type: ParserType, config) -> ColumnParser:
        """
        This method creates a new parser based on the given parser type and configuration, unless a parser with the same
        configuration already exists. In that case it takes the parser from the registry which prevents that a new
        parser is created for each column when rebuilding the dataframe.
        :param parser_type: The type of the parser to create.
        :param config: The configuration for the parser.
        :return: The correctly configured parser.
        :raises: ValueError: if the parser type is not supported.
        """
        try:
            parser_cls = cls._REGISTRY[parser_type]
        except KeyError:
            raise ValueError(f"Unknown parser type: {parser_type}")

        existing = SingletonParserMeta._instances.get(parser_cls)
        if existing is not None and existing.get_parser_config() == config:
            return existing
        SingletonParserMeta.reset_instances()
        return parser_cls(config)

    @classmethod
    def load(cls, parser_type: ParserType, config) -> ColumnParser:
        """
        This method creates a new parser based on the given parser type and configuration.
        :param parser_type: The type of the parser to create.
        :param config: The configuration for the parser.
        :return: The correctly configured parser.
        :raises: ValueError: if the parser type is not supported.
        """
        if parser_type == ParserType.PANDA_CSV:
            return cls.create(
                parser_type=parser_type, config=CSVParserConfig(path=config["path"], separator=config["separator"])
            )
        else:
            return cls.create(parser_type=parser_type, config=ExcelParserConfig(path=config["path"]))
