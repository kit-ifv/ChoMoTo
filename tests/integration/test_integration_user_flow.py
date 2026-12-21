import shutil
from pathlib import Path
from unittest.mock import MagicMock

from src.models.application_state import ApplicationState
from src.models.configuration.settings import Settings
from src.models.data.column.column_type import ColumnType
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigation_manager import NavigationManager
from src.viewmodels.pages.alternatives_view_model import AlternativesViewModel


def test_integration_user_flow():
    test_csv_path = Path("tests/unit/models/data/parser/apollo_modeChoiceData.csv")

    app_state = ApplicationState(settings=Settings.get_instance(), loaded_project=None, recent_projects={})

    success = app_state.create_new_project(name="IntegrationTestProject", survey_data_path=test_csv_path)
    assert success is True

    project = app_state.loaded_project
    choice_model = project.latest_model
    col_services = choice_model.column_services
    col_data = col_services.column_data

    comm = ModelCommunicator(application_state=app_state, column_service=col_services)
    col_type_handler = col_services.type_handler

    pers_id_col = next((c for c in col_data.columns if c.column_strategy.name == "ID"), None)
    assert pers_id_col is not None
    col_type_handler.convert_type(pers_id_col, ColumnType.PERSON_ID)
    assert col_data.get_person_id_column() == pers_id_col

    choice_col = next((c for c in col_data.columns if c.column_strategy.name == "choice"), None)
    assert choice_col is not None
    col_type_handler.convert_type(choice_col, ColumnType.CHOICE)
    assert col_data.get_choice_column() is not None

    time_car_col = next((c for c in col_data.columns if c.column_strategy.name == "time_car"), None)
    assert time_car_col is not None

    nav_mgr = MagicMock(spec=NavigationManager)
    alt_vm = AlternativesViewModel(navigation_manager=nav_mgr, model_communicator=comm)
    alt_vm.update()

    alts = alt_vm.alternatives
    assert len(alts) > 0
    ref_alt = alts[0]
    alt_vm.on_set_reference(ref_alt)

    assert col_data.get_choice_column().reference.name == ref_alt

    alt_vm.on_set_avail_regex("av_.*")
    alt_vm.on_set_alias(ref_alt, "Car")

    project.path = Path(Settings.get_instance().project_path)
    save_success = app_state.save_project()
    assert save_success is True

    app_state_2 = ApplicationState(settings=Settings.get_instance(), loaded_project=None, recent_projects={})

    project_folder_path = project.path / "IntegrationTestProject"

    load_success = app_state_2.load_project(project_folder_path)
    assert load_success is True

    reloaded_project = app_state_2.loaded_project
    assert reloaded_project.name == "IntegrationTestProject"

    reloaded_col_data = reloaded_project.latest_model.column_services.column_data

    assert reloaded_col_data.get_person_id_column().column_strategy.name == "ID"
    assert reloaded_col_data.get_choice_column().name == "choice"
    assert reloaded_col_data.get_choice_column().reference.name == ref_alt

    if project_folder_path.exists():
        shutil.rmtree(project_folder_path)
