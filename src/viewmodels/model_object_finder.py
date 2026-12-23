from src.models.configuration.settings import Settings
from src.models.data.alias import Alias
from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.interaction_effect import InteractionEffect
from src.models.data.column.column import Column
from src.models.data.column.strategies.influence_factors import CategoricalInfluenceFactor
from src.models.data.label import Label
from src.viewmodels.model_communicator import ModelCommunicator


class ModelObjectFinder:
    """This class is used to find and return data objects from the model, based on their id or name"""

    def __init__(self, model_communicator: ModelCommunicator):
        self._column_data = model_communicator.column_data
        self._column_assigner = model_communicator.column_assigner
        self._column_type_handler = model_communicator.column_type_handler

    def update(self, model_communicator: ModelCommunicator):
        self._column_data = model_communicator.column_data
        self._column_assigner = model_communicator.column_assigner
        self._column_type_handler = model_communicator.column_type_handler

    def find_column_by_id(self, column_id: int) -> Column | None:
        for column in self._column_data.columns:
            if column.index == column_id:
                return column
        return None

    def find_column_by_name(self, name: str) -> Column | None:
        for column in self._column_data.columns:
            if column.column_strategy.name == name:
                return column
        return None

    def find_label_by_name(self, name: str) -> Label | None:
        labels = self._column_assigner.labels
        for label in labels:
            if label.name is name:
                return label
        return None

    @staticmethod
    def find_alias_by_name(name: str) -> Alias | None:
        aliases = Settings.get_instance().aliases
        for alias in aliases:
            if alias.name == name:
                return alias
        return None

    def find_alternative_by_name(self, name: str) -> Alternative | None:
        alternatives = self._column_data.get_choice_column().alternatives
        for alternative in alternatives:
            if alternative.name == name or alternative.alias.name == name:
                return alternative
        return None

    def find_beta_parameter_by_name(self, name: str) -> BetaParameter | None:
        """
        Finds a BetaParameter by its full name (column_name + optional _name suffix).
        """
        manager = self._column_type_handler.beta_parameter_manager
        for param_list in manager.single_beta_parameters.values():
            for entry in param_list:
                full_entry_name = f"{entry.column_name}_{entry.name}" if entry.name else entry.column_name

                if full_entry_name == name:
                    return entry
        return None

    @staticmethod
    def find_characteristic_by_name(
        categorical_influence_factor: CategoricalInfluenceFactor, name: str
    ) -> BetaParameter | None:
        for characteristic in categorical_influence_factor.related_beta_parameter:
            if characteristic.name == name:
                return characteristic
        return None

    def find_interaction_effect(self, effect_name: str) -> InteractionEffect | None:
        for alternative in self._column_data.get_choice_column().alternatives:
            for effect in alternative.interaction_effects:
                if effect.generate_name(alternative) == effect_name:
                    return effect
        return None
