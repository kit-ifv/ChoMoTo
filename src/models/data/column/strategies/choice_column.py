from __future__ import annotations

from typing import Any

from src.models.data.alternative import Alternative
from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy


class ChoiceColumn(ColumnStrategy):
    """
    Implements the strategy for handling the choice column.

    This column must be unique within the survey data.
    :param alternatives: a set of alternatives, representing the alternatives from the column in the survey data.
    :param name: the name of the column
    """

    def __init__(self, name: str, alternatives: set[Alternative]):
        super().__init__(name)
        self._alternatives: set[Alternative] = alternatives
        self._reference: Alternative | None = None

    @classmethod
    def create(cls, name: str, unique_values: set[str]) -> ChoiceColumn:
        """
        Creates a new choice column.
        :param name: The name of the column
        :param unique_values: The set of unique values representing the alternatives.
        :return: The new choice column
        """
        alternatives: set[Alternative] = {Alternative(name=unique_value) for unique_value in unique_values}
        return cls(name=name, alternatives=alternatives)

    @classmethod
    def load(cls, name: str, alternatives: set[Alternative]) -> ChoiceColumn:
        """
        Loads The choice column from saving.
        :param name: The name of the column
        :param alternatives: The alternatives to load
        :return: The choice column
        """
        return cls(name=name, alternatives=alternatives)

    @property
    def alternatives(self) -> set[Alternative]:
        """A set of unique values of type Alternative."""
        return self._alternatives

    @property
    def reference(self) -> Alternative | None:
        """The current reference alternative."""
        return self._reference

    @reference.setter
    def reference(self, new_reference: Alternative):
        """
        Sets the reference alternative of the choice column.

        This setter has a side effect: It sets the attribute `is_reference` of the
        old reference alternative to False and to True for the new alternative.
        """
        if new_reference not in self._alternatives:
            return

        if self._reference:
            self._reference.is_reference = False

        self._reference = new_reference
        new_reference.is_reference = True

    @property
    def type(self) -> ColumnType:
        return ColumnType.CHOICE

    def as_choice(self) -> ChoiceColumn:
        return self

    def get_state(self) -> dict[str, Any]:
        alternative_models: list[AlternativeModel] = []
        for alternative in self._alternatives:
            alternative_models.append(AlternativeMapper.to_model(alternative))
        if self.reference is not None:
            return {
                "alternatives": alternative_models,
                "reference": AlternativeMapper.to_model(self.reference),
            }
        return {"alternatives": alternative_models, "reference": None}

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> ChoiceColumn:
        from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
        from src.models.data.column.column import ColumnModel  # This import is necessary for the model_rebuild

        AlternativeModel.model_rebuild()  # Rebuild the model due to import order

        alternatives: set[Alternative] = {
            AlternativeMapper.from_model(AlternativeModel.model_validate(alternative))
            for alternative in state["alternatives"]
        }
        col: ChoiceColumn = ChoiceColumn.load(name=name, alternatives=alternatives)
        if state["reference"] is not None:
            model: AlternativeModel = AlternativeModel.model_validate(state["reference"])
            col.reference = AlternativeMapper.from_model(model)
        return col
