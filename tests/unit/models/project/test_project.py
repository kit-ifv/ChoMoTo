from pathlib import Path
from unittest.mock import Mock

from src.models.project.choice_model import ChoiceModel
from src.models.project.project import Project


def test_latest_model_returns_last(real_project, real_choice_model):
    # Arrange
    project: Project = real_project
    # add another model
    second = ChoiceModel(
        name="TST_V2",
        description="",
        survey_data_path=Path("/tmp/d.csv"),
        model_result=None,
        column_services=real_choice_model.column_services,
        column_data=real_choice_model.column_data,
        previous_model_name=real_choice_model.name,
    )
    project.choice_models.append(second)

    # Act
    latest = project.latest_model

    # Assert
    assert latest is second


def test_undo_with_one_model_reduces_choice_models_and_updates_history(real_project, tmp_path):
    # Arrange
    project: Project = real_project
    # ensure we have two models
    prev = project.choice_models[0]
    new = ChoiceModel(
        name="TST_V2",
        description="",
        survey_data_path=Path("/tmp/d2.csv"),
        model_result=None,
        column_services=prev.column_services,
        column_data=prev.column_data,
        previous_model_name=prev.name,
    )
    project.choice_models.append(new)

    # Act
    res = project.undo(times=1)

    # Assert
    assert res is True
    assert len(project.choice_models) == 1
    # history file should have one less separation string
    contents = project.history_log.log_path.read_text(encoding="utf-8")
    assert contents.count(project.history_log.separation_string) == 2


def test_undo_too_many_returns_false(real_project):
    # Arrange
    project: Project = real_project
    # project has only one model from fixture

    # Act
    res = project.undo(times=5)

    # Assert
    assert res is False
    assert len(project.choice_models) == 1


def test_create_choice_model_first_returns_false_if_exists(real_project, tmp_path):
    # Arrange
    project: Project = real_project
    existing_count = len(project.choice_models)

    # Act
    res = project.create_choice_model_first(path=tmp_path / "data.csv", separator=",", description="d")

    # Assert
    assert res is False
    assert len(project.choice_models) == existing_count


def test_create_choice_model_first_invalid_extension_returns_false(real_project, tmp_path):
    # Arrange
    project: Project = real_project
    # make it empty to allow creation attempt
    project.choice_models = []

    # Act
    res = project.create_choice_model_first(path=tmp_path / "data.unknown", separator=",", description="d")

    # Assert
    assert res is False
    assert len(project.choice_models) == 0


def test_create_choice_model_first_success_appends_model(
    real_project, tmp_path, real_column_data, real_column_services
):
    # Arrange
    project: Project = real_project
    project.choice_models = []

    # prepare a real csv file to be processed by ChoiceModel.create if it uses parser
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("a,b,c\n1,2,3\n", encoding="utf-8")

    # Use Mock for ChoiceModel.create but return a real ChoiceModel instance
    real_cm = ChoiceModel(
        name=project.name + "_V1",
        description="desc",
        survey_data_path=csv_file,
        model_result=None,
        column_services=real_column_services,
        column_data=real_column_data,
        previous_model_name="",
    )
    original_create = ChoiceModel.create
    try:
        ChoiceModel.create = Mock(return_value=real_cm)

        # Act
        res = project.create_choice_model_first(path=csv_file, separator=",", description="d")

        # Assert
        assert res is True
        assert len(project.choice_models) == 1
        assert project.choice_models[-1].name == project.name + "_V1"
    finally:
        ChoiceModel.create = original_create


def test_create_choice_model_iteration_adds_new_version(real_project):
    # Arrange
    project: Project = real_project
    prev = project.choice_models[0]

    # Act
    res = project.create_choice_model_iteration()

    # Assert
    assert res is True
    assert len(project.choice_models) == 2
    new = project.choice_models[-1]
    assert new.name == project.name + "_V2"
    assert new.previous_model_name == prev.name
    assert new.column_data is not prev.column_data
    assert new.column_services is not prev.column_services


def test_save_as(real_project):
    # @todo bennet maybe den test schreiben
    pass


def test_undo_with_branch_true_returns_false(real_project):
    # Arrange
    project: Project = real_project

    # Act
    res = project.undo(times=1, branch=True)

    # Assert
    assert res is False
    # ensure no models were removed
    assert len(project.choice_models) >= 1


def test_create_choice_model_first_excel_appends_model(real_project, tmp_path, real_column_data, real_column_services):
    # Arrange
    project: Project = real_project
    project.choice_models = []

    xlsx_file = tmp_path / "data.xlsx"
    xlsx_file.write_text("fakeexcel", encoding="utf-8")

    real_cm = ChoiceModel(
        name=project.name + "_V1",
        description="desc",
        survey_data_path=xlsx_file,
        model_result=None,
        column_services=real_column_services,
        column_data=real_column_data,
        previous_model_name="",
    )

    original_create = ChoiceModel.create
    try:
        ChoiceModel.create = Mock(return_value=real_cm)

        # Act
        res = project.create_choice_model_first(path=xlsx_file, separator=",", description="d")

        # Assert
        assert res is True
        assert len(project.choice_models) == 1
        assert project.choice_models[-1].name.endswith("_V1")
    finally:
        ChoiceModel.create = original_create
