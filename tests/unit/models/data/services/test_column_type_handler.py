from src.models.data.column.column import Column
from src.models.data.column.column_type import ColumnType
from src.models.data.label import Label
from src.models.data.services.column_type_handler import ColumnTypeHandler


# test for __init__
def test_init_stores_column_data_and_beta_parameter_manager(real_column_data, real_beta_parameter_manager):
    # test if column_data and beta_parameter_manager are stored correctly
    handler = ColumnTypeHandler(
        column_data=real_column_data,
        beta_parameter_manager=real_beta_parameter_manager,
    )

    assert handler.column_data == real_column_data
    assert handler.beta_parameter_manager == real_beta_parameter_manager


# convert_type method
def test_convert_type_with_valid_conversion_returns_true(real_column_services) -> None:
    # test if convert_type returns true for valid conversion
    target_column: Column = real_column_services.column_data.columns[1]
    target_type = ColumnType.CATEGORICAL

    assert real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)


def test_convert_type_with_invalid_conversion_returns_false(real_column_services) -> None:
    # test if convert_type returns false for invalid conversion
    target_column: Column = real_column_services.column_data.columns[1]
    target_type = ColumnType.BINARY

    assert not real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)


def test_convert_type_updates_column_type(real_column_services) -> None:
    # test if convert_type updates the column type
    target_column: Column = real_column_services.column_data.columns[1]
    target_type = ColumnType.CATEGORICAL

    real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)
    assert target_column.column_strategy.type == target_type
    pass


def test_convert_type_updates_beta_parameters_to_categorical(real_column_services) -> None:
    # test if convert_type updates beta parameters if needed
    target_column: Column = real_column_services.column_data.columns[25]
    target_type = ColumnType.CATEGORICAL
    pre_conversion_parameters = target_column.column_strategy.as_influence_factor().related_beta_parameter
    post_conversion_names = {"1", "2", "3", "4"}

    real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)

    default_label: Label = real_column_services.type_handler.beta_parameter_manager.DEFAULT_LABEL

    post_conversion_parameters = real_column_services.type_handler.beta_parameter_manager.single_beta_parameters[
        default_label
    ]
    for param in post_conversion_parameters:
        if hasattr(param, "name"):
            if param.name in post_conversion_names:
                post_conversion_names.remove(param.name)

    assert len(post_conversion_names) == 0
    assert pre_conversion_parameters not in post_conversion_parameters


def test_convert_type_with_same_type_returns_false(real_column_services) -> None:
    # test if convert_type returns falser when target type is the same as current type
    target_column: Column = real_column_services.column_data.columns[25]
    target_type = ColumnType.CATEGORICAL
    assert target_column.column_strategy.type == target_type
    assert not real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)


# get_possible_conversions methods maybe not needed as it is already tested in test_column.py


def test_convert_type_starting_type_choice(real_column_services) -> None:
    # test if convert_type from choice_column to categorical works
    target_column: Column = real_column_services.column_data.columns[1]
    assert real_column_services.type_handler.convert_type(column=target_column, target_type=ColumnType.CHOICE)
    target_type = ColumnType.CATEGORICAL
    assert real_column_services.column_data.get_choice_column() is not None
    assert real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)
    assert real_column_services.type_handler.convert_type(column=target_column, target_type=ColumnType.CHOICE)


def test_convert_type_betaparameter_no_betaparameter_mixed(real_column_services, monkeypatch) -> None:
    # test if convert_type from ignored to categorical works and the other way around
    # arrange
    target_column: Column = real_column_services.column_data.columns[25]
    assert target_column.column_strategy.name == "choice"
    target_type = ColumnType.CATEGORICAL
    assert real_column_services.type_handler.convert_type(column=target_column, target_type=ColumnType.IGNORED)

    # Act
    assert real_column_services.type_handler.convert_type(column=target_column, target_type=target_type)
    # Assert
    assert target_column.column_strategy.type == target_type
    assert real_column_services.type_handler.convert_type(column=target_column, target_type=ColumnType.IGNORED)
