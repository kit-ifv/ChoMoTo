from collections import defaultdict
from functools import cached_property

from src.models.automation.transformation_type import TransformationType
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class InfluenceFactorViewModel(NavigableViewModel):
    """This class represents a view model for the influence factor page.

    Public Attributes:
    columns (list[list[str]]): The part of the survey data matrix, that should be displayed to the user.
    column_ids (list[int]): The list containing the objective order of the columns based on the survey data order.
    alternatives (list[str]): List of all alternatives of the model.
    influence_factors (list[str]): List of all influence factors of the model.
    """

    VIEW_MODEL_NAME = "Influence Factors"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "influence_factors"
    """The route path of the view model for the nice-gui sub-page identification."""

    FACTOR_ENABLED_CODE = 1
    """The code meaning that the beta-parameter is chosen."""

    FACTOR_DISABLED_CODE = 0
    """The code meaning that the beta-parameter isn't chosen."""

    FACTOR_BLOCKED_CODE = -1
    """The code meaning that the beta-parameter can't be chosen."""

    _PROP_PARAMETERS = "parameters"
    _PROP_ALTERNATIVES = "alternatives"
    _PROP_ALTERNATIVE_PARAM_TO_CHECK = "alternative_parameter_to_checkbox"
    _PROP_PARAMETER_IS_SHARED = "parameter_is_shared"
    _PROP_ALTERNATIVE_LABEL_TO_CHECK = "alternative_label_to_checkbox"
    _PROP_CHOSEN_PARAM = "chosen_parameters"

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."
    _ERROR_NOT_ALL_REFERENCES = "A reference must be selected for each category."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the influence factor page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._current_project = model_communicator.application_state.loaded_project
        self._column_data = model_communicator.column_data
        self._column_type_handler = model_communicator.column_type_handler
        self._beta_parameter_proxy = model_communicator.column_service.beta_parameter_proxy

    def on_set_influence_factor(self, alternative: str, parameter: str, check: bool):
        """This method handles the event of understanding check-boxes for influence factors.

        :param parameter: parameter-part of the beta-parameter that will be checked
        :param alternative: alternative-part of the beta-parameter that will be checked.
        :param check: says, if the checkbox has been marked or unchecked.
        """
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)
        parameter_object = self._model_object_finder.find_beta_parameter_by_name(name=parameter)
        if alternative_object is None or parameter_object is None:
            return
        if self._beta_parameter_proxy.update_parameter(
            parameter=parameter_object, alternative=alternative_object, activated=not check
        ):
            self._clear_cache(
                self._PROP_ALTERNATIVE_PARAM_TO_CHECK,
                self._PROP_ALTERNATIVE_LABEL_TO_CHECK,
                self._PROP_CHOSEN_PARAM,
            )

    def on_set_influence_factor_by_alternative_label(self, alternative: str, label: str, check: bool):
        alternative_object = self._model_object_finder.find_alternative_by_name(name=alternative)
        manager = self._column_type_handler.beta_parameter_manager

        if alternative_object is None or not manager:
            return

        single_params = getattr(manager, "single_beta_parameters", {})
        parameters_in_label = []
        for l_obj, p_list in single_params.items():
            l_name = l_obj.name if hasattr(l_obj, "name") else str(l_obj)
            if l_name == label:
                parameters_in_label = p_list
                break

        updated = False
        for parameter_object in parameters_in_label:
            if self._beta_parameter_proxy.update_parameter(
                parameter=parameter_object, alternative=alternative_object, activated=not check
            ):
                updated = True

        if updated:
            self._clear_cache(self._PROP_ALTERNATIVE_PARAM_TO_CHECK, self._PROP_CHOSEN_PARAM)
            if hasattr(self, self._PROP_ALTERNATIVE_LABEL_TO_CHECK):
                self._clear_cache(self._PROP_ALTERNATIVE_LABEL_TO_CHECK)

    def on_set_all_influence_factors(self):
        all_actual_params = [p for sublist in self.parameters.values() for p in sublist]

        items_to_check = [
            (alt, param)
            for alt in self.alternatives
            for param in all_actual_params
            if self.alternative_parameter_to_checkbox.get((alt, param)) != self.FACTOR_BLOCKED_CODE
        ]
        self._toggle_influence_factors(items_to_check)

    def on_set_all_parameter_influence_factors(self, parameter: str):
        items_to_check = [
            (alt, parameter)
            for alt in self.alternatives
            if self.alternative_parameter_to_checkbox.get((alt, parameter)) != self.FACTOR_BLOCKED_CODE
        ]
        self._toggle_influence_factors(items_to_check)

    def _toggle_influence_factors(self, items):
        if not items:
            return

        all_checked = all(self.alternative_parameter_to_checkbox[key] for key in items)

        target_state = not all_checked

        for alt, param in items:
            self.on_set_influence_factor(alternative=alt, parameter=param, check=target_state)

    def on_set_all_label_influence_factors(self, label: str):
        items_to_check = [
            (alt, label)
            for alt in self.alternatives
            if self.alternative_label_to_checkbox.get((alt, label)) != self.FACTOR_BLOCKED_CODE
        ]
        self._toggle_label_influence_factors(items_to_check)

    def _toggle_label_influence_factors(self, items):
        if not items:
            return

        all_enabled = all(self.alternative_label_to_checkbox[key] == self.FACTOR_ENABLED_CODE for key in items)

        target_state = not all_enabled

        for alt, label in items:
            self.on_set_influence_factor_by_alternative_label(alternative=alt, label=label, check=target_state)

    def update(self):
        self._reload_services()
        self._clear_cache(
            self._PROP_PARAMETERS,
            self._PROP_ALTERNATIVES,
            self._PROP_ALTERNATIVE_PARAM_TO_CHECK,
            self._PROP_PARAMETER_IS_SHARED,
            self._PROP_ALTERNATIVE_LABEL_TO_CHECK,
            self._PROP_CHOSEN_PARAM,
        )
        self._current_project = self._model_communicator.application_state.loaded_project

    def _reload_services(self):
        current_column_services = self._model_communicator.application_state.loaded_project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._model_object_finder.update(model_communicator=self._model_communicator)
        self._column_data = self._model_communicator.column_data
        self._column_type_handler = self._model_communicator.column_type_handler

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

    def on_set_parameter_type(self, parameter: str, is_shared: bool):
        """This method handles the event of setting a beta-parameter type to shared or not shared.

        :param parameter: beta parameter name.
        :param is_shared: says, if the beta parameter should be shared or not shared.
        """
        parameter_object = self._model_object_finder.find_beta_parameter_by_name(name=parameter)
        if parameter_object is not None:
            parameter_object.is_shared = is_shared
            self._clear_cache(
                self._PROP_PARAMETER_IS_SHARED,
                self._PROP_ALTERNATIVE_LABEL_TO_CHECK,
                self._PROP_ALTERNATIVE_PARAM_TO_CHECK,
                self._PROP_CHOSEN_PARAM,
            )

    def on_set_label_type(self, label: str, is_shared: bool):
        manager = self._column_type_handler.beta_parameter_manager
        if not manager:
            return

        updated = False
        for label_obj, parameters in manager.single_beta_parameters.items():
            current_label_name = label_obj.name if hasattr(label_obj, "name") else str(label_obj)
            if current_label_name == label:
                for parameter_object in parameters:
                    parameter_object.is_shared = is_shared
                    updated = True
                break

        if updated:
            self._clear_cache(self._PROP_PARAMETER_IS_SHARED)

    @cached_property
    def alternative_parameter_to_checkbox(self) -> dict[tuple[str, str], int]:
        """
        Maps (alternative_name, full_parameter_name) to their respective state codes.
        """
        mapping: dict[tuple[str, str], int] = {}
        choice_col = self._column_data.get_choice_column()
        manager = self._column_type_handler.beta_parameter_manager

        if not choice_col:
            return mapping

        for alternative in choice_col.alternatives:
            alt_name = alternative.alias.name

            for param_list in manager.single_beta_parameters.values():
                for p in param_list:
                    full_name = f"{p.column_name}_{p.name}" if p.name else p.column_name

                    state = (
                        self.FACTOR_DISABLED_CODE if p.is_allowed_alternative(alternative) else self.FACTOR_BLOCKED_CODE
                    )

                    mapping[(alt_name, full_name)] = state

            for ep in alternative.beta_parameters:
                ep_full_name = f"{ep.column_name}_{ep.name}" if ep.name else ep.column_name
                key = (alt_name, ep_full_name)

                if mapping.get(key) == self.FACTOR_DISABLED_CODE:
                    mapping[key] = self.FACTOR_ENABLED_CODE

        return mapping

    @cached_property
    def alternative_label_to_checkbox(self) -> dict[tuple[str, str], int]:
        param_mapping = self.alternative_parameter_to_checkbox
        label_states_aggregator = defaultdict(list)

        choice_col = self._column_data.get_choice_column()
        manager = self._column_type_handler.beta_parameter_manager

        if not choice_col or not manager:
            return {}

        for label_obj, param_list in manager.single_beta_parameters.items():
            label_name = label_obj.name if hasattr(label_obj, "name") else str(label_obj)
            for p in param_list:
                full_param_name = f"{p.column_name}_{p.name}" if p.name else p.column_name

                for alternative in choice_col.alternatives:
                    alt_name = alternative.alias.name
                    state = param_mapping.get((alt_name, full_param_name))

                    if state is not None:
                        label_states_aggregator[(alt_name, label_name)].append(state)

        label_mapping = {}
        for (alt_name, label_name_str), states in label_states_aggregator.items():
            if not states:
                continue

            if any(s == self.FACTOR_DISABLED_CODE for s in states):
                final_state = self.FACTOR_DISABLED_CODE
            elif all(s == self.FACTOR_BLOCKED_CODE for s in states):
                final_state = self.FACTOR_BLOCKED_CODE
            else:
                final_state = self.FACTOR_ENABLED_CODE

            label_mapping[(alt_name, label_name_str)] = final_state

        return label_mapping

    @cached_property
    def alternatives(self) -> list[str]:
        """
        Returns a list of alternative's names.

        :return: A list with the names of the alternatives.
        """
        alternatives: list[str] = []
        for alternative in self._column_data.get_choice_column().alternatives:
            alternatives.append(alternative.alias.name)
        alternatives.sort()
        return alternatives

    @cached_property
    def parameters(self) -> dict[str, list[str]]:
        """
        Maps labels to their parameters.
        """
        result = {}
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
            result[label.name] = filtered_params

        return result

    @cached_property
    def parameter_is_shared(self) -> dict[str, bool]:
        """
        Maps the full parameter name (including optional suffix) to its shared status.
        """
        is_shared_map: dict[str, bool] = {}
        manager = self._column_type_handler.beta_parameter_manager

        for param_list in manager.single_beta_parameters.values():
            for p in param_list:
                full_name = f"{p.column_name}_{p.name}" if p.name else p.column_name
                is_shared_map[full_name] = p.is_shared

        return is_shared_map

    @cached_property
    def chosen_parameters(self) -> list[dict]:
        enabled: dict[str, list[str]] = {}
        for (alt, name), state in self.alternative_parameter_to_checkbox.items():
            if state == self.FACTOR_ENABLED_CODE:
                enabled.setdefault(name, []).append(alt)

        rows = []
        for name, alts in sorted(enabled.items()):
            p = self._model_object_finder.find_beta_parameter_by_name(name=name)
            if p is None:
                continue
            rows.append({
                "name": name,
                "alternatives": sorted(alts),
                "transformable": not p.name,
                "transformation": p.transformation_type.name,
            })
        return rows

    def on_set_transformation(self, parameter: str, transformation: str) -> str | None:
        """Returns an error message, or None on success."""
        p = self._model_object_finder.find_beta_parameter_by_name(name=parameter)
        if p is None:
            return f"Parameter '{parameter}' not found."
        if p.name and transformation != "LINEAR":
            return "Categorical parameters can't be transformed."
        # TODO: for LOG/BOXCOX, reject columns with negative values or -99 codes

        targets = [p]
        for alternative in self._column_data.get_choice_column().alternatives:
            for ep in alternative.beta_parameters:
                if ep.column_name == p.column_name and ep.name == p.name:
                    print(alternative.alias.name, ep.column_name, "same object:", ep is p)
                    targets.append(ep)

        for target in targets:
            target.set_transformation(TransformationType[transformation])

        self._clear_cache(self._PROP_CHOSEN_PARAM)
        return None