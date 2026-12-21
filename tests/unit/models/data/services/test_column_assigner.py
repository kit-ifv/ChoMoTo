from unittest.mock import MagicMock, patch

import pytest

from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.influence_factors import InfluenceFactor
from src.models.data.services.column_assigner import ColumnAssigner


@pytest.fixture
def mock_handler():
    handler = MagicMock()
    handler.default_label = MagicMock(name="basic_label")
    handler.beta_parameter_manager = MagicMock()
    handler.column_data.columns = []
    return handler


@pytest.fixture
def assigner(mock_handler):
    with patch("src.models.configuration.settings.Settings.get_instance") as mock_settings:
        mock_settings.return_value.labels = []
        return ColumnAssigner(mock_handler)


class TestColumnAssignerUnit:

    # --- assign_avail ---
    def test_assign_avail_conversion_not_possible(self, assigner):
        col = MagicMock()
        col.get_possible_conversions.return_value = []
        assert assigner.assign_avail(MagicMock(), col) is False

    def test_assign_avail_handler_fails(self, assigner, mock_handler):
        col = MagicMock()
        col.get_possible_conversions.return_value = [ColumnType.AVAILABILITY]
        mock_handler.convert_type.return_value = False
        assert assigner.assign_avail(MagicMock(), col) is False

    def test_assign_avail_replaces_old_column(self, assigner, mock_handler):
        alt = MagicMock()
        old_col = MagicMock()
        old_col.initial_column_type = ColumnType.BINARY
        alt.available = old_col

        new_col = MagicMock()
        new_col.get_possible_conversions.return_value = [ColumnType.AVAILABILITY]

        assert assigner.assign_avail(alt, new_col) is True
        # Verify old column was reverted
        mock_handler.convert_type.assert_any_call(column=old_col, target_type=ColumnType.BINARY)
        assert alt.available == new_col

    # --- specific_influences ---
    def test_withdraw_no_alternative_assigned(self, assigner):
        factor = MagicMock(spec=InfluenceFactor)
        factor.specific_alternative = None
        assert assigner.withdraw_specific_influences(factor) is False

    # --- label logic ---
    def test_assign_to_label_no_alt_fails(self, assigner):
        factor = MagicMock(spec=InfluenceFactor)
        factor.specific_alternative = None
        assert assigner.assign_to_label(factor) is False

    def test_add_label_already_exists(self, assigner):
        assigner.add_label("Test")
        assert assigner.add_label("Test") is False

    def test_remove_label_not_found(self, assigner):
        assert assigner.remove_label("NonExistent") is False

    def test_labels_setter(self, assigner):
        new_labels = [MagicMock(), MagicMock()]
        assigner.labels = new_labels
        assert assigner.labels == new_labels
