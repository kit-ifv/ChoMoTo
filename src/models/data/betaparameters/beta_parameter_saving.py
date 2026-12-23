from typing import Any

from pydantic import BaseModel

from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.interaction_effect import InteractionEffect
from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType
from src.models.data.betaparameters.characteristic import Characteristic


class BetaParameterModel(BaseModel):
    """This class is used for storing the BetaParameters."""

    type: BetaParameterType
    column_name: str
    is_shared: bool
    specific_alternative: str | None
    state: dict[str, Any]
    name: str | None

class BetaParameterMapper:
    """This class is responsible for mapping the BetaParameterModel to BetaParameter and vice versa."""

    _REGISTRY: dict[BetaParameterType, type[BetaParameter]] = {
        BetaParameterType.SINGLE: SingleBetaParameter,
        BetaParameterType.INTERACTION_EFFECT: InteractionEffect,
        BetaParameterType.CHARACTERISTIC: Characteristic,
    }

    @staticmethod
    def from_model(model: BetaParameterModel) -> BetaParameter:
        try:
            actual_model: BetaParameterModel = BetaParameterModel.model_validate(model)  # TODO check if correct
            cls = BetaParameterMapper._REGISTRY[actual_model.type]
        except KeyError:
            raise KeyError(f"Unknown beta parameter type: {model.type}")
        return cls.from_state(
            column_name=actual_model.column_name,
            is_shared=actual_model.is_shared,
            specific_alternative=actual_model.specific_alternative,
            state=actual_model.state,
            name=actual_model.name,
        )

    @staticmethod
    def interaction_from_model(model: BetaParameterModel) -> InteractionEffect:
        actual_model: BetaParameterModel = BetaParameterModel.model_validate(model)
        if actual_model.type != BetaParameterType.INTERACTION_EFFECT:
            raise ValueError(f"Expected interaction effect, got: {actual_model.type}")
        return InteractionEffect.from_state(
            column_name=actual_model.column_name,
            is_shared=actual_model.is_shared,
            specific_alternative=actual_model.specific_alternative,
            state=actual_model.state,
            name=actual_model.name,
        )

    @staticmethod
    def to_model(parameter: BetaParameter) -> BetaParameterModel:
        return BetaParameterModel(
            type=parameter.get_type(),
            column_name=parameter.column_name,
            is_shared=parameter.is_shared,
            specific_alternative=parameter.specific_alternative,
            state=parameter.get_state(),
            name=parameter.name,
        )