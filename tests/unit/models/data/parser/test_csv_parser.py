from pathlib import Path

import pytest

from src.models.data.column.column_type import ColumnType
from src.models.data.parser.column_parser import SingletonParserMeta
from src.models.data.parser.csv_parser import CSVParser
from src.models.data.parser.parser_config import CSVParserConfig
from src.models.data.parser.parser_factory import ColumnParserFactory


@pytest.fixture
def csv_parser():
    SingletonParserMeta.reset_instances()
    csv_path = Path(__file__).parent / "apollo_modeChoiceData.csv"
    return CSVParser(CSVParserConfig(separator=";", path=csv_path))


def test_csv_parser_configuration(csv_parser):
    assert csv_parser.separator == ";"
    assert csv_parser.survey_data_path == Path(__file__).parent / "apollo_modeChoiceData.csv"
    assert csv_parser._data_frame is not None


def test_csv_parser_column_count(csv_parser):
    assert csv_parser.column_count == 26  # the indexing column won't be counted


@pytest.mark.parametrize("index, header", [(0, "ID"), (25, "choice"), (2, "SP"), (5, "av_car"), (6, "av_bus")])
def test_csv_parser_read_header(csv_parser, index, header):
    assert csv_parser.read_header(index) == header


@pytest.mark.parametrize(
    "index, column_type",
    [
        (0, ColumnType.NUMERIC),
        (1, ColumnType.BINARY),
        (9, ColumnType.CATEGORICAL),
        (6, ColumnType.BINARY),
        (10, ColumnType.CATEGORICAL),
    ],
)
def test_csv_parser_read_column_type(csv_parser, index, column_type):
    assert csv_parser.read_column_type(index) == column_type


@pytest.mark.parametrize("index, min_value, max_value", [(9, 0, 390), (25, 1, 4), (14, 0, 90), (1, 0, 1)])
def test_csv_parser_read_numeric_range(csv_parser, index, min_value, max_value):
    num_range = csv_parser.read_numeric_range(index)
    assert num_range.min == min_value
    assert num_range.max == max_value


@pytest.mark.parametrize(
    "index, amount, entries",
    [
        (0, 5, ["1", "1", "1", "1", "1"]),
        (0, 17, ["1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "2"]),
        (1, 5, ["1", "1", "0", "0", "0"]),
        (14, 3, ["50", "70", "50"]),
        (23, 3, ["0", "0", "0"]),
        (10, 0, []),
    ],
)
def test_csv_parser_read_column_entries(csv_parser, index, amount, entries):
    assert csv_parser.read_column_entries(index, amount) == entries


@pytest.mark.parametrize(
    "index, unique_values",
    [(25, {"1", "2", "3", "4"}), (21, {"0", "1", "2", "3"}), (22, {"0", "1"}), (23, {"0", "1"})],
)
def test_csv_parser_read_unique_values(csv_parser, index, unique_values):
    assert csv_parser.read_unique_values(index) == unique_values


def test_invalid_config():
    with pytest.raises(ValueError):
        ColumnParserFactory.create(parser_type="error", config=CSVParserConfig(separator=",", path=Path("")))


def test_csv_parser_falls_back_to_non_utf8_encoding(tmp_path):
    SingletonParserMeta.reset_instances()
    csv_path = tmp_path / "cp1252_encoded.csv"
    csv_path.write_bytes("id;city\n1;München\n".encode("cp1252"))

    parser = CSVParser(CSVParserConfig(separator=";", path=csv_path))

    assert parser.read_header(0) == "city"
    assert parser.read_column_entries(0, 1) == ["München"]
