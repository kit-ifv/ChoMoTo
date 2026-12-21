from __future__ import annotations

from enum import Enum


class BetaParameterType(Enum):
    """Stores the possible beta parameter types"""

    SINGLE = "Single"
    INTERACTION_EFFECT = "interaction_effect"
    CHARACTERISTIC = "characteristic"

    @classmethod
    def get_type_from_name(cls, name: str) -> BetaParameterType | None:
        """
        This method returns the appropriate BetaParameterType based on the given name.
        :param name: The name of the BetaParameterType.
        :return: The actual BetaParameterType based on the name.
        """
        for parameter_type in BetaParameterType:
            if parameter_type.value == name:
                return parameter_type
        return None
