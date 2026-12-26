import time

from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class ExecutionViewModel(NavigableViewModel):

    VIEW_MODEL_NAME = "Execution"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "execution"
    """The route path of the view model for the nice-gui sub-page identification."""

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."
    _ERROR_NOT_ALL_REFERENCES = "A reference must be selected for each category."
    _START_CALCULATION_TEXT = "Start calculation"
    _RESTART_CALCULATION_TEXT = "Restart calculation"
    _INFLUENCE_FACTOR_PAGE_INDEX = 7
    _DEFAULT_TIME = "00:00"
    _FORMATTED_TIME = "{:02d}:{:02d}"

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the execution page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self.terminal_log = ""
        self._model_calculator = None
        self.start_time = None
        self.end_time = None
        self.execution_error = None
        self.is_running = False
        self._current_project = model_communicator.application_state.loaded_project
        self._column_data = model_communicator.column_data

    def update(self):
        self._reload_services()

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._current_project = self._model_communicator.application_state.loaded_project
        self._column_data = self._model_communicator.column_data

    def validate_navigation(self):
        if self._current_project is not self._model_communicator.application_state.loaded_project:
            return self._ERROR_INVALID_PROJECT
        if self._current_project.name is None:
            return self._ERROR_MISSING_NAME
        if self._column_data is None:
            return self._ERROR_MISSING_DATA
        if self._column_data.get_person_id_column() is None:
            return self._ERROR_NO_PERSON_ID
        if self._column_data.get_choice_column() is None:
            return self._ERROR_NO_CHOICE
        if self._column_data.get_choice_column().reference is None:
            return self._ERROR_NO_REFERENCE
        if not self._column_data.all_references_selected():
            return self._ERROR_NOT_ALL_REFERENCES
        return None

    def _handle_r_output(self, line: str):
        self.terminal_log += line + "\n"

    @property
    def has_result(self) -> bool:
        return (
            self._current_project.latest_model is not None
            and self._current_project.latest_model.model_result is not None
        )

    @property
    def button_text(self) -> str:
        return self._RESTART_CALCULATION_TEXT if self.has_result else self._START_CALCULATION_TEXT

    async def on_start_execution(self):
        """This method handles the event of starting the execution of the current discrete choice model"""
        if self.is_running:
            return

        self.terminal_log = ""
        self.execution_error = None
        self.start_time = time.time()
        self.end_time = None
        self.is_running = True
        
        if self._current_project is None:
            return
        
        self._model_calculator = self._current_project.model_calculator
        self._model_communicator.application_state.save_project()
        self._current_project.update_history_log()

        try:
            self._current_project.latest_model.model_result = await self._model_calculator.execute(
                choice_model=self._current_project.latest_model, output_callback=self._handle_r_output
            )
            self._model_communicator.application_state.save_project()
        except Exception as e:
            self.execution_error = str(e)
        finally:
            self.is_running = False
            self.end_time = time.time()
            self._reload_services()

    def on_show_results(self):
        """This method navigates the user to the result page which is the page after the execution page."""
        self._navigation_manager.next_page()

    def on_adjust_parameters(self):
        """This method navigates the user to the influence factor page to adjust the parameters."""
        self._navigation_manager.to_page(self._INFLUENCE_FACTOR_PAGE_INDEX)
        var = self._current_project.latest_model.model_result is not None

    @property
    def formatted_time(self) -> str:
        """
        This method formats the time from beginning of the execution.

        :return: a string with the formatted time.
        """
        if self.start_time is None:
            return self._DEFAULT_TIME

        ref_time = self.end_time if self.end_time else time.time()

        elapsed = int(ref_time - self.start_time)
        minutes, seconds = divmod(elapsed, 60)
        return self._FORMATTED_TIME.format(minutes, seconds)
