from functools import cached_property

from src.models.data.column.column_type import ColumnType
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class ReferenceViewModel(NavigableViewModel):
    """This class represents a view model for the data load page.

    Public Attributes:
        columns (list[list[str]]): The list of columns that will be displayed to the user.
        column_ids: (list[int]): The list with survey column IDs of the column_headers.
    """

    VIEW_MODEL_NAME = "References"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "references"
    """The route path of the view model for the nice-gui sub-page identification."""

    _PROP_COLUMNS_TO_IDS = "columns_to_ids"
    _PROP_COLUMNS_TO_CATEGORIES = "columns_to_categories"
    _PROP_COLUMNS_TO_REFERENCES = "columns_to_references"
    _PROP_COLUMNS_TO_UNIQUE_REFERENCES = "columns_to_unique_references"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the reference page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._column_type_handler = model_communicator.column_type_handler
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._column_data = model_communicator.column_data
        self._current_project = self._model_communicator.application_state.loaded_project

    def update(self):
        self._reload_services()
        self._clear_cache(
            self._PROP_COLUMNS_TO_IDS,
            self._PROP_COLUMNS_TO_CATEGORIES,
            self._PROP_COLUMNS_TO_REFERENCES,
            self._PROP_COLUMNS_TO_UNIQUE_REFERENCES,
        )
        self._current_project = self._model_communicator.application_state.loaded_project

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._model_object_finder.update(model_communicator=self._model_communicator)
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
        return None

    def on_set_reference(self, column_id: int, reference: str):
        """This method handles the event of assigning a reference characteristic for a categorical influence factor.

        :param column_id: the column id of the categorical influence factor.
        :param reference: the reference characteristic to be assigned.
        """
        column = self._model_object_finder.find_column_by_id(column_id=column_id)
        if column is not None:
            categorical_influence_factor = column.column_strategy.as_categorical()
            if categorical_influence_factor is not None:
                reference_object = self._model_object_finder.find_characteristic_by_name(
                    categorical_influence_factor=categorical_influence_factor, name=reference
                )
                if reference_object is not None:
                    for alternative in self._column_data.get_choice_column().alternatives:
                        self._model_communicator.beta_parameter_manager.update_parameter(
                            alternative=alternative, parameter=reference_object, activated=True
                        )
                    categorical_influence_factor.reference = reference_object
                    self._clear_cache(self._PROP_COLUMNS_TO_REFERENCES)

    def on_easy_select(self):
        """Selects the most frequently occurring category as the reference for every categorical column."""
        for col_name, categories in self.columns_to_categories.items():
            count_dict = self._column_data.get_values_count(self.columns_to_ids[col_name])

            valid_counts = {k: v for k, v in count_dict.items() if not (k.startswith("-") and k[1:].isdigit())}
            best_col: str | None = max(valid_counts, key=lambda k: valid_counts[k], default=None)

            if best_col is None:
                continue

            categorical_influence_factor = None
            col_id = self.columns_to_ids.get(col_name)

            if col_id is not None:
                column = self._model_object_finder.find_column_by_id(column_id=col_id)

                if column is not None:
                    categorical_influence_factor = column.column_strategy.as_categorical()

            if categorical_influence_factor is not None:
                reference_object = self._model_object_finder.find_characteristic_by_name(
                    categorical_influence_factor=categorical_influence_factor,
                    name=best_col,
                )

                if reference_object is not None:
                    for alternative in self._column_data.get_choice_column().alternatives:
                        self._model_communicator.beta_parameter_manager.update_parameter(
                            alternative=alternative,
                            parameter=reference_object,
                            activated=True,
                        )

                    categorical_influence_factor.reference = reference_object

        self._clear_cache(self._PROP_COLUMNS_TO_REFERENCES)

    def on_ignore_factor(self, column_id: int):
        column = self._model_object_finder.find_column_by_id(column_id=column_id)
        if column is None:
            return
        if self._column_type_handler.convert_type(column=column, target_type=ColumnType.IGNORED):
            self._clear_cache(
                self._PROP_COLUMNS_TO_IDS,
                self._PROP_COLUMNS_TO_CATEGORIES,
                self._PROP_COLUMNS_TO_REFERENCES,
                self._PROP_COLUMNS_TO_UNIQUE_REFERENCES,
            )

    @cached_property
    def columns_to_ids(self) -> dict[str, int]:
        """
        Maps columns to their ids.

        :return: A dictionary with column's names as keys and their ids as values.
        """
        columns_to_ids: dict[str, int] = {}
        for column in self._column_data.columns:
            columns_to_ids[column.column_strategy.name] = column.index
        return columns_to_ids

    @cached_property
    def columns_to_categories(self) -> dict[str, list[str]]:
        """
        Maps categorical columns to their categories.

        :return: A dictionary with categorical column's names as keys and a list of their categories as values.
        """
        columns_to_categories: dict[str, list[str]] = {}
        for column in self._column_data.columns:
            categorical_influence_factor = column.column_strategy.as_categorical()
            if categorical_influence_factor is not None:
                columns_to_categories[categorical_influence_factor.name] = []
                for characteristic in categorical_influence_factor.related_beta_parameter:
                    columns_to_categories[categorical_influence_factor.name].append(characteristic.name)
                columns_to_categories[categorical_influence_factor.name].sort()
        return columns_to_categories

    @cached_property
    def columns_to_references(self) -> dict[str, str]:
        """
        Maps categorical columns to their reference values.

        :return: A dictionary with categorical column's names as keys and their reference values as values.
        """
        columns_to_references: dict[str, str] = {}
        for column in self._column_data.columns:
            categorical_influence_factor = column.column_strategy.as_categorical()
            if categorical_influence_factor is not None and categorical_influence_factor.reference is not None:
                columns_to_references[column.column_strategy.name] = categorical_influence_factor.reference.name
        return columns_to_references
