from functools import cached_property

from src.models.data.column.column_type import ColumnType
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class DatatypeViewModel(NavigableViewModel):
    """This class represents a view model for the datatype page.

    Public Attributes:
    columns_to_column_type
    """

    VIEW_MODEL_NAME = "Datatypes"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "datatypes"
    """The route path of the view model for the nice-gui sub-page identification."""

    NUMBER_ROWS_SHOWN_IN_THE_MATRIX = 10
    """The number of rows that should be shown on the datatype page."""

    _PROP_NUMERIC_RANGE = "columns_to_numeric_range"
    _PROP_COLUMN_TYPE = "columns_to_column_type"
    _PROP_MATRIX = "matrix"
    _PROP_COLUMN_ID = "columns_to_column_ids"
    _PROP_COLUMN_TO_CONVERSIONS = "columns_to_possible_conversions"

    _NOT_NUMERICAL_RANGE = "0 - 0"
    _NUMERICAL_RANGE_TEMPLATE = "{minimum} - {maximum}"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the datatype page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._column_data = model_communicator.column_data
        self._column_type_handler = model_communicator.column_type_handler
        self._automatic_column_assigner = model_communicator.automatic_column_assigner
        self._current_project = self._model_communicator.application_state.loaded_project

    def update(self):
        self._reload_services()
        self._current_project = self._model_communicator.application_state.loaded_project
        self._clear_cache(
            self._PROP_MATRIX,
            self._PROP_COLUMN_TYPE,
            self._PROP_NUMERIC_RANGE,
            self._PROP_COLUMN_ID,
            self._PROP_COLUMN_TO_CONVERSIONS,
        )
        # AUTOMATIC CHOICE COLUMN ASSIGNATION
        # if self._column_data.get_choice_column() is None:
        #    self._column_type_handler.convert_type(
        #        self._automatic_column_assigner.find_choice_suggestion(),
        #        ColumnType.CHOICE
        #    )

    def _reload_services(self):
        self._column_data = self._model_communicator.column_data
        self._column_type_handler = self._model_communicator.column_type_handler
        self._model_object_finder.update(self._model_communicator)

    def validate_navigation(self):
        if self._current_project is not self._model_communicator.application_state.loaded_project:
            return self._ERROR_INVALID_PROJECT
        if self._current_project.name is None:
            return self._ERROR_MISSING_NAME
        if self._column_data is None:
            return self._ERROR_MISSING_DATA
        return None

    def on_change_datatype(self, column_id: int, new_datatype: str) -> bool:
        """
        This method handles the event of changing the datatype of a column.

        :param column_id: the column id of the column to be changed.
        :param new_datatype: the new datatype of the column.
        """
        column = self._model_object_finder.find_column_by_id(column_id=column_id)
        datatype = ColumnType.get_column_type_by_name(name=new_datatype)
        if column is None or datatype is None:
            return False
        if self._column_type_handler.convert_type(column=column, target_type=datatype):
            to_clear = [self._PROP_COLUMN_TYPE, self._PROP_COLUMN_TO_CONVERSIONS]
            if datatype == ColumnType.NUMERIC:
                to_clear.append(self._PROP_NUMERIC_RANGE)
            self._clear_cache(*to_clear)
            return True
        return False

    def on_change_ignored(self, column_id: int, is_ignored: bool):
        if not is_ignored:
            self.on_change_datatype(column_id=column_id, new_datatype=ColumnType.IGNORED.value)
            return
        if not self.on_change_datatype(column_id=column_id, new_datatype=ColumnType.CATEGORICAL.value):
            self.on_change_datatype(column_id=column_id, new_datatype=ColumnType.NUMERIC.value)

    @cached_property
    def columns_to_column_type(self) -> dict[str, str]:
        """
        Maps columns to their types.

        :return: A dictionary with column's names as key and their type as value.
        """
        columns_to_column_type = {}
        for column in self._column_data.columns:
            columns_to_column_type[column.column_strategy.name] = column.column_strategy.type.value
        return columns_to_column_type

    @cached_property
    def columns_to_possible_conversions(self) -> dict[str, list[str]]:
        """
        Maps columns to their possible conversions.

        :return: A dictionary with column's names as key and list of possible conversion types as value.
        """
        columns_to_possible_conversions = {}
        for column in self._column_data.columns:
            types: list[str] = []
            if column.column_strategy.type == ColumnType.CHOICE:
                types.append(ColumnType.CHOICE.value)
            if column.column_strategy.type == ColumnType.PERSON_ID:
                types.append(ColumnType.PERSON_ID.value)
            for column_type in self._column_type_handler.get_possible_conversions(column):
                if column_type != ColumnType.IGNORED and column_type != ColumnType.AVAILABILITY:
                    types.append(str(column_type.value))
            columns_to_possible_conversions[column.column_strategy.name] = types
        return columns_to_possible_conversions

    @cached_property
    def columns_to_column_ids(self) -> dict[str, int]:
        """
        Maps columns to their ids.

        :return: A dictionary with column's names as key and their id as value.
        """
        columns_to_column_ids = {}
        for column in self._column_data.columns:
            columns_to_column_ids[column.column_strategy.name] = column.index
        return columns_to_column_ids

    @cached_property
    def matrix(self) -> dict[str, list[str]]:
        """
        Returns a matrix with the columns from the model.

        :return: A dictionary with column's names as key and their entries as values.
        """
        column_matrix = {}
        for column in self._column_data.columns:
            column_matrix[column.column_strategy.name] = column.load_values(amount=self.NUMBER_ROWS_SHOWN_IN_THE_MATRIX)
        return column_matrix

    @cached_property
    def columns_to_numeric_range(self) -> dict[str, str]:
        """
        Maps columns to their numeric range. Only numeric columns have range.

        :return: a dictionary with column's names as key and their numeric range as value.
        """
        columns_to_numeric_range = {}
        for column in self._column_data.columns:
            numeric_influence_factor = column.column_strategy.as_numeric()
            if numeric_influence_factor is not None:
                columns_to_numeric_range[column.column_strategy.name] = self._NUMERICAL_RANGE_TEMPLATE.format(
                    minimum=numeric_influence_factor.min_value, maximum=numeric_influence_factor.max_value
                )
            else:
                columns_to_numeric_range[column.column_strategy.name] = self._NOT_NUMERICAL_RANGE
        return columns_to_numeric_range
