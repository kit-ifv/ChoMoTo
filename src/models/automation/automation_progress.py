from dataclasses import dataclass, field
from math import inf
from typing import Callable

from src.models.data.betaparameters.beta_parameter import BetaParameter


@dataclass
class AutomationProgress:
    preprocessing_done: bool = False
    correlation_done: bool = False
    lasso_filter_done: bool = False
    calculation_done: bool = False

    current_iteration: int = 0
    used_cores: int = 0

    iteration_winners: list[BetaParameter] = field(default_factory=list)

    checked_metric: str = ""
    current_score: float = inf

    _listeners: list[Callable] = field(default_factory=list, repr=False)

    def subscribe(self, callback: Callable):
        self._listeners.append(callback)

    def _notify(self):
        for callback in self._listeners:
            callback(self)

    def reset(self):
        self.preprocessing_done = False
        self.correlation_done = False
        self.lasso_filter_done = False
        self.current_iteration = 0
        self.used_cores = 0
        self.iteration_winners = []
        # self.checked_metric = ""
        self.current_score = inf
        self.calculation_done = False
        self._notify()

    def update_preprocessing(self, correlation_status: bool, lasso_filter_status: bool):
        self.correlation_done = correlation_status
        self.lasso_filter_done = lasso_filter_status

        if self.correlation_done and self.lasso_filter_done:
            self.preprocessing_done = True
        self._notify()

    def update_iteration_start(self, *, current_iteration: int, cores_count: int):
        self.current_iteration = current_iteration
        self.used_cores = cores_count
        self._notify()

    def update_metric(self, metric: str):
        self.checked_metric = metric
        self._notify()

    def add_winning_parameter(self, parameter: BetaParameter):
        self.iteration_winners.append(parameter)
        self._notify()

    def update_score(self, score: float):
        self.current_score = score
        self._notify()

    def update_if_done(self):
        self.calculation_done = True
        self._notify()
