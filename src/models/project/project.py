from __future__ import annotations

import shutil
from copy import deepcopy
from pathlib import Path

from src.models.automation.estimator_factory import build_simple_estimator

from src.models.automation.automatic_estimator import SimpleEstimator
from src.models.configuration.settings import Settings
from src.models.data.parser.parser_config import CSVParserConfig, ExcelParserConfig
from src.models.data.parser.parser_type import ParserType
from src.models.model_computation.model_calculator import ManualStrategy, ModelCalculator
from src.models.model_computation.output_reader import ROutputReader
from src.models.model_computation.script_builder import RScriptBuilder
from src.models.model_computation.script_runner import RRunner
from src.models.project.choice_model import ChoiceModel
from src.models.project.history_log import HistoryLog
from src.views.Notifier import Notifier


class Project:
    def __init__(
        self,
        history_log: HistoryLog,
        model_calculator: ModelCalculator,
        choice_models: list[ChoiceModel],
        survey_data_path: Path,
        name: str,
    ):
        self.history_log = history_log
        self.model_calculator = model_calculator
        self.choice_models: list[ChoiceModel] = choice_models
        self.survey_data_path = survey_data_path
        self.name = name

        if not self.choice_models:
            self.create_choice_model_first(
                path=survey_data_path, separator=Settings.get_instance().basic_separator, description=""
            )

        # TODO: Should not be hardcoded in the future:
        self.estimator = build_simple_estimator(
            model_calculator=model_calculator,
            history_log=history_log,
            choice_model=self.latest_model,
            current_project=self,
        )

    def add_choice_model(self, choice_model: ChoiceModel):
        if choice_model is not None:
            self.choice_models.append(choice_model)

    @classmethod
    def create(cls, name: str, path: Path) -> "Project":
        """
        This method creates a new project with the given name and path.
        :param name: The name of the project.
        :param path: The path where the project should be created.
        :return: The created project.
        """
        settings = Settings.get_instance()
        history_log = HistoryLog(
            log_path=settings.project_path / name / "history_log.txt"
        )  # path to the project folder.
        models_directory = settings.project_path / name / "models"
        script_builder = RScriptBuilder(
            template_path=Path(
                "models/model_computation/templates/template_all_types.R.j2"
            ).resolve(),  # change template path here
            models_directory=models_directory,
        )
        runner = RRunner(models_directory=models_directory)
        reader = ROutputReader(models_directory=models_directory)
        model_calculator = ManualStrategy(builder=script_builder, runner=runner, reader=reader)
        choice_models: list[ChoiceModel] = []
        path = Path(path)
        name = name

        return Project(
            history_log=history_log,
            model_calculator=model_calculator,
            choice_models=choice_models,
            survey_data_path=path,
            name=name,
        )

    def save_as(self) -> bool:
        """
        This method saves the project together with all the choice models it contains.
        :return: Whether the project was saved successfully.
        """
        from .project_saving import ProjectMapper

        try:
            # project_path = self.path / self.name todo let user choo se path and then
            project_path = Settings.get_instance().project_path / self.name
            project_path.mkdir(parents=True, exist_ok=True)

            project_model = ProjectMapper.to_model(self)
            project_data_file = project_path / "project_data.json"
            project_data_file.write_text(project_model.model_dump_json(indent=2), encoding="utf-8")

            for choice_model in self.choice_models:
                if not choice_model.save(project_path):
                    # todo return which one failed
                    return False
            return True
        except Exception as exception:
            Notifier.error(f"Failed to save project {self.name}:, {exception}")
            return False

    @classmethod
    def load(
        cls, *, history_log: HistoryLog, models: list[ChoiceModel], name: str, path: Path, calculator: ModelCalculator
    ) -> Project:
        """
        This method loads a project with the given attributes
        :param history_log: The projects history log.
        :param models: The choice models created in this project.
        :param name: The name of the project.
        :param path: The path where the project is saved.
        :param calculator: The calculator it uses to calculate the models.
        :return: The project instance.
        """
        return Project(
            history_log=history_log,
            model_calculator=calculator,
            choice_models=models,
            survey_data_path=path,
            name=name,
        )

    @property
    def latest_model(self) -> ChoiceModel:
        """This model returns the latest choice model in the project.

        :return: The latest choice model.
        """
        return self.choice_models[-1]

    def undo(self, times: int, branch: bool = False) -> bool:
        """This method makes the undo- and branching undo-operations possible.


        :param times : Number of models to undo.
        :param branch : If true, perform a branching undo.


        :return: True if the operation succeeded, False otherwise.
        """
        if times > len(self.choice_models):
            return False

        if branch:
            pass  # @TODO if we choose to implement branching undo implement it here.
        else:
            for _ in range(times):
                if len(self.choice_models) == 0:
                    return False
                choice_model = self.choice_models.pop()

                model_path = Path(Settings.get_instance().project_path / self.name / "models" / choice_model.name)

                if model_path.exists() and model_path.is_dir():
                    try:
                        shutil.rmtree(model_path)
                    except Exception as e:
                        print(f"Failed to delete model: {e}")
            self.save_as()
            return self.history_log.update_undo(times)

        return False

    def create_choice_model_first(self, path: Path, separator: str, description: str) -> bool:
        """
        This method creates a first choice model of the project with the survey data file
        from the given path and with the given CSV-separator. It returns true if creating
        succeeded and false if an error occurred.

        :param path: The path to the survey data.
        :param separator: The CSV-separator of the survey data.
        :param description: The description of the choice model.
        :return: True if creating succeeded, False otherwise.
        """
        if len(self.choice_models) != 0:
            return False

        # check which parser to use:
        file_extension = Path(path).suffix.lower()
        match file_extension:
            case ".csv":
                parser_type = ParserType.PANDA_CSV
                parser_config = CSVParserConfig(path=path, separator=separator)
                self.choice_models.append(
                    ChoiceModel.create(
                        name=self.name + "_V1",
                        description=description,
                        path=path,
                        parser_config=parser_config,
                        parser_type=parser_type,
                    )
                )
            case ".xlsx" | ".xls":
                parser_type = ParserType.PANDA_EXCEL
                parser_config = ExcelParserConfig(path=path)
                self.choice_models.append(
                    ChoiceModel.create(
                        name=self.name + "_V1",
                        description=description,
                        path=path,
                        parser_config=parser_config,
                        parser_type=parser_type,
                    )
                )
            case _:
                return False

        # find choice suggestion

        return True

    def create_choice_model_iteration(self) -> bool:
        """This method creates a non-first choice model, taking over the parsed survey data file
        from the latest choice model of this project. It returns true if the creation succeeded
        and false if an error occurred.

        :return: True if creating succeeded, False otherwise.
        """
        # check if there is already a choice model, because this method is only for non-first choice models.
        if len(self.choice_models) == 0:
            return False

        # get data from previous model
        model_version: int = len(self.choice_models) + 1
        name: str = self.name + f"_V{model_version}"
        previous_choice_model: ChoiceModel = self.choice_models[model_version - 2]
        previous_model_name: str = previous_choice_model.name
        description: str = previous_choice_model.description
        survey_data_path: Path = previous_choice_model.survey_data_path

        # create deep copies of column data and services. so the configurations stay the same.
        # Deepcopying them together preserves the internal references between column_services and column_data
        column_data, column_services = deepcopy(
            (previous_choice_model.column_data, previous_choice_model.column_services)
        )
        nest_structure = deepcopy(previous_choice_model.nest_structure)

        # use constructor not create to get the same configuration as previous model
        new_choice_model: ChoiceModel = ChoiceModel(
            name=name,
            previous_model_name=previous_model_name,
            description=description,
            survey_data_path=survey_data_path,
            column_data=column_data,
            column_services=column_services,
            nest_structure=nest_structure,
            separator=previous_choice_model.separator,
        )
        new_choice_model.save(path=Settings.get_instance().project_path / self.name)
        self.choice_models.append(new_choice_model)

        return True

    def update_history_log(self) -> bool:
        """This method updates the history log of the project.

        :return: True if the update succeeded, False otherwise.
        """

        if len(self.choice_models) == 0:
            return False

        return self.history_log.update_log(choice_models=self.choice_models)
