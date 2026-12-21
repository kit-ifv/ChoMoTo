from functools import cached_property
from pathlib import Path

from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class DataLoadViewModel(NavigableViewModel):
    """View model for the data load page.

    Handles all user actions and business logic associated with
    the load view.
    """

    VIEW_MODEL_NAME = "Load project"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "data_load"
    """The route path of the view model for the nice-gui sub-page identification."""

    NUMBER_ROWS_SHOWN_IN_THE_MATRIX = 10
    """The number of rows that should be shown on the load page."""

    _PROP_MATRIX = "matrix"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the data load page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._current_project = self._model_communicator.application_state.loaded_project
        self._column_data = model_communicator.column_data

    def validate_navigation(self):
        if self._current_project is not self._model_communicator.application_state.loaded_project:
            return self._ERROR_INVALID_PROJECT
        if self._current_project.name is None:
            return self._ERROR_MISSING_NAME
        return None

    def update(self):
        self._reload_services()
        self._current_project = self._model_communicator.application_state.loaded_project
        self._clear_cache(self._PROP_MATRIX)

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._column_data = self._model_communicator.column_data

    def on_set_project_name(self, project_name: str):
        """
        Handles the event of setting the project name.

        :param project_name: The new name of the current project.
        """
        self._current_project.name = project_name

    def on_set_model_description(self, model_description: str):
        """
        Handles the event of setting the model description.

        :param model_description: The new description of the current model.
        """
        self._current_project.latest_model.description = model_description

    def on_choose_separator(self, separator: str):
        """
        Handles the event of choosing a new separator for the CSV-files.

        :param separator: The new separator for the csv-files.
        """
        if len(separator) == 1:
            self._model_communicator.update_column_data_structure(separator=separator)
            self._clear_cache(self._PROP_MATRIX)
            self.update()

    def is_separator_changeable(self):
        """
        Tells if the separator is changeable. (If csv changeable, if excel then not)

        :return: true if changeable, false otherwise
        """
        file_extension = Path(self._current_project.survey_data_path).suffix.lower()
        return file_extension == ".csv"

    @cached_property
    def matrix(self) -> dict[str, list[str]]:
        """
        Returns the matrix that should be shown on the load page.

        The number of entries, that will be returned is bounded by the constant self.NUMBER_ROWS_SHOWN_IN_THE_MATRIX.

        :return: Dictionary with column names as key and column's entries as values.
        """
        column_matrix = {}
        for column in self._column_data.columns:
            column_matrix[column.column_strategy.name] = column.load_values(amount=self.NUMBER_ROWS_SHOWN_IN_THE_MATRIX)
        return column_matrix

    @property
    def project_name(self) -> str:
        """
        Returns the name of the current project.

        :return: the name of the current project.
        """
        return self._current_project.name

    @property
    def project_description(self) -> str:
        """
        Returns the description of the current project.

        :return: the description of the current project.
        """
        return self._current_project.latest_model.description

    @property
    def column_count(self) -> int:
        """
        Returns the number of columns in the survey data file.

        :return: the number of columns.
        """
        return len(self._column_data.columns)

    @property
    def row_count(self) -> int:
        """
        Returns the number of rows in the survey data file.

        :return: the number of rows.
        """
        return self._column_data.row_count

    @property
    def separator(self) -> str:
        """
        Returns the separator for the csv-files.

        :return: basic separator for the csv-files.
        """
        return self._current_project.latest_model.separator
