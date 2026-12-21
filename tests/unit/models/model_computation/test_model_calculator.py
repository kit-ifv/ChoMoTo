import asyncio
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.models.model_computation.calculator_config import CalculatorType, LanguageType
from src.models.model_computation.model_calculator import BruteForceStrategy, GreedyStrategy, ManualStrategy
from src.models.model_computation.output_reader import OutputReader
from src.models.model_computation.script_builder import ScriptBuilder
from src.models.model_computation.script_runner import ScriptRunner
from src.models.project.choice_model import ChoiceModel


@pytest.fixture
def mock_builder():
    builder = Mock(spec=ScriptBuilder)
    builder.get_language_type.return_value = LanguageType.R
    builder.template_path = Path("path/to/template")
    return builder


@pytest.fixture
def mock_runner():
    return Mock(spec=ScriptRunner)


@pytest.fixture
def mock_reader():
    return Mock(spec=OutputReader)


@pytest.fixture
def choice_model():
    model = Mock(spec=ChoiceModel)
    model.name = "TestModel"
    return model


# --- ManualStrategy Tests ---


def test_manual_strategy_execute(mock_builder, mock_runner, mock_reader, choice_model):
    strategy = ManualStrategy(mock_builder, mock_runner, mock_reader)

    expected_result = Mock(name="FinalModelResult")

    mock_reader.read_result.return_value = expected_result

    mock_runner.run_script.return_value = None

    result = asyncio.run(strategy.execute(choice_model))

    assert result == expected_result

    mock_builder.build_script.assert_called_once_with(choice_model)

    mock_runner.run_script.assert_called_once()
    args, kwargs = mock_runner.run_script.call_args
    assert args[0] == choice_model.name

    mock_reader.read_result.assert_called_once_with(choice_model.name)


def test_manual_strategy_get_calculator_type(mock_builder, mock_runner, mock_reader):
    strategy = ManualStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_calculator_type() == CalculatorType.MANUAL_STRATEGY


def test_manual_strategy_get_language_type(mock_builder, mock_runner, mock_reader):
    strategy = ManualStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_language_type() == LanguageType.R
    mock_builder.get_language_type.assert_called_once()


def test_manual_strategy_get_template_path(mock_builder, mock_runner, mock_reader):
    strategy = ManualStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_template_path() == Path("path/to/template")


# --- BruteForceStrategy Tests ---


def test_bruteforce_strategy_get_calculator_type(mock_builder, mock_runner, mock_reader):
    strategy = BruteForceStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_calculator_type() == CalculatorType.BRUTEFORCE_STRATEGY


def test_bruteforce_strategy_get_language_type(mock_builder, mock_runner, mock_reader):
    strategy = BruteForceStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_language_type() == LanguageType.R
    mock_builder.get_language_type.assert_called_once()


# --- GreedyStrategy Tests ---


def test_greedy_strategy_get_calculator_type(mock_builder, mock_runner, mock_reader):
    strategy = GreedyStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_calculator_type() == CalculatorType.GREEDY_STRATEGY


def test_greedy_strategy_get_language_type(mock_builder, mock_runner, mock_reader):
    strategy = GreedyStrategy(mock_builder, mock_runner, mock_reader)
    assert strategy.get_language_type() == LanguageType.R
    mock_builder.get_language_type.assert_called_once()
