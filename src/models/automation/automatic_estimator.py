from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Callable, Optional, Sequence

from src.models.automation.analysis import EstimateTables, ModelHealthChecker, OptimizationMetric
from src.models.automation.automatic_transformation import expand_parameter_pool_with_transformations, get_base_column
from src.models.automation.automation_progress import AutomationProgress
from src.models.automation.estimator_utilities import (
    build_choice_model,
    delete_iteration,
    delete_loosers,
    empty_choice_model,
    get_model_id,
    get_model_metric,
    get_parameters,
)
from src.models.automation.parameter_selection import calculate_correlations, get_correlated_groups, get_group, preselect_parameters
from src.models.automation.pruning import T_MANDATORY, BackwardEliminator, block_prune_policy, final_prune_policy
from src.models.automation.reporting import HistoryRecorder
from src.models.automation.reporting.progress import ProgressReporter
from src.models.automation.search import (
    CandidatePool,
    PhaseContext,
    PhaseOutcome,
    PhaseRunner,
    SearchConfig,
    SearchPhase,
    SearchState,
    describe_parameter,
)

from src.models.automation.model_runner import ModelRunner
from src.models.model_computation.model_calculator import ModelCalculator
from src.models.project.choice_model import ChoiceModel
from src.models.project.history_log import HistoryLog

if TYPE_CHECKING:
    from src.models.project.project import Project


class AutomaticEstimator(ABC):

    def __init__(
        self,
        model_calculator: ModelCalculator,
        history_log: HistoryLog,
        choice_model: ChoiceModel,
        current_project: Project,
    ) -> None:
        self._calculator = model_calculator
        self._history = history_log
        self._current_model_name = choice_model
        self._current_project = current_project

    @abstractmethod
    def estimate_model(
        self, choice_model: ChoiceModel, automation_progress: AutomationProgress, optimization_metric: str
    ) -> ChoiceModel:
        """This method estimates the best model for the given start configuration and returns it."""
        pass

    def compare_model(self, choice_model1: ChoiceModel, choice_model2: ChoiceModel, metric: str) -> ChoiceModel:
        """This method compares two models based on a given metric and returns the better model.
        It can only compare model metrics not singular estimates.
        """
        pass


def project_name_of(choice_model: "ChoiceModel") -> str:
    return choice_model.name.split("_")[0] if choice_model.name else "unknown"


