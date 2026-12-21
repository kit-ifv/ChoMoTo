from pathlib import Path

import pytest

from src.models.application_state import ApplicationState
from src.models.configuration.settings import Settings
from src.models.data.column.column_data import ColumnData
from src.models.data.parser.column_parser import ColumnParser
from src.models.data.parser.parser_config import CSVParserConfig
from src.models.data.parser.parser_factory import ColumnParserFactory
from src.models.data.parser.parser_type import ParserType
from src.models.data.result.model_result import ModelResult
from src.models.data.result.result import Result
from src.models.data.services.column_services import ColumnService
from src.models.model_computation.model_calculator import ManualStrategy
from src.models.model_computation.output_reader import ROutputReader
from src.models.model_computation.script_builder import RScriptBuilder
from src.models.model_computation.script_runner import RRunner
from src.models.project.choice_model import ChoiceModel
from src.models.project.choice_model_saving import ChoiceModelMapper, ChoiceModelModel
from src.models.project.history_log import HistoryLog
from src.models.project.project import Project


@pytest.fixture
def chomoto_path() -> Path:
    return Path.home() / "Desktop" / "Chomoto"


@pytest.fixture
def parser() -> ColumnParser:
    return ColumnParserFactory().create(
        parser_type=ParserType.PANDA_CSV,
        config=CSVParserConfig(path=Path(Path.home() / "Desktop" / "chomoto_test.csv"), separator=","),
    )


@pytest.fixture
def choice_model(parser) -> ChoiceModel:
    data: ColumnData = ColumnData.create(column_parser=parser)
    return ChoiceModel(
        name="model1",
        description="TEST",
        survey_data_path=Path(Path.home() / "Desktop" / "chomoto_test.csv"),
        model_result=ModelResult(
            estimates=[Result(title="test_result", values={"car": 1.234})],
            overview=[],
            likelihood_ratio=[],
            meta_data={},
        ),
        column_services=ColumnService(data),
        column_data=data,
    )


@pytest.mark.skip(reason="This test actually creates folders and files on your local disk.")
def test_save_and_load_project(chomoto_path, choice_model, parser) -> None:
    project_path_dir: Path = chomoto_path
    calculator = ManualStrategy(
        builder=RScriptBuilder(
            template_path=project_path_dir / "template", models_directory=project_path_dir / "models"
        ),
        runner=RRunner(project_path_dir / "script"),
        reader=ROutputReader(models_directory=project_path_dir / "models"),
    )
    second_data: ColumnData = ColumnData.create(column_parser=parser)
    second_choice_model: ChoiceModel = ChoiceModel(
        name="model2",
        description="description2",
        survey_data_path=Path(Path.home() / "Desktop" / "chomoto_test.csv"),
        model_result=ModelResult(estimates=[], overview=[], meta_data={}, likelihood_ratio=[]),
        column_services=ColumnService(second_data),
        column_data=second_data,
    )
    models: list[ChoiceModel] = [choice_model, second_choice_model]
    project: Project = Project(
        history_log=HistoryLog(log_path=project_path_dir / "history"),
        model_calculator=calculator,
        choice_models=models,
        survey_data_path=Path(Path.home() / "Desktop" / "chomoto_test.csv"),
        name="test_project_name",
    )

    application: ApplicationState = ApplicationState(
        settings=Settings.get_instance(), loaded_project=project, recent_projects={}
    )
    application.save_project()

    # Reloading the project
    application.load_project(project_path_dir / "test_project_name")
    loaded_project: Project = application.loaded_project
    assert isinstance(loaded_project, Project)
    assert loaded_project.survey_data_path == Path(Path.home() / "Desktop" / "chomoto_test.csv")
    assert loaded_project.name == "test_project_name"


def test_save_choice_model_creates_folder_and_file(tmp_path, choice_model):
    project_root = tmp_path

    success = choice_model.save(project_root)  # For actual tests on computer e.g: Path.home()/"Desktop"/"TestChomoto"

    expected_model_dir = project_root / "models" / choice_model.name
    expected_config_file = expected_model_dir / "config.json"

    assert success is True
    assert expected_model_dir.is_dir(), "The model directory was not created"
    assert expected_config_file.is_file(), "The config.json file was not created"

    content = expected_config_file.read_text(encoding="utf-8")
    assert '"name":' in content  # Basic check to see if serialized data is there


def test_load_choice_model_from_path(tmp_path, choice_model) -> None:
    project_root = tmp_path
    expected_model_dir = project_root / "models" / choice_model.name
    expected_config_file = expected_model_dir / "config.json"
    choice_model.save(tmp_path)
    model: ChoiceModelModel = ChoiceModelModel.model_validate_json(expected_config_file.read_text(encoding="utf-8"))
    rebuilt_model: ChoiceModel = ChoiceModelMapper.from_model(model)
    assert isinstance(rebuilt_model, ChoiceModel)
    assert rebuilt_model.name == choice_model.name
    assert rebuilt_model.description == choice_model.description
    assert rebuilt_model.survey_data_path == choice_model.survey_data_path
