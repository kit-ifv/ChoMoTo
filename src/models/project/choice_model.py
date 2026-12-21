from pathlib import Path
from typing import Final

from src.models.data.column.column import Column
from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.parser.column_parser import SingletonParserMeta
from src.models.data.parser.parser_config import CSVParserConfig
from src.models.data.parser.parser_factory import ColumnParserFactory
from src.models.data.parser.parser_type import ParserType
from src.models.data.result.model_result import ModelResult
from src.models.data.services.column_services import ColumnService
from src.models.nesting.nest_structure import NestStructure


class ChoiceModel:
    _MODELS_PATH: Final[str] = "models"
    _CONFIG_FILE_NAME: Final[str] = "config.json"

    def __init__(
        self,
        *,
        name: str,
        description: str,
        survey_data_path: Path,
        separator: str | None = ";",  # todo change back
        model_result: ModelResult | None = None,
        column_services: ColumnService,
        column_data: ColumnData,
        previous_model_name: str | None = None,
        nest_structure: NestStructure | None = None,
        interaction_transformations: list[dict[str, str]] | None = None
    ):
        self._previous_model_name = previous_model_name
        self.name = name
        self.description = description
        self.survey_data_path = survey_data_path
        self.separator = separator
        self.model_result = model_result
        self._column_services = column_services
        self._column_data = column_data
        self.nest_structure = nest_structure
        self.interaction_transformations = interaction_transformations

    @classmethod
    def create(cls, name: str, description: str, path: Path, parser_config, parser_type: ParserType) -> "ChoiceModel":
        """Creates a new choice model instance.

        :param name : The name of the choice model.
        :param description : The description of the choice model.
        :param path : The path to the survey data file.
        :param parser_config : The configuration for the column parser.
        :param parser_type : The parser type for the column parser.

        :return: A new instance of ChoiceModel.
        """
        SingletonParserMeta.reset_instances()
        parser = ColumnParserFactory.create(parser_type=parser_type, config=parser_config)
        column_data = ColumnData.create(column_parser=parser)
        column_services = ColumnService(column_data)
        csv_separator: str | None = None
        if parser_type == ParserType.PANDA_CSV:
            csv_separator = parser_config.separator

        choice_model = ChoiceModel(
            name=name,
            description=description,
            survey_data_path=path,
            column_services=column_services,
            column_data=column_data,
            separator=csv_separator,
        )

        choice_model._assign_automated_columns()

        return choice_model

    def save(self, path: Path) -> bool:
        """
        Saves the choice model as a json file.
        :param path : The path of the root project.
        :return: True if the save operation was successful, False otherwise.
        """
        from src.models.project.choice_model_saving import ChoiceModelMapper, ChoiceModelModel

        models_dir: Path = path / self._MODELS_PATH
        model_path: Path = models_dir / self.name
        model_path.mkdir(parents=True, exist_ok=True)
        config_file: Path = model_path / self._CONFIG_FILE_NAME
        model: ChoiceModelModel = ChoiceModelMapper.to_model(self)
        config_file.write_text(model.model_dump_json(indent=2), encoding="utf-8")
        return True

    @property
    def column_data(self) -> ColumnData:
        """The column data associated with the choice model."""
        return self._column_data

    def update_column_data_structure(self, path: Path, separator: str) -> bool:
        """THis method creates a new column_data and new column_services with the new given path and separator.
        The old Data will be lost.

        :param path: The path where the new column_data should be saved.
        :param separator: The separator for the new column_data.


        :return: True if the update was successful, False otherwise.
        """

        # @todo parsertype nicht hardcoded machen
        parser = ColumnParserFactory.create(
            parser_type=ParserType.PANDA_CSV, config=CSVParserConfig(path=path, separator=separator)
        )
        self.separator = separator
        self._column_data = ColumnData.create(column_parser=parser)
        self._column_services = ColumnService(self._column_data)

        self._assign_automated_columns()
        return True

    def _assign_automated_columns(self) -> None:
        """Assigns possible Choice- and PersonID columns if they were found"""

        column_services: ColumnService = self.column_services
        choice_column_suggestion: Column = column_services.automatic_column_assigner.find_choice_suggestion()
        person_id_column_suggestion: Column = column_services.automatic_column_assigner.find_person_id_suggestion()
        if choice_column_suggestion is not None:
            column_services.type_handler.convert_type(column=choice_column_suggestion, target_type=ColumnType.CHOICE)
        if person_id_column_suggestion is not None:
            column_services.type_handler.convert_type(
                column=person_id_column_suggestion, target_type=ColumnType.PERSON_ID
            )

    @property
    def column_services(self) -> ColumnService:
        """The column services associated with the choice model."""
        return self._column_services

    @property
    def previous_model_name(self) -> str | None:
        return self._previous_model_name

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ChoiceModel):
            return False
        return self.name == other.name and self.description == other.description

    def __hash__(self) -> int:
        return hash(self.name)
