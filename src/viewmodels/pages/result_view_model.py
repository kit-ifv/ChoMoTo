from functools import cached_property
from typing import Any

from src.viewmodels.graph_editor import GraphMapper
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager
from src.viewmodels.results.categories import ESTIMATES
from src.viewmodels.results.color_service import ResultColorService
from src.viewmodels.results.diagnostics import Diagnostics
from src.viewmodels.results.metric_series import MetricSeries, build_metric_series
from src.viewmodels.results.model_comparison import ModelComparison
from src.viewmodels.results.navigation_validator import ResultNavigationValidator
from src.viewmodels.results.nest_graph import NestGraphLayout, build_nest_graph_layout
from src.viewmodels.results.result_collection import ResultCollection
from src.viewmodels.results.table_builder import ResultTableBuilder


class ResultViewModel(NavigableViewModel):
    """This class represents a view model for the results page.

    It holds the user's selection and exposes the data for the view as cached properties.
    A cached value is only cleared if something it depends on changes, or on page load.

    Public Attributes:
        selected_category (str): The category shown in the comparison table.
        selected_parameter_type (str): The result type shown in the comparison table.
        selected_view_mode (str): "Comparison" or "Single Model".
        selected_model (str): The model shown in the single model view.
    """

    VIEW_MODEL_NAME = "Results"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "results"
    """The route path of the view model for the nice-gui sub-page identification."""

    _INFLUENCE_FACTOR_PAGE_INDEX = 7

    _COMPARISON_MODE = "Comparison"
    _SINGLE_MODEL_MODE = "Single Model"

    # Cached properties, grouped by what invalidates them.
    _PROPS_ON_CATEGORY_CHANGE = ("parameter_types", "parameter_names", "estimates_rows")
    _PROPS_ON_PARAMETER_TYPE_CHANGE = ("estimates_rows",)
    _PROPS_ON_MODEL_CHANGE = ("diagnostics", "single_model_tables", "nest_graph")
    _PROPS_ON_VIEW_MODE_CHANGE = _PROPS_ON_MODEL_CHANGE + ("estimates_headers", "estimates_rows")
    _PROPS_ON_PAGE_LOAD = ("results", "metric_series") + _PROPS_ON_CATEGORY_CHANGE + _PROPS_ON_VIEW_MODE_CHANGE

    def __init__(
        self,
        *,
        navigation_manager: NavigationManager,
        model_communicator: ModelCommunicator,
        color_service: ResultColorService | None = None,
    ):
        """
        Initializes the view model of the results page.

        :param navigation_manager: The manager responsible for navigation between pages.
        :param model_communicator: The communicator used to access required column services.
        :param color_service: Provides the colors of result values.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._current_project = model_communicator.application_state.loaded_project
        self._column_data = model_communicator.column_data

        self._color_service = color_service or ResultColorService()
        self._table_builder = ResultTableBuilder(self._color_service)
        self._validator = ResultNavigationValidator()
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._graph_mapper = GraphMapper(self._model_object_finder)

        self.view_modes = [self._COMPARISON_MODE, self._SINGLE_MODEL_MODE]
        self.selected_view_mode = self._COMPARISON_MODE
        self.selected_category = ""
        self.selected_parameter_type = ""
        self.selected_model = ""

        self.update()

    # ----- Lifecycle -----

    def update(self):
        """Reloads the services and drops all cached data."""
        self._reload_services()
        self._clear_cache(*self._PROPS_ON_PAGE_LOAD)
        self._sync_selection()

    def validate_navigation(self):
        return self._validator.validate(
            self._current_project,
            self._model_communicator.application_state.loaded_project,
            self._column_data,
        )

    # ----- Cached data for the view -----

    @cached_property
    def results(self) -> ResultCollection:
        project = self._model_communicator.application_state.loaded_project
        return ResultCollection(project.choice_models if project else [])

    @property
    def model_results_data(self) -> dict:
        return self.results.data

    @property
    def model_comparisons(self) -> list[ModelComparison]:
        return self.results.comparisons

    @property
    def available_models(self) -> list[str]:
        return self.results.model_names

    @property
    def categories(self) -> list[str]:
        return self.results.categories

    @property
    def display_model_comparisons(self) -> list[ModelComparison]:
        if self._is_single_model_mode:
            return [m for m in self.model_comparisons if m.name == self.selected_model]
        return self.model_comparisons

    @cached_property
    def metric_series(self) -> list[MetricSeries]:
        """AIC, BIC and absolute LL across all estimated models."""
        return build_metric_series(self.model_comparisons)

    @cached_property
    def parameter_types(self) -> list[str]:
        return self.results.parameter_types(self.selected_category)

    @cached_property
    def parameter_names(self) -> list[str]:
        return self.results.parameter_names(self.selected_category)

    @cached_property
    def estimates_headers(self) -> list[str]:
        if self._is_single_model_mode:
            return []
        return ["Parameter", *self.model_results_data]

    @cached_property
    def estimates_rows(self) -> list[dict[str, Any]]:
        if self._is_single_model_mode:
            return []
        return self._table_builder.comparison_rows(
            self.model_results_data, self.parameter_names, self.selected_category, self.selected_parameter_type
        )

    @cached_property
    def single_model_tables(self) -> list[dict[str, Any]]:
        if not self._is_single_model_mode:
            return []
        model = self._find_selected_model()
        if not model or not model.model_result:
            return []
        return self._table_builder.single_model_tables(model.model_result)

    @cached_property
    def nest_graph(self) -> NestGraphLayout | None:
        """The nest structure of the selected model (single model view), or None if it has none."""
        if not self._is_single_model_mode:
            return None
        model = self._find_selected_model()
        structure = getattr(model, "nest_structure", None) if model else None
        if structure is None:
            return None
        nodes, edges = self._graph_mapper.from_model(structure.nest_graph)
        return build_nest_graph_layout(list(nodes.values()), list(edges.values()), structure.nest_type.value)

    @cached_property
    def diagnostics(self) -> Diagnostics:
        project = self._model_communicator.application_state.loaded_project
        if not project:
            return Diagnostics()
        if self._is_single_model_mode and self.selected_model:
            return Diagnostics.from_model(self._find_selected_model())
        return Diagnostics.from_model(project.latest_model)

    @property
    def relative_convergence(self) -> str:
        return self.diagnostics.relative_convergence

    @property
    def aic(self) -> str:
        return self.diagnostics.aic

    @property
    def bic(self) -> str:
        return self.diagnostics.bic

    @property
    def time_taken(self) -> str:
        return self.diagnostics.time_taken

    @property
    def times_available(self) -> dict[str, float]:
        return self.diagnostics.times_available

    def get_color_for_value(self, title: str, value: float) -> str:
        return self._color_service.get_color(title, value)

    # ----- User actions -----

    def on_view_mode_change(self, new_mode: str):
        self.selected_view_mode = new_mode
        self._clear_cache(*self._PROPS_ON_VIEW_MODE_CHANGE)

    def on_selected_model_change(self, new_model: str):
        self.selected_model = new_model
        self._clear_cache(*self._PROPS_ON_MODEL_CHANGE)

    def on_category_change(self, new_cat: str):
        self.selected_category = new_cat
        self._clear_cache(*self._PROPS_ON_CATEGORY_CHANGE)
        self._sync_parameter_type()

    def on_parameter_type_change(self, new_type: str):
        """Handles the change of the selected parameter type from the UI."""
        self.selected_parameter_type = new_type
        self._clear_cache(*self._PROPS_ON_PARAMETER_TYPE_CHANGE)

    def on_edit_colors_clicked(self):
        """Prepares settings and navigates to the settings page to edit colors for the selected parameter type."""
        if not self.selected_parameter_type:
            return

        self._color_service.ensure_scale_exists(self.selected_parameter_type)

        # Update the selected result in SettingsViewModel before navigating
        if self._navigation_manager.settings_vm:
            self._navigation_manager.settings_vm.selected_result = self.selected_parameter_type

        self._navigation_manager.to_settings()

    def on_undo(self, model_name: str):
        goal_model_number = self._version_of(model_name)
        current_model_number = self._version_of(self._current_project.latest_model.name)
        self._current_project.undo(times=current_model_number - goal_model_number)
        self.update()

    def new_iteration(self):
        """Creates a new choice model iteration."""
        self._current_project.create_choice_model_iteration()
        self._navigation_manager.to_page(self._INFLUENCE_FACTOR_PAGE_INDEX)
        self._reload_services()

    # ----- Internal helpers -----

    @property
    def _is_single_model_mode(self) -> bool:
        return self.selected_view_mode == self._SINGLE_MODEL_MODE

    @staticmethod
    def _version_of(model_name: str) -> int:
        return int(model_name.rpartition("_V")[-1])

    def _find_selected_model(self):
        """Returns the selected model, or the latest one in the list if it does not exist."""
        project = self._model_communicator.application_state.loaded_project
        if not project or not project.choice_models:
            return None
        return next((m for m in project.choice_models if m.name == self.selected_model), project.choice_models[-1])

    def _sync_selection(self):
        """Makes sure that the selected values still exist in the data."""
        if self.selected_model not in self.available_models and self.available_models:
            self.selected_model = self.available_models[-1]
        if self.selected_category not in self.categories and self.categories:
            self.selected_category = self.categories[0]
        self._sync_parameter_type()

    def _sync_parameter_type(self):
        if self.selected_parameter_type in self.parameter_types:
            return
        if self.selected_category == ESTIMATES and "Estimate" in self.parameter_types:
            self.selected_parameter_type = "Estimate"
        else:
            self.selected_parameter_type = next(iter(self.parameter_types), "")

    def _reload_services(self):
        project = self._model_communicator.application_state.loaded_project
        self._current_project = project
        self._column_data = self._model_communicator.column_data
        if project and project.latest_model:
            column_services = project.latest_model.column_services
            self._model_communicator.reload(column_service=column_services)
            self._model_object_finder.update(model_communicator=self._model_communicator)
            self._column_data = column_services.column_data
