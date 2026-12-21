from unittest.mock import MagicMock

from src.models.application_state import ApplicationState
from src.models.configuration.settings import Settings
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigation_manager import NavigationManager
from src.viewmodels.pages.datatype_view_model import DatatypeViewModel
from src.viewmodels.pages.label_view_model import LabelViewModel


def test_integration_viewmodels_sync(real_column_services):
    app_state = ApplicationState(settings=Settings.get_instance(), loaded_project=None, recent_projects={})

    mock_project = MagicMock()
    mock_model = MagicMock()
    mock_model.column_services = real_column_services
    mock_project.latest_model = mock_model
    app_state.loaded_project = mock_project

    comm = ModelCommunicator(application_state=app_state, column_service=real_column_services)
    nav_mgr = MagicMock(spec=NavigationManager)

    datatype_vm = DatatypeViewModel(navigation_manager=nav_mgr, model_communicator=comm)
    label_vm = LabelViewModel(navigation_manager=nav_mgr, model_communicator=comm)

    datatype_vm.update()

    first_col_name = list(datatype_vm.columns_to_column_ids.keys())[0]
    first_col_id = datatype_vm.columns_to_column_ids[first_col_name]
    from src.models.data.column.column_type import ColumnType

    datatype_vm.on_change_datatype(first_col_id, ColumnType.IGNORED.value)

    col1 = next((c for c in real_column_services.column_data.columns if c.index == first_col_id), None)
    assert col1 is not None and col1.column_strategy.type == ColumnType.IGNORED

    label_vm.update()
    col1_label = next((c for c in label_vm._column_data.columns if c.index == first_col_id), None)
    assert col1_label is not None and col1_label.column_strategy.type == ColumnType.IGNORED

    label_vm.on_add_label()
    added_label_name = label_vm.label_to_regex[0]["name"]

    new_label_name = "CustomLabel"
    label_vm.on_set_label_name(label=added_label_name, new_name=new_label_name)
    assert new_label_name in [label["name"] for label in label_vm.label_to_regex]

    new_regex = "custom_regex_.*"
    label_vm.on_set_label_regex(label=new_label_name, regex=new_regex)

    updated_label_entry = next((label for label in label_vm.label_to_regex if label["name"] == new_label_name), None)
    assert updated_label_entry is not None
    assert updated_label_entry["regex"] == new_regex
