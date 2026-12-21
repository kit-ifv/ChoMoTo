from functools import cached_property

from src.models.configuration.settings import Settings
from src.models.data.alias import Alias
from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.column_type import ColumnType
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class AlternativesViewModel(NavigableViewModel):
    """View model for the alternatives page.

    Handles all user actions and business logic associated with
    the alternatives view.
    """

    VIEW_MODEL_NAME = "Alternatives"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "alternatives"
    """The route path of the view model for the nice-gui sub-page identification."""

    _PROP_COLUMN_HEADERS = "column_headers"
    _PROP_ALTERNATIVES = "alternatives"
    _PROP_ALIASES = "aliases"
    _PROP_ALT_TO_ALIAS = "alternative_to_alias"
    _PROP_ALT_TO_AVAIL_COLUMN = "alternative_to_avail_column"
    _PROP_ALT_TO_COLUMNS = "alternative_to_columns"
    _PROP_AVAIL_COLUMNS = "availability_columns"
    _PROP_AVAIL_ALIASES = "available_aliases"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the alternatives page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._column_data = model_communicator.column_data
        self._current_project = self._model_communicator.application_state.loaded_project
        self._automatic_column_assigner = model_communicator.automatic_column_assigner
        self._column_assigner = model_communicator.column_assigner
        self._assigned_columns: list[str] = []

    def update(self):
        self._reload_services()
        self._current_project = self._model_communicator.application_state.loaded_project
        self._clear_cache(
            self._PROP_COLUMN_HEADERS,
            self._PROP_ALTERNATIVES,
            self._PROP_ALIASES,
            self._PROP_ALT_TO_ALIAS,
            self._PROP_ALT_TO_AVAIL_COLUMN,
            self._PROP_ALT_TO_COLUMNS,
            self._PROP_AVAIL_COLUMNS,
            self._PROP_AVAIL_ALIASES,
        )

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._model_object_finder.update(model_communicator=self._model_communicator)
        self._column_data = self._model_communicator.column_data
        self._automatic_column_assigner = self._model_communicator.automatic_column_assigner
        self._column_assigner = self._model_communicator.column_assigner

    def on_set_alias(self, alternative: str, alias: str):
        """
        Handles the assignment of an alias to a specific alternative.

        :param alternative: The alternative object that the alias should be assigned to.
        :param alias: The alias string to be assigned to the alternative.
        """
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)
        alias_object = self._model_object_finder.find_alias_by_name(name=alias)
        if alternative_object is not None:
            if alias == "None" or alias_object is None:
                alternative_object.alias = Alias(name=alternative_object.name)
            else:
                alternative_object.alias = alias_object
        self._clear_cache(
            self._PROP_ALT_TO_ALIAS, self._PROP_ALIASES, self._PROP_AVAIL_ALIASES, self._PROP_ALT_TO_COLUMNS
        )

    def on_set_availability_column(self, alternative: str, availability: str):
        """
        Handles the assignment of an availability column to the alternative.

        :param alternative: The alternative that the availability column should be assigned to.
        :param availability: The name of the assigned availability column.
        """
        avail_column = self._model_object_finder.find_column_by_name(name=availability)
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)

        if alternative_object is not None:
            if availability == "None":
                alternative_object.available = None
            elif avail_column is not None:
                alternative_object.available = avail_column
            self._clear_cache(self._PROP_ALT_TO_AVAIL_COLUMN, self._PROP_AVAIL_COLUMNS, self._PROP_COLUMN_HEADERS)

    def on_set_reference(self, alternative: str):
        """
        Sets the specified alternative as the reference alternative for the page.

        :param alternative: The alternative object chosen to be the reference.
        """
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)
        if alternative_object is not None:
            # cleanup all the parameters which are illegal in the future
            # characteristics, not shared Parameters:
            # get all characteristics:
            manager = self._model_communicator.beta_parameter_manager
            possible_parameter = manager.single_beta_parameters[BetaParameterManager.DEFAULT_LABEL]
            for parameter in possible_parameter:
                if parameter.as_characteristic() is not None:
                    # Characteristic are never allowed
                    manager.update_parameter(alternative=alternative_object, parameter=parameter, activated=True)
                    continue
                if not parameter.is_shared:
                    # Normal Parameters are just not allowed if they are not shared
                    manager.update_parameter(alternative=alternative_object, parameter=parameter, activated=True)

            # set the new reference
            self._column_data.get_choice_column().reference = alternative_object

    def on_assign_column(self, alternative: str, column_id: int):
        """
        Handles the assignment of a generic column to the alternative.

        :param alternative: The alternative to which the column should be assigned.
        :param column_id: The ID of the column being assigned.
        """
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)
        column = self._model_object_finder.find_column_by_id(column_id=column_id)
        if alternative_object is not None and column is not None:
            influence_factor = column.column_strategy.as_influence_factor()
            if influence_factor is not None:
                self._column_assigner.assign_specific_influences(
                    influence_factor=influence_factor, alternative=alternative_object
                )
                self._clear_cache(self._PROP_COLUMN_HEADERS, self._PROP_ALT_TO_COLUMNS)

    def on_remove_assignment(self, alternative_name: str, column_name: str):
        """
        Handles the removal of a specific column from the alternative.

        :param alternative_name: The alternative to from which the column should be removed.
        :param column_name: The name of the column being removed.
        """

        column = self._model_object_finder.find_column_by_name(name=column_name)
        if column is not None:
            influence_factor = column.column_strategy.as_influence_factor()
            if influence_factor is not None:
                self._column_assigner.withdraw_specific_influences(influence_factor=influence_factor)
                self._clear_cache(self._PROP_COLUMN_HEADERS, self._PROP_ALT_TO_COLUMNS)

    def on_set_avail_regex(self, regex: str):
        """
        Updates the availability regex for the model.

        :param regex: The new regular expression string to be applied.
        """
        self._automatic_column_assigner.assign_avail(regex=regex)

    def on_set_alternative_regex(self, alternative: str, regex: str):
        """
        Sets the regular expression for automatic assignment to a specific alternative.

        :param alternative: The alternative to which the regex should be applied.
        :param regex: The regular expression pattern to be used for assignment.
        """
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)
        if alternative_object is not None:
            self._automatic_column_assigner.assign_specific_influences(regex=regex, alternative=alternative_object)

    @cached_property
    def column_headers(self) -> dict[str, int]:
        """
        Mapping of influence factor names to their respective column indices.

        :return: A dictionary where keys are column names and values are their indices.
        """
        column_headers = {}
        all_columns = self._column_data.get_influence_factors()
        columns = []
        for column in all_columns:
            influence_factor = column.column_strategy.as_influence_factor()
            is_specific = False
            if influence_factor is not None:
                if influence_factor.specific_alternative is not None:
                    is_specific = True
                # for parameter in influence_factor.related_beta_parameter: TODO I don't see why this didn't work
                #   if parameter.specific_alternative is not None:
                #      is_specific = True
                #     break
            if not is_specific:
                columns.append(column)

        choice_column = self._column_data.get_choice_column()
        if choice_column is not None:
            for alternative in choice_column.alternatives:
                if alternative.available in columns:
                    columns.remove(alternative.available)

        for column in columns:
            column_headers[column.column_strategy.name] = column.index
        return column_headers

    @cached_property
    def availability_columns(self) -> dict[str, int]:
        """
        Returns the mapping of column names to indices for potential availability columns.

        This property filters out columns that are already assigned as availability
        columns to existing alternatives.

        :return: A dictionary where keys are column names and values are their indices.
        """
        availability_columns = {}
        all_columns = self._column_data.get_influence_factors()
        columns = []
        for column in all_columns:
            if column.column_strategy.type == ColumnType.BINARY:
                columns.append(column)

        choice_column = self._column_data.get_choice_column()
        if choice_column is not None:
            for alternative in choice_column.alternatives:
                if alternative.available in columns:
                    columns.remove(alternative.available)

        for column in columns:
            availability_columns[column.column_strategy.name] = column.index
        availability_columns["None"] = -1
        return availability_columns

    @cached_property
    def alternatives(self) -> list[str]:
        """
        The names of all available alternatives in the current model.

        :return: A list containing the string names of the alternatives.
        """
        alternatives = []
        for alternative in self._column_data.get_choice_column().alternatives:
            alternatives.append(alternative.name)
        alternatives.sort()
        return alternatives

    @cached_property
    def aliases(self) -> list[str]:
        """
        The names of all available aliases in the current model.

        :return: A list containing the string names of the alternatives.
        """
        settings_aliases = {alias.name for alias in Settings.get_instance().aliases}

        used_aliases = {alternative.alias.name for alternative in self._column_data.get_choice_column().alternatives}

        available = settings_aliases - used_aliases
        return sorted(available) + ["None"]

    @cached_property
    def available_aliases(self) -> dict[str, list[str]]:
        """
        The available aliases for each alternative.

        :return: a dictionary where keys are alternative's names and values are their available aliases.
        """
        available_aliases = {}

        settings_aliases = {alias.name for alias in Settings.get_instance().aliases}

        used_aliases = {alternative.alias.name for alternative in self._column_data.get_choice_column().alternatives}

        available = settings_aliases - used_aliases

        for alternative in self._column_data.get_choice_column().alternatives:
            to_add = []
            if alternative.alias.name != alternative.name:
                to_add = [alternative.alias.name]
            available_aliases[alternative.name] = sorted(available) + to_add + ["None"]

        return available_aliases

    @cached_property
    def alternative_to_alias(self) -> dict[str, str]:
        """
        Mapping of alternative names to their alias's names.

        :return: A dictionary, where keys are alternative names and values are their alias's names.
        """
        alternative_to_alias = {}
        if self._column_data.get_choice_column() is not None:
            for alternative in self._column_data.get_choice_column().alternatives:
                if alternative.alias.name != alternative.name:
                    print(alternative.alias.name)
                    alternative_to_alias[alternative.name] = alternative.alias.name
        return alternative_to_alias

    @cached_property
    def alternative_to_avail_column(self) -> dict[str, tuple[str, int]]:
        """
        Maps alternatives to their assigned availability columns.

        :return: A dictionary where keys are alternative's names and values are tuples
            containing availability column as (column name, column index).
        """
        alternative_to_avail_column = {}
        for alternative in self._column_data.get_choice_column().alternatives:
            if alternative.available is not None:
                alternative_to_avail_column[alternative.name] = (
                    alternative.available.column_strategy.name,
                    alternative.available.index,
                )
        return alternative_to_avail_column

    @cached_property
    def alternative_to_columns(self) -> dict[str, list[str]]:
        """
        Mapping of alternatives to their assigned columns.

        :return: A dictionary where keys are alternative's names and values are lists of their assigned columns.
        """
        alternative_to_columns: dict[str, list[str]] = {}

        for alternative in self._column_data.get_choice_column().alternatives:
            for column in self._column_assigner.get_alternative_columns(alternative=alternative):
                if alternative.alias.name not in alternative_to_columns:
                    alternative_to_columns[alternative.alias.name] = [column.column_strategy.name]
                else:
                    alternative_to_columns[alternative.alias.name].append(column.column_strategy.name)

        return alternative_to_columns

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
        return None

    @property
    def avail_regex(self) -> str:
        """
        Returns the availability regex of the application.

        :return: availability regex as string.
        """
        return Settings.get_instance().availability_regex

    @property
    def reference_alternative(self) -> str | None:
        """
        Returns the reference alternative of the choice column.

        :return: the reference alternative of the choice column if already chosen, and None otherwise.
        """
        if self._column_data.get_choice_column().reference is not None:
            return self._column_data.get_choice_column().reference.name
        else:
            return None
