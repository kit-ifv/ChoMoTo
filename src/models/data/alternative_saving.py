from typing import TYPE_CHECKING

from pydantic import BaseModel

from src.models.data.alias import Alias
from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter_saving import BetaParameterMapper, BetaParameterModel

if TYPE_CHECKING:
    from src.models.data.column.column import Column, ColumnModel


class AlternativeModel(BaseModel):
    """
    This class holds the data needed to save and recreate an Alternative
    """

    name: str
    is_reference: bool
    alias: Alias
    available: "ColumnModel | None"
    beta_parameters: list[BetaParameterModel]
    interaction_effects: list[BetaParameterModel]


class AlternativeMapper:
    """
    This class manages the conversion of an Alternative to its model and back
    """

    @staticmethod
    def from_model(model: AlternativeModel) -> Alternative:
        """
        This method recreates an alternative based on the given model
        :param model: The model storing all the information needed to recreate the alternative.
        :return: The alternative.
        """
        from src.models.data.column.column import Column
        from src.models.data.column.strategies.strategy_saving import StrategyMapper

        avail_col: "Column | None" = None
        if model.available is not None:
            from src.models.data.column.column import ColumnModel

            avail_col = Column.from_model(
                index=model.available.index,
                column_parser_type=model.available.parser_type,
                config=model.available.parser_config,
                initial_column_type=model.available.initial_type,
                strategy=model.available.strategy,
            )
        return Alternative(
            name=model.name,
            is_reference=model.is_reference,
            alias=model.alias,
            available=avail_col,
            beta_parameter={BetaParameterMapper.from_model(parameter) for parameter in model.beta_parameters},
            interaction_effects={BetaParameterMapper.from_model(effect) for effect in model.interaction_effects},
        )

    @staticmethod
    def to_model(alternative: Alternative) -> AlternativeModel:
        """
        This method creates a model based on the given alternative that stores all the information needed to later
        recreate the alternative.
        :param alternative: The alternative to create the model.
        :return: The model.
        """
        try:
            from src.models.data.column.column import ColumnModel

            AlternativeModel.model_rebuild()
        except Exception:
            pass  # already build
        avail_col: "ColumnModel | None" = None
        if alternative.available is not None:
            avail_col = alternative.available.to_model()
        return AlternativeModel(
            name=alternative.name,
            is_reference=alternative.is_reference,
            alias=alternative.alias,
            available=avail_col,
            beta_parameters=[BetaParameterMapper.to_model(parameter) for parameter in alternative.beta_parameters],
            interaction_effects=[BetaParameterMapper.to_model(effect) for effect in alternative.interaction_effects],
        )
