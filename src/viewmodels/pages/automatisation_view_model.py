import time
from typing import Callable

from src.models.automation.automation_progress import AutomationProgress
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class AutomatizationViewModel(NavigableViewModel):
    """View model for the automatization page. Handles all user actions and business logic
    associated with the automatization view.
    """

    VIEW_MODEL_NAME = "Automatization"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "automatization"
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
    _DEFAULT_TIME = "00:00"
    _FORMATTED_TIME = "{:02d}:{:02d}"
    _RESULT_PAGE_INDEX = 11

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the automatization page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._automation_progress = AutomationProgress()
        self._automation_progress.subscribe(self.on_progress_update)
        self._listeners: list[Callable] = []
        self._model_calculator = None
        self.start_time = None
        self.end_time = None
        self.execution_error = None
        self.is_running = False
        self._current_project = model_communicator.application_state.loaded_project
        self._column_data = model_communicator.column_data

    def update(self):
        self._reload_services()

    def subscribe(self, callback):
        self._listeners.append(callback)

    def notify(self):
        for callback in self._listeners:
            callback()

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

    def on_progress_update(self, progress: AutomationProgress):
        self.notify()

    @property
    def has_result(self) -> bool:
        return (
            self._current_project.latest_model is not None
            and self._current_project.latest_model.model_result is not None
        )

    @property
    def button_text(self) -> str:
        return self._RESTART_CALCULATION_TEXT if self.has_result else self._START_CALCULATION_TEXT

    async def on_start_search(self):
        """This method handles the event of starting the execution of the current discrete choice model"""
        if self.is_running:
            return

        self.execution_error = None
        self.start_time = time.time()
        self.end_time = None
        self.is_running = True
        self._automation_progress.reset()

        self._model_calculator = self._current_project.model_calculator
        self._model_communicator.application_state.save_project()
        self._current_project.update_history_log()
        try:
            await self._current_project.estimator.estimate_model(
                self._current_project.latest_model,
                automation_progress=self._automation_progress,
                optimization_metric=self.checked_metric,
                output_callback=None,
            )

            self._model_communicator.application_state.save_project()
        except Exception as e:
            print(str(e))
            self.execution_error = str(e)
        finally:
            self.is_running = False
            self.end_time = time.time()
            self._reload_services()

    def on_show_results(self):
        """This method navigates the user to the result page which is the page after the execution page."""
        self._navigation_manager.to_page(self._RESULT_PAGE_INDEX)

    def on_change_correlation(self):
        self._navigation_manager.to_settings()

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

    @property
    def winning_parameters(self) -> list[str]:
        result = []

        for parameter in self._automation_progress.iteration_winners:
            name = f"{parameter.column_name}_{parameter.name}" if parameter.name is not None else parameter.column_name

            result.append(name)

        return result

    @property
    def current_iteration(self) -> int:
        return self._automation_progress.current_iteration

    @property
    def current_score(self) -> float:
        return self._automation_progress.current_score

    @property
    def checked_metric(self) -> str:
        return self._automation_progress.checked_metric

    @checked_metric.setter
    def checked_metric(self, value: str):
        self._automation_progress.checked_metric = value

    @property
    def used_cores(self) -> int:
        return self._automation_progress.used_cores

    @property
    def preprocessing_done(self) -> bool:
        return self._automation_progress.preprocessing_done

    @property
    def correlation_done(self) -> bool:
        return self._automation_progress.correlation_done

    @property
    def lasso_filter_done(self) -> bool:
        return self._automation_progress.lasso_filter_done

    @property
    def calculation_done(self) -> bool:
        return self._automation_progress.calculation_done
