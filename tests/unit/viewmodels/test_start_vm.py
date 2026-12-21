from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.viewmodels.pages.start_view_model import StartViewModel


@pytest.fixture
def comm_mock():
    comm_mock = MagicMock()
    comm_mock.application_state = MagicMock()
    return comm_mock


@pytest.fixture
def viewmodel(comm_mock):
    return StartViewModel(navigation_manager=MagicMock(), model_communicator=comm_mock)


def test_update_data(viewmodel):
    _ = viewmodel.recent_projects

    assert "recent_projects" in viewmodel.__dict__

    viewmodel.update()

    assert "recent_projects" not in viewmodel.__dict__


def test_on_new_project_success(viewmodel, comm_mock):
    _ = viewmodel.recent_projects
    comm_mock.application_state.create_new_project.return_value = True
    path = "path"
    assert "recent_projects" in viewmodel.__dict__

    viewmodel.on_new_project(name="default", survey_data_path=path)

    comm_mock.application_state.create_new_project.assert_called_once_with(name="default", survey_data_path=Path(path))

    assert "recent_projects" not in viewmodel.__dict__


def test_on_new_project_failure(viewmodel, comm_mock):
    _ = viewmodel.recent_projects
    comm_mock.application_state.create_new_project.return_value = False
    path = "path"
    assert "recent_projects" in viewmodel.__dict__
    viewmodel.on_new_project(name="default", survey_data_path=path)
    comm_mock.application_state.create_new_project.assert_called_once_with(name="default", survey_data_path=Path(path))
    assert "recent_projects" in viewmodel.__dict__


def test_on_recent_project(viewmodel, comm_mock):

    viewmodel._application_state = comm_mock

    project = {viewmodel._PROJECT_NAME_TAG: "TestName", viewmodel._PROJECT_PATH_TAG: "TestPath"}

    _ = viewmodel.recent_projects
    assert "recent_projects" in viewmodel.__dict__

    viewmodel.on_recent_project(project=project)

    comm_mock.load_project.assert_called_once_with(Path("TestPath"))
    assert "recent_projects" not in viewmodel.__dict__
