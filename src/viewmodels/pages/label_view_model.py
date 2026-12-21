from functools import cached_property

from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager
from src.views.Notifier import Notifier


class LabelViewModel(NavigableViewModel):
    """This class represents a view model for the data load page.

    Public Attributes:
    label_to_regex (dict[str, str]): the label assignment to regex.
    alternative_to_assigned_column (dict[str, list[str]]): the alternative and it's assigned influence factors.
    """

    VIEW_MODEL_NAME = "Labels"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "label"
    """The route path of the view model for the nice-gui sub-page identification."""

    _PROP_LABEL_TO_REGEX = "label_to_regex"
    _PROP_ALT_TO_COLUMN = "alternative_to_assigned_column"
    _PROP_LABEL_COLUMN = "label_to_assigned_column"
    _LABEL_NAME_TAG = "name"
    _LABEL_REGEX_TAG = "regex"
    _BLANK_LABEL_NAME = "Label "
    _BLANK_LABEL_INDEX = 1
    _BLANK_LABEL_REGEX = ""
    _DEFAULT_LABEL_NAME = "basic_label"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."
    _ERROR_ONE_ALTERNATIVE = "Only one instance of each alternative per label is allowed."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the label page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._column_assigner = model_communicator.column_assigner
        self._column_data = model_communicator.column_data
        self._current_project = self._model_communicator.application_state.loaded_project

    def update(self):
        self._reload_services()
        self._clear_cache(self._PROP_LABEL_TO_REGEX, self._PROP_ALT_TO_COLUMN, self._PROP_LABEL_COLUMN)
        self._current_project = self._model_communicator.application_state.loaded_project

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._model_object_finder.update(model_communicator=self._model_communicator)
        self._column_data = self._model_communicator.column_data
        self._column_assigner = self._model_communicator.column_assigner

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

    def on_add_label(self):
        """This method handles an event of adding a new, blank label to the model."""
        label_index = self._BLANK_LABEL_INDEX
        for dictionary in self.label_to_regex:
            if dictionary[self._LABEL_NAME_TAG] == self._BLANK_LABEL_NAME + str(label_index):
                label_index += 1

        label_name = self._BLANK_LABEL_NAME + str(label_index)
        while not self._column_assigner.add_label(name=label_name):
            label_name = label_name.replace(str(label_index), str(label_index + 1))
            label_index += 1

        self._clear_cache(self._PROP_LABEL_TO_REGEX)

    def on_set_label_regex(self, label: str, regex: str):
        """
        This method handles an event of setting a new regex for an existing label.

        :param label: The label, which regex will be changed.
        :param regex: The new regex of the label.
        """
        label_object = self._model_object_finder.find_label_by_name(name=label)
        if label_object is not None:
            label_object.regex = regex
            for dictionary in self.label_to_regex:
                if dictionary[self._LABEL_NAME_TAG] == label:
                    dictionary[self._LABEL_REGEX_TAG] = regex
            self._clear_cache(self._PROP_LABEL_TO_REGEX)

    def on_set_label_name(self, label: str, new_name: str):
        """
        This method handles an event of setting a new label name of an existing label.

        :param label: The label, which name will be changed.
        :param new_name: The new name of the label.
        """
        if not new_name or not new_name.strip():
            return

        label_object = self._model_object_finder.find_label_by_name(name=label)
        if label_object is not None:
            label_object.name = new_name
            self._model_communicator.column_service.beta_parameter_proxy.notify_label_changed(label_object)

            self._clear_cache(self._PROP_LABEL_TO_REGEX, self._PROP_LABEL_COLUMN)

    def on_remove_label(self, label: str):
        """
        This method handles an event of removing a label from the model.

        :param label: The label to be removed.
        """
        label_object = self._model_object_finder.find_label_by_name(name=label)
        if label_object:
            self._model_communicator.column_service.beta_parameter_proxy.remove_label(label_object)

            if self._column_assigner.remove_label(name=label):
                self._clear_cache(self._PROP_LABEL_TO_REGEX, self._PROP_LABEL_COLUMN)

    def on_assign_field(self, label: str, column_id: int) -> bool:
        """
        This method handles an event of assigning an influence factor to the existing label.

        :param label: The label, which the influence factor will be assigned to.
        :param column_id: The column id of the influence factor to be assigned.
        """
        label_object = self._model_object_finder.find_label_by_name(name=label)
        column = self._model_object_finder.find_column_by_id(column_id=column_id)
        if label_object is not None and column is not None:
            influence_factor = column.column_strategy.as_influence_factor()
            if influence_factor is not None and self._column_assigner.assign_to_label(
                label=label_object, influence_factor=influence_factor
            ):
                self._clear_cache(self._PROP_LABEL_COLUMN, self._PROP_ALT_TO_COLUMN)
                return True
            else:
                Notifier.error("Each label can contain every alternative only once.")
                return False
        return False

    def on_remove_assignment(self, column_name: str):
        """
        Handles the removal of a specific column from its assigned label.

        :param column_name: The name of the column to be unassigned.
        """
        column = self._model_object_finder.find_column_by_name(name=column_name)
        if column is not None:
            influence_factor = column.column_strategy.as_influence_factor()
            if influence_factor is not None:
                self._column_assigner.assign_to_label(influence_factor=influence_factor)

                self._clear_cache(self._PROP_LABEL_COLUMN, self._PROP_ALT_TO_COLUMN)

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
    def label_to_regex(self) -> list[dict[str, str]]:
        """
        Returns a formatted list of labels with their regexes.

        :return: A list with dictionaries, where every dictionary contains two values "name" and "regex" as keys
        and label's name and regex as value
        """
        label_to_regex: list[dict[str, str]] = []
        for label in list(self._column_assigner.labels):
            if label.name != self._DEFAULT_LABEL_NAME:
                label_to_regex.append({self._LABEL_NAME_TAG: label.name, self._LABEL_REGEX_TAG: label.regex})
        return label_to_regex

    @cached_property
    def alternative_to_assigned_column(self) -> dict[str, list[str]]:
        """
        Maps alternatives to their assigned columns.

        :return: A dictionary with alternative's name as key and a list of assigned columns as value.
        """
        alternative_to_columns: dict[str, list[str]] = {}
        for alternative in self._column_data.get_choice_column().alternatives:
            for column in self._column_assigner.get_alternative_columns(alternative=alternative):
                if alternative.alias.name not in alternative_to_columns:
                    alternative_to_columns[alternative.alias.name] = [column.column_strategy.name]
                else:
                    alternative_to_columns[alternative.alias.name].append(column.column_strategy.name)
        return alternative_to_columns

    @cached_property
    def label_to_assigned_column(self) -> dict[str, list[str]]:
        """
        Maps labels to their assigned columns.

        :return: A dictionary with label's name as key and a list of assigned columns as value.
        """
        label_to_assigned_column: dict[str, list[str]] = {}
        for column in self._column_data.columns:
            influence_factor = column.column_strategy.as_influence_factor()
            if influence_factor is not None:
                label = influence_factor.label
                if label is not None and label.name is not self._DEFAULT_LABEL_NAME:
                    if label.name in label_to_assigned_column.keys():
                        label_to_assigned_column[label.name].append(column.column_strategy.name)
                    else:
                        label_to_assigned_column[label.name] = [column.column_strategy.name]
        return label_to_assigned_column
