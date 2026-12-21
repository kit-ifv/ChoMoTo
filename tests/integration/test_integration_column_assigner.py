from unittest.mock import MagicMock, patch

import pytest

from src.models.data.alternative import Alternative
from src.models.data.column.column import Column
from src.models.data.column.strategies.influence_factors import NumericInfluenceFactor
from src.models.data.label import Label
from src.models.data.range import Range
from src.models.data.services.column_assigner import ColumnAssigner

# Tests the assigner with actual columns instead of mocks.
# BetaParameterManager is still mocked


@pytest.fixture
def mock_handler():
    handler = MagicMock()
    handler.default_label = MagicMock(name="basic_label")
    handler.beta_parameter_manager = MagicMock()
    handler.column_data.columns = []
    return handler


@pytest.fixture
def integration_setup(mock_handler):
    with patch("src.models.configuration.settings.Settings.get_instance") as mock_settings:
        mock_settings.return_value.labels = []
        assigner = ColumnAssigner(mock_handler)
        return assigner, mock_handler


class TestColumnAssignerIntegration:

    def test_assign_to_label_duplicate_alternative_check(self, integration_setup):
        assigner, handler = integration_setup
        alt = Alternative(name="Bike")
        label = Label(name="L1", regex="")

        existing_factor = NumericInfluenceFactor(name="existing", value_range=Range(min=0, max=2))
        existing_factor.specific_alternative = alt
        existing_factor.label = label

        mock_col = MagicMock(spec=Column)
        mock_col.column_strategy.as_influence_factor.return_value = existing_factor
        handler.column_data.columns = [mock_col]

        # New factor, same label for same alternative
        new_factor = NumericInfluenceFactor(name="new", value_range=Range(min=0, max=2))
        new_factor.specific_alternative = alt

        result = assigner.assign_to_label(new_factor, label)
        assert result is False

    def test_assign_to_label_success_with_beta_manager(self, integration_setup):
        assigner, handler = integration_setup
        alt = Alternative(name="Train")
        factor = NumericInfluenceFactor(name="factor", value_range=Range(min=0, max=2))
        factor.specific_alternative = alt
        param = factor.related_beta_parameter.pop()
        label = Label(name="L2", regex="")

        result = assigner.assign_to_label(factor, label)

        assert result is True
        assert factor.label == label
        handler.beta_parameter_manager.remove_parameter.assert_called_with(param)
        handler.beta_parameter_manager.add_parameter.assert_called_with(parameter=param, label=label)

    def test_assign_to_label_default_label_logic(self, integration_setup):
        assigner, handler = integration_setup
        factor = NumericInfluenceFactor(name="factor", value_range=Range(min=0, max=2))
        factor.specific_alternative = Alternative(name="Walk")

        assigner.assign_to_label(factor, handler.default_label)
        assert factor.label is None

    def test_remove_label_full_cleanup(self, integration_setup):
        assigner, handler = integration_setup
        target_label = Label(name="label", regex="")
        assigner.labels = [target_label]

        alt = Alternative(name="Car")
        factor = NumericInfluenceFactor(name="factor", value_range=Range(min=0, max=2))
        factor.specific_alternative = alt
        factor.label = target_label

        col = MagicMock(spec=Column)
        col.column_strategy.as_influence_factor.return_value = factor
        handler.column_data.columns = [col]

        assert assigner.remove_label("label") is True
        assert factor.label is None
        assert len(assigner.labels) == 0

    def test_get_alternative_columns_edge_cases(self, integration_setup):
        assigner, handler = integration_setup
        alt = Alternative(name="Shared")

        # Column that is not an influence factor
        col1 = MagicMock()
        col1.column_strategy.as_influence_factor.return_value = None

        # Column that is factor but for different alt
        col2 = MagicMock()
        f2 = NumericInfluenceFactor(name="factor", value_range=Range(min=0, max=2))
        f2.specific_alternative = Alternative(name="Other")
        col2.column_strategy.as_influence_factor.return_value = f2

        handler.column_data.columns = [col1, col2]
        assert len(assigner.get_alternative_columns(alt)) == 0
