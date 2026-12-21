from enum import Enum
from pathlib import Path

from pydantic import BaseModel


class CalculatorType(Enum):
    """
    This enum contains the strategy used to calculate one or multiple choice models.
    Future implementations of other calculation strategies should be added here.
    """

    MANUAL_STRATEGY = "Manual Strategy"
    BRUTEFORCE_STRATEGY = "Bruteforce Strategy"
    GREEDY_STRATEGY = "Greedy Strategy"
    MODEL_OPTIMIZER = "Model Optimizer"


class LanguageType(Enum):
    """
    This enum contains the script languages for the script and with that also
    for the reader and builder. Future implementations of other languages can be added here.
    """

    R = "R"


class ScriptConfig(BaseModel):
    """This enum contains the programming language in which the script is written."""

    language: LanguageType


class CalculatorConfig(BaseModel):
    calculator_type: CalculatorType = CalculatorType.MODEL_OPTIMIZER
    language_type: LanguageType = LanguageType.R
    models_path: Path
    template_path: Path