class SimpleEstimator(AutomaticEstimator):
    """
    Goes from simple to complex models: each iteration adds the parameter that improves the metric most, phase by
    phase (single parameters, then pairwise interaction effects), and finishes with a backward elimination.

    The estimator only wires the pieces together and implements ``SearchOperations`` for ``PhaseRunner``. Build it
    with ``build_simple_estimator`` (composition root), which injects all collaborators.
    """

    def __init__(
        self,
        model_calculator: "ModelCalculator",
        history_log: "HistoryLog",
        choice_model: "ChoiceModel",
        current_project: "Project",
        *,
        logger: logging.Logger,
        config_provider: Callable[[], SearchConfig],
        runner: ModelRunner,
        health: ModelHealthChecker,
        eliminator: BackwardEliminator,
        phases: Sequence[SearchPhase],
        history_recorder: HistoryRecorder,
        metric: OptimizationMetric,
    ) -> None:
        super().__init__(model_calculator, history_log, choice_model, current_project)
        self.logger = logger
        self.project_name = project_name_of(choice_model)
        self._config_provider = config_provider
        self._runner = runner
        self._health = health
        self._eliminator = eliminator
        self._phases = list(phases)
        self._history_recorder = history_recorder
        self._metric = metric
        # state of the current run
        self._pool: Optional[CandidatePool] = None
        self._progress: Optional[ProgressReporter] = None

    @property
    def optimization_metric(self) -> str:
        return self._metric.name

    @optimization_metric.setter
    def optimization_metric(self, name: str) -> None:
        self._metric.name = name

    async def estimate_model(
        self,
        choice_model: ChoiceModel,
        automation_progress: ProgressReporter,
        optimization_metric: str,
        output_callback=None,
    ) -> ChoiceModel:
        """
        This method estimates the best model for the given start configuration and returns it.

        The main rule is simple model -> complex model.

        This method contains normal_mode and test_mode. If you want to use the test_mode, you just have comment-out
        the normal-mode and de-comment the normal-mode.
        """
        config = self._config_provider()
        self.optimization_metric = optimization_metric
        self._progress = automation_progress
        automation_progress.update_metric(metric=optimization_metric)

        score = await self.execute_empty_model(current_model=choice_model, output_callback=output_callback)
        automation_progress.update_score(score=score)
        self._history_recorder.record(iteration_count=0, model_id=0, choice_model=choice_model)

        self._pool = self._prepare_pool(choice_model, config)
        state = SearchState(current_model=choice_model, score=score, base_name=choice_model.name)
        await self._run_phases(state, max_workers=config.used_cores)

        self.logger.info(f"Start final pruning with model: {state.current_model.name}")
        current_model = await self._final_prune(
            model=state.current_model, base_name=state.base_name, iteration=state.iteration
        )

        automation_progress.update_if_done()
        self.logger.info(f"Final score: {self._metric.of(current_model)}")
        self.logger.info(f"Final model: {current_model.name}")
        self._history_recorder.save(config.project_path / self.project_name / "ModelComparisonData")
        return current_model

    async def execute_empty_model(self, *, current_model: ChoiceModel, output_callback=None) -> float:
        empty_choice_model(choice_model=current_model)
        await self._runner.run_empty(model=current_model, output_callback=output_callback)
        return self._metric.of(current_model)

    def _prepare_pool(self, current_model: "ChoiceModel", config: SearchConfig) -> CandidatePool:
        correlation_matrix = calculate_correlations(
            survey_data_path=current_model.survey_data_path, columns=current_model.column_data
        )
        parameter_groups = get_correlated_groups(corr_matrix=correlation_matrix, threshold=config.correlation_threshold)
        self._progress.update_preprocessing(correlation_status=True, lasso_filter_status=False)

        parameters = get_parameters(
            current_model.column_services.beta_parameter_proxy.single_beta_parameters, current_model
        )
        parameters = preselect_parameters(
            survey_data_path=current_model.survey_data_path,
            columns=current_model.column_data,
            candidate_parameters=parameters,
            logger=self.logger,
        )
        # add box-cox and log transformation parameters
        parameters = expand_parameter_pool_with_transformations(parameters=parameters, choice_model=current_model)
        self._progress.update_preprocessing(correlation_status=True, lasso_filter_status=True)

        return CandidatePool(
            parameters,
            group_of=lambda p: get_group(p, parameter_groups),
            family_of=lambda p: (get_base_column(p.column_name), p.name),
            logger=self.logger,
        )

    async def _run_phases(self, state: SearchState, *, max_workers: int) -> None:
        runner = PhaseRunner(self._pool, operations=self, logger=self.logger)
        outcome: Optional[PhaseOutcome] = None
        for index, phase in enumerate(self._phases):
            if index > 0:
                if outcome is PhaseOutcome.EXHAUSTED:
                    break
                state.base_name = phase.model_base_name(state.base_name)
                pool_parameters = phase.build_pool(
                    PhaseContext(
                        latest_model=self._current_project.latest_model, winners=self._progress.iteration_winners
                    )
                )
                if pool_parameters is None:
                    break
                self._pool.replace(pool_parameters)
                self.logger.info(f"{phase.name} phase start")
            outcome = await runner.run(phase, state, max_workers=max_workers)

    # <----- Search Operations ------>
    def metric_of(self, model):
        return get_model_metric(model, metric=self.optimization_metric)

    def assess(self, model, baseline):
        return self._assess_model(model, baseline=baseline)

    def on_iteration_start(self, *, iteration, workers):
        self._progress.update_iteration_start(current_iteration=iteration, cores_count=workers)

    def discard_iteration(self, model, *, iteration, phase):
        delete_iteration(choice_model=model, iteration=iteration, interaction_phase=phase.interaction_phase)

    def on_improvement(self, *, phase, model, winning_parameter, iteration, score):
        self._current_project.add_choice_model(model)
        self._progress.update_score(score=score)
        self._history_recorder.record(
            iteration_count=iteration,
            model_id=get_model_id(model),
            choice_model=model,
            is_winner=True,
            interaction_phase=phase.interaction_phase,
        )
        if winning_parameter is not None:
            self._progress.add_winning_parameter(winning_parameter)

    async def sweep(self, phase, candidates, *, state, max_workers):
        built = phase.build_candidates(
            candidates, current_model=state.current_model, base_name=state.base_name, iteration=state.iteration
        )
        models = [c.model for c in built]
        await self._runner.run_batch(
            models, previous_model=state.current_model, max_workers=max_workers, calculate_hessian=False
        )
        baseline = self.metric_of(state.current_model)
        for c in built:
            if self._is_usable(c.model, baseline=state.current_model):
                self._pool.record_gain(c.parameter, baseline - self.metric_of(c.model))
                self._history_recorder.record(
                    iteration_count=state.iteration,
                    model_id=get_model_id(c.model),
                    choice_model=c.model,
                    interaction_phase=phase.interaction_phase,
                )
            else:
                self._pool.record_gain(c.parameter, None)
        best = self._find_best_model(models, state.current_model)
        winner = phase.winner_of(best, built)
        self.logger.info(f" Winning parameter: {describe_parameter(winner) if winner else 'None (no improvement)'}")
        if best is not state.current_model:
            delete_loosers(winner=best, interaction_phase=phase.interaction_phase)
        return best, winner

    async def refine(self, winning_model: "ChoiceModel", winning_parameter) -> Optional["ChoiceModel"]:
        """
        Re-estimates the sweep winner with the Hessian and prunes its parameter block.

        :return: the pruned, Hessian-verified model, or ``None`` if the Hessian run was singular. Sweep candidates are
            estimated without covariance, so a singular Hessian run is the only chance to detect an unidentifiable
            parameter block.
        """
        hessian_model = build_choice_model(
            previous_choice_model=winning_model, name=f"{winning_model.name}_with_hessian"
        )
        await self._runner.run_one(hessian_model, previous_model=winning_model, calculate_hessian=True)
        if hessian_model.model_result is None or self._health.is_singular_covariance(hessian_model.model_result):
            self.logger.warning(
                f"Hessian re-estimation of winner {winning_model.name} produced no usable covariance "
                "(singular BHHH/Hessian matrix). The newly added parameter block made the model unidentifiable."
            )
            return None

        result = await self._eliminator.run(
            hessian_model,
            block_prune_policy(
                winning_model.name,
                winning_parameter.column_name,
                on_accept=lambda model: delete_loosers(winner=model),
            ),
        )
        return self._find_best_model([result.model], hessian_model)

    # <----- Search Operations ------>

    def _assess_model(self, model: ChoiceModel, baseline: Optional[ChoiceModel] = None) -> tuple[bool, str]:
        return self._health.assess(
            model.model_result,
            baseline.model_result if baseline is not None else None,
            is_baseline=baseline is model,
        )

    def _is_usable(self, model: ChoiceModel, baseline: Optional[ChoiceModel] = None) -> bool:
        """
        A candidate may only win if its estimation produced a result, did not end in an unfavorable
        convergence state and its estimates are healthy (see ``_assess_model``). Otherwise, a diverged or
        degenerate model could become the warm start of the next iteration.
        """
        return self._assess_model(model, baseline).healthy

    def _find_best_model(self, models: list[ChoiceModel], previous_best_model: ChoiceModel) -> ChoiceModel:
        """
        This method finds the best model based on the optimization metric. It compares the results of each model and returns the one with the best score.
        If there is no improvement, it returns the previous best model.

        :param models:
        :param previous_best_model:
        :return:
        """
        best_model = previous_best_model
        best_result: float = get_model_metric(choice_model=previous_best_model, metric=self.optimization_metric)
        for model in models:
            self.logger.debug(f"Checking model: {model.description}")
            if model.model_result is not None:
                current_result = get_model_metric(choice_model=model, metric=self.optimization_metric)
                self.logger.debug(f"Result: {current_result}")

                usable, reason = self._assess_model(model=model, baseline=previous_best_model)
                if not usable:
                    self.logger.info(f"Dropping model {model.name}: {reason}")
                    continue

                if current_result < best_result:
                    best_model = model
                    best_result = current_result
        return best_model

    async def _final_prune(self, model: ChoiceModel, base_name: str, iteration: int) -> ChoiceModel:
        """
        Final backward elimination: repeatedly removes the single parameter with the lowest absolute robust t-ratio
        in two tiers, re-estimating with the Hessian after every removal:
          1. |t| < _T_MANDATORY (1.64): the parameter is always removed, the optimization metric is not considered.
          2. _T_MANDATORY <= |t| < _T_OPTIONAL (1.96): the parameter is only removed if the removal does not worsen
             the optimization metric (BIC/AIC).
        A removal whose model cannot be estimated (no usable t-ratios) is skipped in both tiers, so a parameter
        below _T_MANDATORY can only remain if its removal is technically impossible.
        Constants and boxcox lambdas are never removed; single parameters and interaction effects are.
        """
        current_model = build_choice_model(previous_choice_model=model, name=f"{base_name}_FINALPRUNE_I{iteration}_M0")

        await self._runner.run_one(model=current_model, previous_model=model, calculate_hessian=True)

        if (
            current_model.model_result is None
            or not EstimateTables.from_result(current_model.model_result).has_usable_t_ratios
        ):
            self.logger.warning(
                "Final pruning: Hessian run failed or has no usable t-ratios, keeping the unpruned model."
            )
            return model
        result = await self._eliminator.run(current_model, final_prune_policy(base_name, iteration))
        if result.unresolved:
            self.logger.warning(
                f"Final pruning finished, but {len(result.unresolved)} estimate(s) with "
                f"|t| < {T_MANDATORY} could not be removed: {sorted(result.unresolved)}"
            )
        self._current_project.add_choice_model(result.model)
        return result.model
