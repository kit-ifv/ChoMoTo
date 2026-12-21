from pathlib import Path

from src.models.data.column.column_data import ColumnData
from src.models.data.parser.parser_config import CSVParserConfig
from src.models.data.parser.parser_type import ParserType
from src.models.data.services.column_services import ColumnService
from src.models.project.choice_model import ChoiceModel


def test_choice_model_create():
    path: Path = Path("tests/unit/models/data/parser/test_input_file.csv")

    choice_model: ChoiceModel = ChoiceModel.create(
        name="test",
        description="desc",
        path=path,
        parser_config=CSVParserConfig(separator=";", path=path),
        parser_type=ParserType.PANDA_CSV,
    )

    assert choice_model.name == "test"
    assert choice_model.description == "desc"
    assert choice_model.survey_data_path == path
    assert choice_model.column_data is not None
    assert isinstance(choice_model.column_services, ColumnService)


def test_update_column_data_structure_with_valid_path_and_separator(real_choice_model: ChoiceModel) -> None:
    new_path: Path = Path("tests/unit/models/data/parser/test_input_file.csv")
    new_separator: str = ";"
    result: bool = real_choice_model.update_column_data_structure(path=new_path, separator=new_separator)
    assert result is True
    assert real_choice_model.column_data is not None
    assert isinstance(real_choice_model.column_services, ColumnService)


def test_update_column_data_structure_replaces_old_data(real_choice_model: ChoiceModel) -> None:
    old_column_data: ColumnData = real_choice_model.column_data
    old_column_services: ColumnService = real_choice_model.column_services
    new_path: Path = Path("tests/unit/models/data/parser/test_input_file.csv")
    new_separator: str = ";"
    real_choice_model.update_column_data_structure(path=new_path, separator=new_separator)
    assert real_choice_model.column_data is not old_column_data
    assert real_choice_model.column_services is not old_column_services


def test_update_column_data_structure_with_comma_separator(real_choice_model: ChoiceModel) -> None:
    new_path: Path = Path("tests/unit/models/data/parser/test_input_file.csv")
    new_separator: str = ","
    result: bool = real_choice_model.update_column_data_structure(path=new_path, separator=new_separator)
    assert result is True
    assert real_choice_model.column_data is not None


def test_update_column_data_structure_creates_new_column_services(real_choice_model: ChoiceModel) -> None:
    new_path: Path = Path("tests/unit/models/data/parser/test_input_file.csv")
    new_separator: str = ";"
    real_choice_model.update_column_data_structure(path=new_path, separator=new_separator)
    assert isinstance(real_choice_model.column_services, ColumnService)
    assert real_choice_model.column_services.column_data is real_choice_model.column_data
