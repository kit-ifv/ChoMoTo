from functools import cached_property

from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.model_computation.script_builder import RScriptBuilder
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class OverviewViewModel(NavigableViewModel):
    """This class represents a view model for the data load page.

    Public Attributes:
        beta_parameters (list[str]): The list of the beta parameters of the model.
    """

    VIEW_MODEL_NAME = "Verification"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "overview"
    """The route path of the view model for the nice-gui sub-page identification."""

    _PROP_LABEL_TO_PARAMETER = "label_to_beta_parameters"
    _PROP_BETA_PARAMETER = "beta_parameter"
    _PROP_INTERACTION_EFFECTS = "interaction_effects"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."
    _ERROR_NOT_ALL_REFERENCES = "A reference must be selected for each category."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the overview page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._column_data = model_communicator.column_data
        self._column_type_handler = model_communicator.column_type_handler
        self._beta_parameter_manager = model_communicator.beta_parameter_manager
        self._current_project = model_communicator.application_state.loaded_project

    def update(self):
        self._reload_services()
        self._current_project = self._model_communicator.application_state.loaded_project
        self._clear_cache(self._PROP_LABEL_TO_PARAMETER, self._PROP_BETA_PARAMETER, self._PROP_INTERACTION_EFFECTS)

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._column_data = current_column_services.column_data
        self._column_type_handler = self._model_communicator.column_type_handler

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

    @cached_property
    def label_to_beta_parameters(self) -> dict[str, list[str]]:
        """
        Maps labels to their beta parameters.

        :return: A dictionary with label's name as key and list of beta parameters as values.
        """
        label_to_beta_parameters: dict[str, list[str]] = {}
        single_beta_parameter = self._column_type_handler.beta_parameter_manager.single_beta_parameters

        valid_label_names = {label_name.name for label_name in self._model_communicator.column_assigner.labels}

        for label in single_beta_parameter:
            if label.name in valid_label_names:
                parameters = [p.column_name for p in single_beta_parameter[label]]
                label_to_beta_parameters[label.name] = parameters
        return label_to_beta_parameters

    @cached_property
    def beta_parameter(self) -> list[str]:
        """
        Returns a list of beta parameters, including Box-Cox lambdas.

        :return: A list with beta parameter names.
        """
        if self._column_data.get_choice_column() is None:
            return []

        alternatives = self._column_data.get_choice_column().alternatives
        names = list(BetaParameterManager.get_all_parameter_names(alternatives))

        lambdas = {
            p.transformation_parameter
            for alternative in alternatives
            for p in alternative.beta_parameters
            if p.transformation_parameter
        }

        return names + sorted(lambdas)

    @property
    def utility_functions(self) -> dict[str, str]:
        utility_functions: dict[str, str] = {}

        if self._column_data.get_choice_column() is None:
            return utility_functions

        alternatives = self._column_data.get_choice_column().alternatives
        for alternative in alternatives:
            formula = f'V[["{alternative.alias.name}"]] = ' + RScriptBuilder.generate_formula(alternative)
            utility_functions[alternative.alias.name] = formula

        return utility_functions

    @cached_property
    def interaction_effects(self) -> list[str]:
        """Returns already created interaction effects.
        :return: list of interaction effects
        """
        interaction_effects: list[str] = []
        seen_effects: set[int] = set()

        for alt in self._column_data.get_choice_column().alternatives:
            for effect in alt.interaction_effects:
                if id(effect) in seen_effects:
                    continue
                seen_effects.add(id(effect))
                interaction_effects.append(effect.generate_name(alt))

        return interaction_effects
