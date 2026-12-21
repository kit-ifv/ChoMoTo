from abc import ABC, abstractmethod
from pathlib import Path

from nicegui import run

from src.models.data.result.model_result import ModelResult
from src.models.model_computation.calculator_config import CalculatorType, LanguageType
from src.models.model_computation.output_reader import OutputReader
from src.models.model_computation.script_builder import ScriptBuilder
from src.models.model_computation.script_runner import ScriptRunner
from src.models.project.choice_model import ChoiceModel


class ModelCalculator(ABC):
    """
    This class is the base class for the strategy pattern that is used to calculate the choice models.
    It defines the interface for the different calculation strategies.
    """

    def __init__(self, builder: ScriptBuilder, runner: ScriptRunner, reader: OutputReader) -> None:
        """
        Initializes the ModelCalculator with the necessary components to execute the calculation.
        :param builder: The script builder used to generate the script.
        :param runner: The script runner used to execute the script.
        :param reader: The output reader used to read the results.
        """
        self._builder = builder
        self._runner = runner
        self._reader = reader

    async def _execute_script(self, choice_model: ChoiceModel, output_callback=None) -> ModelResult:
        """
        This method executes the calculation for a single choice model by building the script,
        running it and reading the result.
        :param choice_model: The choice model to be calculated.
        :return: The result of the calculation.
        """
        self._builder.build_script(choice_model)
        await run.io_bound(self._runner.run_script, choice_model.name, output_callback=output_callback)
        return self._reader.read_result(choice_model.name)

    @abstractmethod
    async def execute(self, choice_model: ChoiceModel, output_callback=None) -> ModelResult:
        """
        This method executes the calculation strategy for the given choice model.
        :param choice_model: The choice model to be calculated.
        :param output_callback: Callback for the output log.
        :return: The result of the calculation.
        """
        pass

    @abstractmethod
    def get_language_type(self) -> LanguageType:
        """
        This method returns the language type of the calculator.
        :return: The language type of the calculator.
        """
        pass

    @abstractmethod
    def get_calculator_type(self) -> CalculatorType:
        """
        This method returns the type of the calculator strategy.
        :return: The type of the calculator strategy.
        """
        pass

    def get_template_path(self) -> Path:
        """
        This method returns the path to the template used by the script builder.
        :return: The path to the template.
        """
        return self._builder.template_path

    # TODO maybe there is a better way. But for now I need the single parts of the calculator
    @property
    def script_builder(self) -> ScriptBuilder:
        return self._builder

    @property
    def script_runner(self) -> ScriptRunner:
        return self._runner

    @property
    def reader(self) -> OutputReader:
        return self._reader


class ManualStrategy(ModelCalculator):
    """
    This strategy calculates the choice model manually by executing the script for the given model.
    """

    async def execute(self, choice_model: ChoiceModel, output_callback=None) -> ModelResult:
        return await self._execute_script(choice_model, output_callback=output_callback)

    def get_calculator_type(self) -> CalculatorType:
        return CalculatorType.MANUAL_STRATEGY

    def get_language_type(self) -> LanguageType:
        return self._builder.get_language_type()


class BruteForceStrategy(ModelCalculator):
    """
    This strategy calculates the choice model using a brute force approach.
    It is not yet implemented.
    """

    def execute(self, choice_model: ChoiceModel, output_callback=None) -> ModelResult:
        raise NotImplementedError

    def get_calculator_type(self) -> CalculatorType:
        return CalculatorType.BRUTEFORCE_STRATEGY

    def get_language_type(self) -> LanguageType:
        return self._builder.get_language_type()


class GreedyStrategy(ModelCalculator):
    """
    This strategy calculates the choice model using a greedy approach.
    It is not yet implemented.
    """

    def execute(self, choice_model: ChoiceModel, output_callback=None) -> ModelResult:
        raise NotImplementedError

    def get_calculator_type(self) -> CalculatorType:
        return CalculatorType.GREEDY_STRATEGY

    def get_language_type(self) -> LanguageType:
        return self._builder.get_language_type()
