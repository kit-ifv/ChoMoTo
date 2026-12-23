"""Composition root: the only place that knows the concrete classes, the Settings singleton and the logger setup."""

from __future__ import annotations

import logging
from typing import Optional

from src.models.automation.analysis import ModelHealthChecker, OptimizationMetric
from src.models.automation.automatic_estimator import SimpleEstimator, project_name_of
from src.models.automation.automatic_transformation import generate_dynamic_transformation
from src.models.automation.estimator_utilities import activate_all_alternatives, build_choice_model, build_parameter_tuples, get_model_metric
from src.models.automation.logger import setup_logger
from src.models.automation.model_runner import ModelRunner
from src.models.automation.pruning import BackwardEliminator, ModelEditor
from src.models.automation.reporting import HistoryRecorder
from src.models.automation.search import InteractionPhase, SearchConfig, SingleParameterPhase
from src.models.automation.transformation_type import TransformationType

from src.models.configuration.settings import Settings
from src.models.data.betaparameters.interaction_effect import InteractionEffect


def transformation_entry(parameter) -> Optional[dict]:
    """Entry for ``model.interaction_transformations`` of a transformed parameter, None for a linear one."""
    if parameter.transformation_type == TransformationType.LINEAR:
        return None
    snippet = generate_dynamic_transformation(parameter, parameter.transformation_type)
    return {key: snippet[key] for key in ("column_name", "formula", "in_likelihood", "extra_params")}


def build_simple_estimator(
    model_calculator, history_log, choice_model, current_project, *, logger: Optional[logging.Logger] = None
) -> SimpleEstimator:
    logger = logger or setup_logger(
        name="SimpleEstimator",
        project_name=project_name_of(choice_model),
        project_path=Settings.get_instance().project_path,
    )

    def build_model(previous, name):
        return build_choice_model(previous_choice_model=previous, name=name)

    metric = OptimizationMetric(lambda model, name: get_model_metric(model, metric=name))
    runner = ModelRunner(model_calculator, logger)
    eliminator = BackwardEliminator(runner, ModelEditor(), metric.of, build_model, logger)
    phases = [
        SingleParameterPhase(
            build_model=build_model,
            activate_parameter=lambda parameter, model: activate_all_alternatives(
                parameter=parameter, model=model, activated=False
            ),
            transformation_entry=transformation_entry,
            logger=logger,
        ),
        InteractionPhase(
            build_model=build_model,
            effect_type=InteractionEffect,
            effect_factory=InteractionEffect.create,
            tuple_builder=build_parameter_tuples,
            logger=logger,
        ),
    ]
    return SimpleEstimator(
        model_calculator,
        history_log,
        choice_model,
        current_project,
        logger=logger,
        # read per run, so changes of the settings between construction and start are respected
        config_provider=lambda: SearchConfig.from_settings(Settings.get_instance()),
        runner=runner,
        health=ModelHealthChecker(logger=logger),
        eliminator=eliminator,
        phases=phases,
        history_recorder=HistoryRecorder(metric.read),
        metric=metric,
    )
