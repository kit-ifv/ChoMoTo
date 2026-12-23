from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.models.data.betaparameters.interaction_effect import InteractionEffect

from src.models.data.alias import Alias
from src.models.data.betaparameters.beta_parameter import BetaParameter

if TYPE_CHECKING:
    from src.models.data.column.column import Column


class Alternative:
    """This class represents an alternative from the ChoiceColumn.

    :var name (str): The name of the alternative.
    :var is_reference (bool): Whether the alternative is the reference alternative.
    :var alias (Alias): The alias of the alternative, which can be set manually.
    :var available (Column): The Availability column assigned to the alternative
    :var beta_parameter (set[BetaParameter]): The set of beta parameters which should be estimated for this alternative.
    """

    def __init__(
        self,
        name: str,
        is_reference: bool = False,
        alias: Alias | None = None,
        available: Column | None = None,
        beta_parameter: set[BetaParameter] | None = None,
        interaction_effects: set[InteractionEffect] | None = None
    ):
        self._name = name
        self.is_reference = is_reference
        if alias is not None:
            self.alias = alias
        else:
            self.alias = Alias(name=name)
        self.available = available
        self._beta_parameter: set[BetaParameter] = beta_parameter if beta_parameter is not None else set()
        self._interaction_effects: set[InteractionEffect] = set(interaction_effects or ())

    @property
    def name(self) -> str:
        return self._name

    def add_beta_parameter(self, parameter: BetaParameter) -> bool:
        """This method adds a beta parameter to the alternative's set of beta parameters.

        :param parameter: The beta parameter to be added.
        :return: True if the parameter was added, False if it was already in the set.
        """
        if parameter in self._beta_parameter:
            return False
        self._beta_parameter.add(parameter)
        return True

    def remove_beta_parameter(self, parameter: BetaParameter) -> bool:
        """This method removes a beta parameter from the alternative's set of beta parameters.

        :param parameter: The beta parameter to be removed.
        :return: True if the parameter was removed, False if it was not in the set.
        """
        if parameter not in self._beta_parameter:
            return False
        self._beta_parameter.remove(parameter)
        return True

    def add_interaction_effect(self, effect: InteractionEffect) -> bool:
        """This method adds an interaction effect to the alternative's set of interaction effects.

        :param effect: The interaction effect to be added.
        :return: True if the interaction effect was added, False if it was already in the set.
        """
        if effect in self._interaction_effects:
            return False
        self._interaction_effects.add(effect)
        return True

    def remove_interaction_effect(self, effect: InteractionEffect) -> bool:
        """This method removes an interaction effect from the alternative's set of interaction effects.

        :param effect: The interaction effect to be removed.
        :return: True if the interaction effect was removed, False if it was not in the set.
        """
        if effect not in self._interaction_effects:
            return False
        self._interaction_effects.remove(effect)
        return True

    @property
    def interaction_effects(self) -> set[InteractionEffect]:
        """This method returns the set of interaction effects which should be estimated for this alternative."""
        return set(self._interaction_effects)

    @property
    def beta_parameters(self) -> set[BetaParameter]:
        """This method returns the set of beta parameters which should be estimated for this alternative."""
        return set(self._beta_parameter)

    @beta_parameters.setter
    def beta_parameters(self, beta_parameters: set[BetaParameter]):
        self._beta_parameter = beta_parameters

    def __eq__(self, other) -> bool:
        return isinstance(other, Alternative) and self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)
