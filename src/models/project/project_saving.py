from pathlib import Path
from typing import Final

from pydantic import BaseModel

from src.models.configuration.settings import Settings
from src.models.data.column.column import ColumnModel
from src.models.model_computation.calculator_config import CalculatorConfig
from src.models.model_computation.calculator_factory import CalculatorFactory
from src.models.model_computation.model_calculator import ModelCalculator
from src.models.project.choice_model import ChoiceModel
from src.models.project.choice_model_saving import ChoiceModelMapper, ChoiceModelModel
from src.models.project.history_log import HistoryLog
from src.models.project.project import Project

ChoiceModelModel.model_rebuild(_types_namespace={"ColumnModel": ColumnModel})


class ProjectModel(BaseModel):
    """
    This class represents a model of a project and contains all the information necessary
    to recreate that project.
    """

    history_log: HistoryLog
    model_names: list[str]
    survey_data_path: Path
    project_name: str
    calculator_config: CalculatorConfig
    path: Path
    app_version: str | None = None


class ProjectMapper:
    """This class is responsible for mapping a project to its model and vice versa."""

    _MODELS_DIRECTORY_PATH: Final[str] = "models"
    _MODEL_CONFIG_FILE_NAME: Final[str] = "config.json"

    @staticmethod
    def to_model(project: Project) -> ProjectModel:
        """
        This method creates a model from the given project that contains all the information necessary to recreate it.
        :param project: the project to be mapped.
        :return: The created model.
        """
        settings = Settings.get_instance()
        return ProjectModel(
            history_log=project.history_log,
            model_names=[choice_model.name for choice_model in project.choice_models],
            survey_data_path=project.survey_data_path,
            project_name=project.name,
            calculator_config=CalculatorConfig(
                calculator_type=project.model_calculator.get_calculator_type(),
                language_type=project.model_calculator.get_language_type(),
                models_path=settings.project_path / project.name / ProjectMapper._MODELS_DIRECTORY_PATH,
                template_path=project.model_calculator.get_template_path(),
            ),
            path=Path(""),
            app_version=settings.APP_VERSION
        )

    @staticmethod
    def from_model(model: ProjectModel) -> Project:
        """
        This method recreates a project from the given model.
        :param model: The model of the project to be recreated.
        :return: The recreated project.
        :raises FileNotFoundError: If the config file of one of the choice models does not exist.
        """
        models_base_dir = model.path / ProjectMapper._MODELS_DIRECTORY_PATH
        choice_models: list[ChoiceModel] = []
        for model_name in model.model_names:
            config_file = models_base_dir / model_name / ProjectMapper._MODEL_CONFIG_FILE_NAME
            if config_file.exists():
                choice_model: ChoiceModelModel = ChoiceModelModel.model_validate_json(
                    config_file.read_text(encoding="utf-8")
                )
                choice_models.append(ChoiceModelMapper.from_model(choice_model))
            else:
                raise FileNotFoundError(f"File {config_file} not found")

        calculator: ModelCalculator = CalculatorFactory.create(model.calculator_config)
        return Project.load(
            history_log=model.history_log,
            models=choice_models,
            name=model.project_name,
            path=model.survey_data_path,
            calculator=calculator,
        )
