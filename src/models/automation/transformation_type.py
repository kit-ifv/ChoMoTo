from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional


@dataclass(frozen=True)
class TransformationConfig:
    alias_func: Callable[[str], str]
    formula_func: Callable[[str, str], str]
    requires_params: bool = False
    param_func: Optional[Callable[[str], str]] = None
    default_value: Optional[float] = None
    extract_base_func: Optional[Callable[[str], str]] = None
    in_likelihood: bool = False


class TransformationType(Enum):
    LINEAR = TransformationConfig(
        alias_func=lambda col: col,
        formula_func=lambda col, p_name: f"database${col}",
        requires_params=False,
        extract_base_func=lambda alias: alias,
    )

    LOG = TransformationConfig(
        alias_func=lambda col: f"ln_{col}_plus1",
        formula_func=lambda col, p_name: f"log(database${col} + 1)",
        requires_params=False,
        extract_base_func=lambda alias: alias[3:-6] if alias.startswith("ln_") and alias.endswith("_plus1") else alias,
    )

    BOXCOX = TransformationConfig(
        alias_func=lambda col: f"boxcox_{col}",
        formula_func=lambda col, p_name: (
            f"(if (abs({p_name}) < 1e-6) log({col} + 1) " f"else (({col} + 1) ^ {p_name} - 1) / {p_name})"
        ),
        requires_params=True,
        param_func=lambda col: f"lambda_boxcox_{col}",
        default_value=1,
        extract_base_func=lambda alias: alias[7:] if alias.startswith("boxcox_") else alias,
        in_likelihood=True,
    )

    def __init__(self, config: TransformationConfig):
        self._config = config

    @property
    def in_likelihood(self) -> bool:
        return self._config.in_likelihood

    @property
    def alias_func(self) -> Callable[[str], str]:
        return self._config.alias_func

    @property
    def formula_func(self) -> Callable[[str, str], str]:
        return self._config.formula_func

    @property
    def requires_params(self) -> bool:
        return self._config.requires_params

    @property
    def param_func(self) -> Optional[Callable[[str], str]]:
        return self._config.param_func

    @property
    def default_value(self) -> Optional[float]:
        return self._config.default_value

    @property
    def extract_base_func(self) -> Callable[[str], str]:
        return self._config.extract_base_func
