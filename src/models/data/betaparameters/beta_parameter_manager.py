from __future__ import annotations

from abc import ABC, abstractmethod
from collections import defaultdict

from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.interaction_effect import InteractionEffect
from src.models.data.column.column_data import ColumnData
from src.models.data.column.strategies.influence_factors import InfluenceFactor
from src.models.data.label import Label


class BetaParameterProxy(ABC):
    """
    This class is the interface from the BetaParameterManager. It works as a proxy to ensure
    that the ViewModel doesn’t get access to business logic it should not be able to access.
    """

    @abstractmethod
    def update_parameter(self, parameter: BetaParameter, alternative: Alternative, activated: bool) -> bool:
        """
        This method is called when the user selects or deselects a beta-parameter to be
        calculated that is not grouped by a label. It adds the beta-parameter to the list of
        BetaParameter of the given alternative or removes it depending on the given boolean activated.
        :param parameter: The beta-parameter that is to be updated.
        :param alternative: The alternative the beta-parameter belongs to.
        :param activated: Whether the beta-parameter was activated before the toggle.
        :return: Whether the update was successful.
        """

    @abstractmethod
    def update_parameter_by_label(self, label: Label, alternative: Alternative, activated: bool) -> bool:
        """
        This method is called when the user selects or deselects a beta-parameter to be calculated that is grouped
        by a label. It finds the correct beta-parameter based on the given alternative and label and adds it
        to the list of BetaParameter of the given alternative or removes it depending on the given boolean activated.
        :param label: The label the beta-parameter is assigned to.
        :param alternative: The alternative the beta-parameter belongs to.
        :param activated: Whether the beta-parameter was activated before the toggle.
        :return: Whether the update was successful.
        """

    @property
    @abstractmethod
    def single_beta_parameters(self) -> dict[Label, list[BetaParameter]]:
        """
        This method returns all the single beta-parameters grouped by label.
        :return: The beta-parameters.
        """

    @single_beta_parameters.setter
    @abstractmethod
    def single_beta_parameters(self, value: dict[Label, list[BetaParameter]]) -> None:
        """
        This method sets the single beta-parameters grouped by label.
        :param value: The beta-parameters.
        :return: None
        """

    @abstractmethod
    def interaction_effects(self) -> list[InteractionEffect]:
        """
        This method returns all the interaction effects.
        :return: a list with interaction effects
        """

    def notify_label_changed(self, label: Label) -> None:
        """
        Refreshes the internal dictionary mapping after a label has been renamed.

        :param label: The label object that was modified.
        """

    def remove_label(self, label: Label) -> None:
        """
        Removes a label and migrates its parameters back to the default label.

        :param label: The label to be removed.
        """


