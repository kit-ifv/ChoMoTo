from copy import deepcopy
from pathlib import Path

import pytest

from src.models.data.alternative import Alternative
from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.column import Column
from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.services.column_services import ColumnService
from src.models.project.choice_model import ChoiceModel
from src.models.project.history_log import HistoryLog, _build_parameter_delta


@pytest.fixture
def choice_model1(real_column_data: ColumnData, real_column_services: ColumnService, tmp_path: Path) -> ChoiceModel:
    """choice model with choice_column assigned"""
    choice_model = ChoiceModel(
        name="model1",
        description="description1",
        survey_data_path=Path("tests/unit/models/data/parser/test_input_file.csv"),
        model_result=None,
        column_services=real_column_services,
        column_data=real_column_data,
    )
    choice_column = choice_model.column_data.columns[1]  # get mode_choice column from test csv
    choice_model.column_services.type_handler.convert_type(column=choice_column, target_type=ColumnType.CHOICE)
    return choice_model


@pytest.fixture
def choice_model2(real_column_data: ColumnData, real_column_services: ColumnService, tmp_path: Path) -> ChoiceModel:
    choice_model = ChoiceModel(
        name="model2",
        description="description2",
        survey_data_path=Path("tests/unit/models/data/parser/test_input_file.csv"),
        model_result=None,
        column_services=deepcopy(real_column_services),
        column_data=deepcopy(real_column_data),
    )
    choice_column = choice_model.column_data.columns[1]  # get mode_choice column from test csv
    choice_model.column_services.type_handler.convert_type(column=choice_column, target_type=ColumnType.CHOICE)
    return choice_model


@pytest.fixture
def choice_models_1(choice_model1: ChoiceModel) -> list[ChoiceModel]:
    return [choice_model1]


@pytest.fixture
def choice_models_2(choice_model1: ChoiceModel, choice_model2: ChoiceModel) -> list[ChoiceModel]:
    return [choice_model1, choice_model2]


# @TODO maybe delete some overlapping tests. add parameters to test upadte.
# add a test for first or second model is None


def test_update_log_initial_model(tmp_path: Path, choice_model1: ChoiceModel, monkeypatch) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()

    manager1 = choice_model1.column_services.type_handler.beta_parameter_manager
    parameter1 = SingleBetaParameter(column_name="parameter1", is_shared=True)
    monkeypatch.setattr(parameter1, "is_allowed_alternative", lambda alternative: True)
    alternative1 = choice_model1.column_data.get_choice_column().alternatives.pop()
    choice_model1.column_data.get_choice_column().alternatives.add(alternative1)
    manager1.update_parameter(parameter=parameter1, alternative=alternative1, activated=False)
    choice_models = [choice_model1]

    history_log = HistoryLog(log_path=log_path)
    result = history_log.update_log(choice_models=choice_models)
    assert True is result
    content = log_path.read_text(encoding="utf-8")
    assert "Initial Model Beta-parameter:" in content
    assert "+ b_parameter1" in content


def test_update_log_with_old_model(tmp_path: Path, choice_model1: ChoiceModel, choice_model2: ChoiceModel) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    choice_models = [choice_model1, choice_model2]
    result = history_log.update_log(choice_models=choice_models)
    assert True is result
    content = log_path.read_text(encoding="utf-8")
    assert "Beta-parameter changes model1 --> model2" in content
    assert history_log.separation_string in content


def test_update_log_file_not_found(choice_models_1) -> None:
    history_log = HistoryLog(log_path=Path("/nonexistent/path/log.txt"))
    result = history_log.update_log(choice_models=choice_models_1)
    assert False is result


def test_update_log_multiple_writes(tmp_path: Path, choice_model1: ChoiceModel, choice_model2: ChoiceModel) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    choice_models = [choice_model1, choice_model2]
    result1 = history_log.update_log(choice_models=choice_models)
    result2 = history_log.update_log(choice_models=choice_models)
    assert True is result1
    assert True is result2
    content = log_path.read_text(encoding="utf-8")
    print(content)
    assert "Initial Model Beta-parameter:" in content
    assert "Beta-parameter changes model1 --> model2" in content
    target = "Beta-parameter changes model1 --> model2"
    assert content.count(target) == 1


