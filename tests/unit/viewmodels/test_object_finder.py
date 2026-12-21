from unittest.mock import MagicMock

import pytest

from src.viewmodels.model_object_finder import ModelObjectFinder


@pytest.fixture
def mock_communicator():
    comm = MagicMock()
    comm.column_data = MagicMock()
    comm.column_assigner = MagicMock()
    comm.column_type_handler = MagicMock()
    return comm


@pytest.fixture
def finder(mock_communicator):
    return ModelObjectFinder(mock_communicator)


class TestModelObjectFinder:

    def test_update(self, finder, mock_communicator):
        new_comm = MagicMock()
        finder.update(new_comm)
        assert finder._column_data == new_comm.column_data

    def test_find_column_by_id(self, finder):
        col1 = MagicMock(index=1)
        col2 = MagicMock(index=2)
        finder._column_data.columns = [col1, col2]

        assert finder.find_column_by_id(2) == col2
        assert finder.find_column_by_id(99) is None

    def test_find_column_by_name(self, finder):
        col = MagicMock()
        col.column_strategy.name = "Price"
        finder._column_data.columns = [col]

        assert finder.find_column_by_name("Price") == col
        assert finder.find_column_by_name("Speed") is None

    def test_find_label_by_name(self, finder):
        name = "Work"
        label = MagicMock()
        label.name = name
        finder._column_assigner.labels = [label]

        assert finder.find_label_by_name(name) == label
        assert finder.find_label_by_name("NonExistent") is None

    def test_find_alternative_by_name(self, finder):
        alt = MagicMock()
        alt.name = "Car"
        alt.alias.name = "Auto"

        choice_col = MagicMock()
        choice_col.alternatives = [alt]
        finder._column_data.get_choice_column.return_value = choice_col

        assert finder.find_alternative_by_name("Car") == alt
        assert finder.find_alternative_by_name("Auto") == alt
        assert finder.find_alternative_by_name("Bus") is None

    def test_find_beta_parameter_by_name(self, finder):
        manager = finder._column_type_handler.beta_parameter_manager

        p1 = MagicMock()
        p1.column_name = "Fuel"
        p1.name = "Cost"  # Resulting full name: Fuel_Cost

        p2 = MagicMock()
        p2.column_name = "Time"
        p2.name = None  # Resulting full name: Time

        manager.single_beta_parameters.values.return_value = [[p1], [p2]]

        assert finder.find_beta_parameter_by_name("Fuel_Cost") == p1
        assert finder.find_beta_parameter_by_name("Time") == p2
        assert finder.find_beta_parameter_by_name("Missing") is None

    def test_find_characteristic_by_name(self):
        factor = MagicMock()
        char1 = MagicMock()
        char1.name = "Char1"
        factor.related_beta_parameter = [char1]

        res = ModelObjectFinder.find_characteristic_by_name(factor, "Char1")
        assert res == char1

        assert ModelObjectFinder.find_characteristic_by_name(factor, "Char2") is None