class BetaParameterManager(BetaParameterProxy):
    """
    This class implements the BetaParameterProxy interface. It also has additional functionality to manage
    the beta-parameters.
    """

    DEFAULT_LABEL: Label = Label(name="basic_label", regex="")

    def __init__(
        self,
        column_data: ColumnData,
    ):
        """
        Creates a new BetaParameterManager instance and creates the single beta-parameters from the columns.
        :param column_data: The data containing all the columns.
        """
        self._column_data = column_data

        self._single_beta_parameters: dict[Label, list[BetaParameter]] = defaultdict(list)
        self._single_beta_parameters[self.DEFAULT_LABEL] = []
        for column in column_data.columns:
            influence_factor: InfluenceFactor = column.column_strategy.as_influence_factor()
            if influence_factor is not None:
                for beta in influence_factor.related_beta_parameter:
                    if beta is not None:  # todo sollte eigentlich nicht gebraucht werden
                        if getattr(beta, "label") is not None:
                            self._single_beta_parameters[getattr(beta, "label")].append(beta)
                        else:
                            self.single_beta_parameters[self.DEFAULT_LABEL].append(beta)

    @property
    def interaction_effects(self) -> list[InteractionEffect]:
        effects = set()
        alternatives = self._column_data.get_choice_column().alternatives
        for alt in alternatives:
            for effect in alt.interaction_effects:
                effects.add(effect)
        return list(effects)

    def update_parameter(self, parameter: BetaParameter, alternative: Alternative, activated: bool) -> bool:
        if not parameter.is_allowed_alternative(alternative):
            return False
        if activated:
            return alternative.remove_beta_parameter(parameter)
        else:
            return alternative.add_beta_parameter(parameter)

    def update_parameter_by_label(self, label: Label, alternative: Alternative, activated: bool) -> bool:
        parameters: list[BetaParameter] = self.single_beta_parameters.get(label, [])
        beta_parameter = next(
            (param for param in parameters if param.specific_alternative == alternative),
            None,
        )
        if beta_parameter is None or not beta_parameter.is_allowed_alternative(alternative):
            return False

        if activated:
            return alternative.remove_beta_parameter(beta_parameter)
        else:
            return alternative.add_beta_parameter(beta_parameter)

    def add_parameter(self, label: Label, parameter: BetaParameter) -> bool:
        """
        Adds the given beta-parameter to the list of beta-parameters according to the label. If no label is provided
        it is stored under a default label.
        :param label: The label the beta-parameter is assigned to.
        :param parameter: The beta-parameter that is to be added.
        :return: Whether the parameter was added.
        """
        parameter_list = self.single_beta_parameters.setdefault(label, list())
        if parameter in parameter_list:
            return False  # no duplicates allowed
        parameter_list.append(parameter)
        if label is not self.DEFAULT_LABEL:
            parameter.label = label
        return True

    def remove_parameter(self, parameter: BetaParameter) -> bool:
        """
        This method removes the given beta-parameter from single_beta-parameter attribute if it is stored in the
        manager.
        :param parameter: The beta-parameter that is to be removed.
        :return: True if the beta-parameter was removed. False if it wasn't stored.
        """
        for key in list(self._single_beta_parameters.keys()):
            param_list = self._single_beta_parameters.get(key, [])
            if parameter in param_list:
                param_list.remove(parameter)
                return True
        return False

    def notify_label_changed(self, label: Label) -> None:
        params: list[BetaParameter] | None = None

        for key, value in self._single_beta_parameters.items():
            if key is label:
                params = value
                break

        if params is not None:
            self._single_beta_parameters = {k: v for k, v in self._single_beta_parameters.items() if k is not label}

            self._single_beta_parameters[label] = params

            for p in params:
                p.label = label

    def remove_label(self, label: Label) -> None:
        if label.name == self.DEFAULT_LABEL.name:
            return

        params_to_move = []
        for key, value in self._single_beta_parameters.items():
            if key is label or key.name == label.name:
                params_to_move.extend(value)

        self._single_beta_parameters = {
            k: v for k, v in self._single_beta_parameters.items() if k is not label and k.name != label.name
        }

        if params_to_move:
            default_list = self._single_beta_parameters.setdefault(self.DEFAULT_LABEL, [])
            for p in params_to_move:
                p.label = self.DEFAULT_LABEL
                if p not in default_list:
                    default_list.append(p)

    @staticmethod
    def get_all_parameter_names(alternatives: set[Alternative]) -> set[str]:
        """
        This method returns a set of all beta-parameters.
        :return: A set of all beta-parameters.
        """
        parameters: set[str] = set()

        for alternative in alternatives:
            for parameter in alternative.beta_parameters:
                parameters.add(parameter.generate_name(alternative))

        return parameters

    @staticmethod
    def get_all_effect_names(alternatives: set[Alternative]) -> set[str]:
        effects: set[str] = set()

        for alternative in alternatives:
            for effect in alternative.interaction_effects:
                effects.add(effect.generate_name(alternative))

        return effects

    @property
    def single_beta_parameters(self) -> dict[Label, list[BetaParameter]]:
        return self._single_beta_parameters