def test_update_log_added_parameters(
    tmp_path: Path, choice_model1: ChoiceModel, choice_model2: ChoiceModel, monkeypatch
) -> None:
    # @todo add parameters to choice models and test if they are logged correctly
    manager1 = choice_model1.column_services.type_handler.beta_parameter_manager
    manager2 = choice_model2.column_services.type_handler.beta_parameter_manager
    choice_column1 = choice_model1.column_data.get_choice_column()
    choice_column2 = choice_model2.column_data.get_choice_column()
    choice_models = [choice_model1, choice_model2]
    alternative1 = choice_column1.alternatives.pop()
    choice_column1.alternatives.add(alternative1)
    alternative2 = choice_column2.alternatives.pop()
    choice_column2.alternatives.add(alternative2)

    def return_true(alternative: Alternative) -> bool:
        return True

    parameter1 = SingleBetaParameter(column_name="parameter1", is_shared=True)

    monkeypatch.setattr(parameter1, "is_allowed_alternative", return_true)

    parameter2 = SingleBetaParameter(column_name="parameter2", is_shared=True)

    monkeypatch.setattr(parameter2, "is_allowed_alternative", return_true)

    manager1.update_parameter(parameter=parameter1, alternative=alternative1, activated=False)

    manager2.update_parameter(parameter=parameter2, alternative=alternative2, activated=False)

    assert alternative1.beta_parameters == {parameter1}
    assert alternative2.beta_parameters == {parameter2}

    assert BetaParameterManager.get_all_parameter_names(choice_column1.alternatives) == {"b_parameter1"}

    string = _build_parameter_delta(first_model=choice_model1, second_model=choice_model2)

    assert "+ b_parameter2" in string
    assert "- b_parameter1" in string

    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    result = history_log.update_log(choice_models=choice_models)

    content = log_path.read_text(encoding="utf-8")

    assert True is result
    assert "+ b_parameter2" in content
    assert "- b_parameter1" in content
    assert "Beta-parameter changes model1 --> model2" in content
    assert "Added Parameters:" in content
    assert "Removed Parameters:" in content


def test_update_undo_single_section(tmp_path: Path, choice_models_2) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    history_log.update_log(choice_models=choice_models_2)
    result = history_log.update_undo(number=1)
    assert True is result
    content = log_path.read_text(encoding="utf-8")
    assert "Initial Model Beta-parameter:" in content
    assert "Beta-parameter changes model1 --> model2" not in content


def test_update_undo_multiple_sections(tmp_path: Path, choice_models_2, choice_model1) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    choice_models_2.append(choice_model1)
    history_log.update_log(choice_models=choice_models_2)

    result = history_log.update_undo(number=2)
    assert True is result
    content = log_path.read_text(encoding="utf-8")
    assert "Initial Model Beta-parameter:" in content
    assert "Beta-parameter changes" not in content


def test_update_undo_file_not_found() -> None:
    history_log = HistoryLog(log_path=Path("/nonexistent/path/log.txt"))
    result = history_log.update_undo(number=1)
    assert False is result


def test_update_undo_all_sections(tmp_path: Path, choice_models_2) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    history_log.update_log(choice_models=choice_models_2)
    result = history_log.update_undo(number=2)
    assert True is result
    content = log_path.read_text(encoding="utf-8")
    assert "" == content


def test_update_undo_zero_sections(tmp_path: Path, choice_models_1) -> None:
    log_path = tmp_path / "test_log.txt"
    log_path.touch()
    history_log = HistoryLog(log_path=log_path)
    history_log.update_log(choice_models=choice_models_1)
    original_content = log_path.read_text(encoding="utf-8")
    result = history_log.update_undo(number=0)
    assert True is result
    content = log_path.read_text(encoding="utf-8")
    assert original_content == content


def test_build_parameter_delta_choice_column_is_none(choice_model1: ChoiceModel, choice_model2: ChoiceModel) -> None:
    # make sure choice column is None in old model
    choice_column: Column = choice_model1.column_data.get_columns_by_type(ColumnType.CHOICE)[0]
    assert choice_column
    if choice_column is not None:
        choice_model1.column_services.type_handler.convert_type(
            column=choice_column, target_type=ColumnType.CATEGORICAL
        )
    parameter_delta = _build_parameter_delta(first_model=choice_model1, second_model=choice_model2)

    assert parameter_delta == []
