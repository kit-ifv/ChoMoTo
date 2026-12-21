import re
import shutil
from copy import deepcopy
from logging import Logger
from math import inf
from pathlib import Path

from src.models.configuration.settings import Settings
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.label import Label
from src.models.project.choice_model import ChoiceModel


def get_model_metric(choice_model: ChoiceModel, metric: str) -> float:
    """
    This method retrieves the value of a given metric for a choice model.
    If the metric does not exist, it returns None.
    """

    result = choice_model.model_result
    if result is None:
        return inf

    potential_score = result.meta_data.get(metric, "-")

    if potential_score == "-":
        print(f"No metric found for {metric}")
        return 0
    score = float(potential_score)
    return score


def empty_choice_model(choice_model: ChoiceModel) -> None:
    """This method deselects all parameters from model and resets the interaction transformations
    and the interaction effects"""
    choice_model.interaction_transformations = []
    bp_manager = choice_model.column_services.beta_parameter_proxy
    for alternative in choice_model.column_data.get_choice_column().alternatives:
        for parameter in alternative.beta_parameters:
            bp_manager.update_parameter(parameter=parameter, alternative=alternative, activated=True)
        # interaction effects live on the alternative itself, not in the beta parameter proxy
        for effect in list(alternative.interaction_effects):
            alternative.remove_interaction_effect(effect)


def get_parameters(base_parameters: dict[Label, list[BetaParameter]], main_model: ChoiceModel) -> list[BetaParameter]:
    # get all parameters from all Labels in the list:
    parameters = []
    for parameter_list in base_parameters.values():
        parameters.extend(parameter_list)

    # remove activated parameters in main_model
    for alternative in main_model.column_data.get_choice_column().alternatives:
        for parameter in alternative.beta_parameters:
            try:
                parameters.remove(parameter)
            except ValueError:
                print("Parameter found but not able to remove")

    return parameters


def build_choice_model(previous_choice_model: ChoiceModel, name: str) -> ChoiceModel:
    """
    This method builds a choice model for the given start configuration.
    :param previous_choice_model: model to be copied
    :param name: name of the new model
    :return: choice model
    """

    # TODO same logic as in project.choice_model_iteration but for now just copying was easier

    previous_model_name: str = previous_choice_model.name
    description: str = previous_choice_model.description
    survey_data_path: Path = previous_choice_model.survey_data_path
    interaction_transformations = previous_choice_model.interaction_transformations

    column_data, column_services = deepcopy((previous_choice_model.column_data, previous_choice_model.column_services))

    return ChoiceModel(
        name=name,
        previous_model_name=previous_model_name,
        description=description,
        survey_data_path=survey_data_path,
        separator=previous_choice_model.separator,
        column_data=column_data,
        column_services=column_services,
        interaction_transformations=interaction_transformations,
    )


def activate_all_alternatives(parameter: BetaParameter, model: ChoiceModel, activated: bool) -> None:
    for alternative in model.column_data.get_choice_column().alternatives:
        model.column_services.beta_parameter_proxy.update_parameter(
            parameter=parameter, alternative=alternative, activated=activated
        )


def _match_pattern(winner_name: str, interaction_phase: bool):
    crossing_pattern = re.compile(r"^(.+)_V1_CROSSING_I(\d+)_M(\d+).*\s*$")
    normal_pattern = re.compile(r"^(.+)_V1_I(\d+)_M(\d+).*\s*$")  # remove the _V1_ if naming changes
    # try the pattern of the current phase first, but fall back to the other one: the winner can be
    # the previous base model (e.g. no improvement during the interaction phase), whose name does
    # not carry the _CROSSING marker even though interaction_phase is active
    patterns = [crossing_pattern, normal_pattern] if interaction_phase else [normal_pattern, crossing_pattern]
    for pattern in patterns:
        match = pattern.match(winner_name)
        if match:
            return match
    raise ValueError(
        f"Winner name {winner_name!r} doesn't match expected pattern 'basename_V1_I[X]_M[Y]' or 'basename_V1_CROSSING_I[X]_M[Y]'. In interaction phase: {interaction_phase} "
    )


