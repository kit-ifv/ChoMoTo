from functools import cached_property

from src.models.data.alternative import Alternative
from src.models.data.betaparameters.interaction_effect import InteractionEffect
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class InteractionEffectsViewModel(NavigableViewModel):
    VIEW_MODEL_NAME = "Interaction Effects"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "effects"
    """The route path of the view model for the nice-gui sub-page identification."""

    _PARAM_PARAMETERS = "parameters"
    _PARAM_INTERACTION_EFFECTS: str = "interaction_effects"
    _PARAM_ALT = "alternatives"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."
    _ERROR_NOT_ALL_REFERENCES = "A reference must be selected for each category."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the crossed parameter page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._model_communicator = model_communicator
        self._current_project = model_communicator.application_state.loaded_project
        self._column_data = model_communicator.column_data
        self._beta_parameter_manager = model_communicator.beta_parameter_manager

    def update(self):
        self._reload_services()
        self._clear_cache(self._PARAM_PARAMETERS, self._PARAM_INTERACTION_EFFECTS, self._PARAM_ALT)
        self._current_project = self._model_communicator.application_state.loaded_project

    def on_create_effect(self, param1: str, param2: str, alternatives: list[str]) -> None:
        """This method creates an interaction effect based on given parameters and alternative list.

        :param param1: first parameter
        :param param2: second parameter
        :param alternatives: a list with enabled alternatives
        """
        parameter1 = self._model_object_finder.find_beta_parameter_by_name(param1)
        parameter2 = self._model_object_finder.find_beta_parameter_by_name(param2)
        if parameter1 is None or parameter2 is None:
            return

        selected_alternatives: list[Alternative] = []
        for alt_name in alternatives:
            alt_obj = self._model_object_finder.find_alternative_by_name(alt_name)
            if alt_obj is not None:
                selected_alternatives.append(alt_obj)

        all_model_alternatives = self._column_data.get_choice_column().alternatives
        allowed_alternatives = [
            alt
            for alt in all_model_alternatives
            if parameter1.is_allowed_alternative(alt) and parameter2.is_allowed_alternative(alt)
        ]

        valid_selected = [alt for alt in selected_alternatives if alt in allowed_alternatives]
        if not valid_selected:
            return

        is_fully_shared = (
            parameter1.is_shared and parameter2.is_shared and len(valid_selected) == len(allowed_alternatives)
        )

        if is_fully_shared:
            shared_effect = InteractionEffect.create(
                parameter1=parameter1, parameter2=parameter2, alternative=valid_selected[0], is_shared=True
            )
            for alt in valid_selected:
                alt.add_interaction_effect(shared_effect)
        else:
            for alt in valid_selected:
                effect = InteractionEffect.create(
                    parameter1=parameter1, parameter2=parameter2, alternative=alt, is_shared=False
                )
                alt.add_interaction_effect(effect)

        self._clear_cache(self._PARAM_INTERACTION_EFFECTS)

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._model_object_finder.update(model_communicator=self._model_communicator)
        self._column_data = self._model_communicator.column_data
        self._column_type_handler = self._model_communicator.column_type_handler
        self._beta_parameter_manager = self._model_communicator.beta_parameter_manager

    def validate_navigation(self):
        match True:
            case _ if self._current_project is not self._model_communicator.application_state.loaded_project:
                return self._ERROR_INVALID_PROJECT
            case _ if self._current_project.name is None:
                return self._ERROR_MISSING_NAME
            case _ if self._column_data is None:
                return self._ERROR_MISSING_DATA
            case _ if self._column_data.get_person_id_column() is None:
                return self._ERROR_NO_PERSON_ID
            case _ if self._column_data.get_choice_column() is None:
                return self._ERROR_NO_CHOICE
            case _ if self._column_data.get_choice_column().reference is None:
                return self._ERROR_NO_REFERENCE
            case _ if not self._column_data.all_references_selected():
                return self._ERROR_NOT_ALL_REFERENCES
            case _:
                return None

    @cached_property
    def parameters(self) -> list[str]:
        """Returns a list of parameters, the user may choose from.

        :return: A list of parameters
        """
        result = []
        single_beta_params = self._column_type_handler.beta_parameter_manager.single_beta_parameters
        excluded = set()
        choice_column = self._column_data.get_choice_column()
        if choice_column:
            excluded = {
                alt.available.column_strategy.name for alt in choice_column.alternatives if alt.available is not None
            }

        for label, param_list in single_beta_params.items():
            label_names = [f"{p.column_name}_{p.name}" if p.name else p.column_name for p in param_list]
            filtered_params = sorted([p for p in label_names if p not in excluded])
            result += filtered_params

        return result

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

    @cached_property
    def alternatives(self) -> list[str]:
        """Returns a list of alternative names.

        :return: list of alternatives
        """
        alts = self._column_data.get_choice_column().alternatives
        alternatives: list[str] = []
        for alt in alts:
            alternatives.append(alt.alias.name)

        return alternatives

    def on_delete_interaction_effect(self, effect_name: str):
        """Deleting an interaction effect.

        :param effect_name: the name of the interaction effect
        """
        effect = self._model_object_finder.find_interaction_effect(effect_name)

        if effect is not None:
            for alternative in self._column_data.get_choice_column().alternatives:
                alternative.remove_interaction_effect(effect)
            self._clear_cache(self._PARAM_INTERACTION_EFFECTS)

    def blocked_alternatives(self, param1_name: str | None, param2_name: str | None) -> list[str]:
        """Returns alternatives, that are blocked for given 2 parameters.

        :param param1_name: first parameter
        :param param2_name: second parameter
        :return: list of blocked alternatives
        """
        alternatives = self._column_data.get_choice_column().alternatives
        blocked_alternatives: list[str] = []

        for param_list in self._beta_parameter_manager.single_beta_parameters.values():
            for p in param_list:
                full_name = f"{p.column_name}_{p.name}" if p.name else p.column_name
                if full_name == param1_name or full_name == param2_name:
                    for alternative in alternatives:
                        if not p.is_allowed_alternative(alternative):
                            blocked_alternatives.append(alternative.alias.name)

        return blocked_alternatives
