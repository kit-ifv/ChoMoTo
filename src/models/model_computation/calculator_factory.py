from src.models.model_computation.calculator_config import CalculatorConfig, CalculatorType, LanguageType
from src.models.model_computation.model_calculator import (
    BruteForceStrategy,
    GreedyStrategy,
    ManualStrategy,
    ModelCalculator,
)
from src.models.model_computation.output_reader import OutputReader, ROutputReader
from src.models.model_computation.script_builder import RScriptBuilder, ScriptBuilder
from src.models.model_computation.script_runner import RRunner, ScriptRunner


class CalculatorFactory:
    """This class is responsible for creating the correct calculator instances to compute the choice models."""

    _STRATEGY_REGISTRY: dict[CalculatorType, type[ModelCalculator]] = {
        CalculatorType.MANUAL_STRATEGY: ManualStrategy,
        CalculatorType.BRUTEFORCE_STRATEGY: BruteForceStrategy,
        CalculatorType.GREEDY_STRATEGY: GreedyStrategy,
    }
    _BUILDER_REGISTRY: dict[LanguageType, type[ScriptBuilder]] = {
        LanguageType.R: RScriptBuilder,
    }
    _READER_REGISTRY: dict[LanguageType, type[OutputReader]] = {
        LanguageType.R: ROutputReader,
    }
    _RUNNER_REGISTRY: dict[LanguageType, type[ScriptRunner]] = {
        LanguageType.R: RRunner,
    }

    @classmethod
    def create(cls, config: CalculatorConfig) -> ModelCalculator:
        """
        This method creates the calculator instance based on the given configuration.
        :param config: The configuration of the calculator.
        :return: The correct calculator instance.
        :raises: KeyError: If the configuration contains invalid types.
        """
        try:
            calculator = cls._STRATEGY_REGISTRY[config.calculator_type]
            builder = cls._BUILDER_REGISTRY[config.language_type]
            reader = cls._READER_REGISTRY[config.language_type]
            runner = cls._RUNNER_REGISTRY[config.language_type]
        except KeyError:
            raise KeyError(f"Invalid configuration: {config}")
        return calculator(
            builder=builder(
                models_directory=config.models_path, template_path=config.template_path
            ),  # todo needs template path
            reader=reader(models_directory=config.models_path),
            runner=runner(models_directory=config.models_path),
            # result_path=config.models_path,
        )