def delete_loosers(winner: ChoiceModel, interaction_phase: bool = False) -> bool:
    """
    This method deletes all the models directories of the models with the same iteration as the winner but different
    model-count within the iteration.
    :param winner: The model of the iteration to be kept
    :return: Whether the models were deleted or not
    """
    match: re.Match | None
    try:
        match = _match_pattern(winner.name, interaction_phase=interaction_phase)
    except ValueError as e:
        # e.g. the previous base model won because no candidate improved: its name has no iteration/model
        # part, so there is nothing to delete for this iteration - warn instead of crashing the estimation
        print(f"Skipping deletion of losing models: {e}")
        return False
    projectname = match.group(1)
    iteration_number = match.group(2)

    models_path = Settings.get_instance().project_path / projectname / "models"
    for folder in models_path.iterdir():
        if not folder.is_dir():
            continue
        if folder.name == winner.name:
            continue
        if (
            not interaction_phase and re.match(rf"{re.escape(projectname)}_V1_I{iteration_number}_M\d+$", folder.name)
        ) or (
            interaction_phase
            and re.match(rf"{re.escape(projectname)}_V1_CROSSING_I{iteration_number}_M\d+$", folder.name)
        ):
            try:
                shutil.rmtree(folder)
            except Exception as e:
                print(f"Failed to delete model: {e}")
    return True


def delete_iteration(choice_model: ChoiceModel, iteration: int, interaction_phase: bool = False) -> bool:
    """
    This method deletes all the models directories of the models with the same iteration as the given iteration.
    :param choice_model: The model to extract the name from it.
    :param iteration: The iteration to be deleted.
    :return: True if the models were deleted.
    """
    try:
        match = _match_pattern(choice_model.name, interaction_phase=interaction_phase)
    except ValueError as e:
        # the given model carries no iteration/model part (e.g. the initial base model): nothing matches,
        # so there is nothing to delete - warn instead of crashing the estimation
        print(f"Skipping deletion of iteration {iteration}: {e}")
        return False
    projectname = match.group(1)
    models_path = Settings.get_instance().project_path / projectname / "models"

    for folder in models_path.iterdir():
        if not folder.is_dir():
            continue
        if (not interaction_phase and re.match(rf"{re.escape(projectname)}_V1_I{iteration}_M\d+$", folder.name)) or (
            interaction_phase and re.match(rf"{re.escape(projectname)}_V1_CROSSING_I{iteration}_M\d+$", folder.name)
        ):
            try:
                shutil.rmtree(folder)
            except Exception as e:
                raise Exception(f"Failed to delete model: {e}")

    return True


def build_parameter_tuples(
    base_parameters: list[BetaParameter], logger: Logger
) -> list[tuple[BetaParameter, BetaParameter]]:
    """This method builds parameter tuples from a list of BetaParameters.
    It avoids duplicate tuples because they are commutative
    """
    crossed_parameters: list[tuple[BetaParameter, BetaParameter]] = []
    for i in range(len(base_parameters)):
        for j in range(i + 1, len(base_parameters)):
            logger.info(f"Building parameter tuple: {base_parameters[i].name} and {base_parameters[j].name}")
            crossed_parameters.append((base_parameters[i], base_parameters[j]))
    return crossed_parameters


def get_model_id(model: ChoiceModel) -> int:
    """This method extracts the model id from the model name. The model name is expected to be in the format 'basename_V1_I[X]_M[Y]....'."""
    match = re.search(r"_V.*?_M(\d+)", model.name)
    if match:
        return int(match.group(1))
    else:
        raise ValueError(f"Model name {model.name} does not contain a valid model id in the expected format.")
