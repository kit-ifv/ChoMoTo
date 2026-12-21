import copy
import os
import socket
import subprocess
import time
from pathlib import Path
from unittest.mock import Mock

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.column import Column
from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.parser.column_parser import ColumnParser, SingletonParserMeta
from src.models.data.parser.csv_parser import CSVParser
from src.models.data.parser.parser_config import CSVParserConfig
from src.models.data.services.column_services import ColumnService
from src.models.model_computation.model_calculator import ManualStrategy
from src.models.model_computation.output_reader import OutputReader
from src.models.model_computation.script_builder import ScriptBuilder
from src.models.model_computation.script_runner import ScriptRunner
from src.models.project.choice_model import ChoiceModel
from src.models.project.history_log import HistoryLog
from src.models.project.project import Project


def wait_for_port(port, timeout=5.0):
    start_time = time.perf_counter()
    while True:
        try:
            with socket.create_connection(("localhost", port), timeout=0.1):
                return True
        except OSError:
            time.sleep(0.1)
            if time.perf_counter() - start_time > timeout:
                return False


@pytest.fixture
def system_server():
    # Fix the KeyError by providing the env var NiceGUI is looking for
    env = os.environ.copy()
    env["NICEGUI_SCREEN_TEST_PORT"] = "8080"
    env["CHOMOTO_TEST_MODE"] = "True"

    # Start the app in a separate process (the only way 3.14 stays stable)
    process = subprocess.Popen(
        ["python3", "src/main.py"], env=env, stdout=None, stderr=None  # See server logs in terminal
    )

    if not wait_for_port(8080):
        process.kill()
        raise RuntimeError("NiceGUI server failed to start on port 8080")

    yield "http://localhost:8080"
    process.terminate()


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()

    # --- VISUAL MODE ---
    # We REMOVE '--headless' so you can see the window
    # options.add_argument('--headless')

    # This keeps the browser window open after the test finishes
    options.add_experimental_option("detach", True)

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    yield driver
    driver.quit()  # Uncomment this if you want the window to close automatically


@pytest.fixture
def mock_column_parser():
    column_structure = [
        ("NumCol", ColumnType.NUMERIC),
        ("CatCol", ColumnType.CATEGORICAL),
        ("BinCol", ColumnType.BINARY),
        ("ChoiceCol", ColumnType.CATEGORICAL),
    ]
    parser = Mock(spec=ColumnParser)
    parser.read_header.side_effect = lambda i: column_structure[i][0]
    parser.read_column_type.side_effect = lambda i: column_structure[i][1]
    parser.column_count.return_value = len(column_structure)

    return parser


@pytest.fixture(scope="session")
def real_column_parser():
    csv_path = Path("tests/unit/models/data/parser/apollo_modeChoiceData.csv")
    SingletonParserMeta.reset_instances()
    csv_parser: ColumnParser = CSVParser(CSVParserConfig(separator=";", path=csv_path))
    return csv_parser


@pytest.fixture(scope="function")
def real_column_data(real_column_data_master):
    return copy.deepcopy(real_column_data_master)


@pytest.fixture(scope="session")
def real_column_data_master(real_column_parser):
    return ColumnData.create(real_column_parser)


@pytest.fixture
def real_beta_parameter_manager(real_column_data):
    return BetaParameterManager(real_column_data)


@pytest.fixture(scope="session")
def real_column_services_master(real_column_data_master):
    return ColumnService(real_column_data_master)


@pytest.fixture(scope="function")
def real_column_services(real_column_services_master):
    return copy.deepcopy(real_column_services_master)


@pytest.fixture
def mock_categorical_column():
    column = Mock(spec=Column)
    column._initial_column_type = ColumnType.CATEGORICAL
    # maybe other definition is needed
    return column


# New fixtures for project tests
@pytest.fixture
def real_history_log(tmp_path: Path) -> HistoryLog:
    """Provide a HistoryLog that writes a small log file with a few sections."""
    log_path = tmp_path / "history.log"
    history = HistoryLog(log_path=log_path)
    # create an initial history with three sections
    contents = (
        f"{history.separation_string}"
        f"\nInitial model\n{history.separation_string}"
        f"\nSecond model\n{history.separation_string}\n"
    )
    log_path.write_text(contents, encoding="utf-8")
    return history


@pytest.fixture
def manual_model_calculator(tmp_path: Path) -> ManualStrategy:
    """Return a ManualStrategy constructed with lightweight Mock objects for builder/runner/reader."""
    builder = Mock(spec=ScriptBuilder)
    runner = Mock(spec=ScriptRunner)
    reader = Mock(spec=OutputReader)
    # Use named args to match constructor in project.create
    return ManualStrategy(builder=builder, runner=runner, reader=reader)


@pytest.fixture
def real_choice_model(real_column_data: ColumnData, real_column_services: ColumnService, tmp_path: Path) -> ChoiceModel:
    """Construct a real ChoiceModel instance using the provided column data and services."""
    return ChoiceModel(
        name="TST_V1",
        description="",
        survey_data_path=tmp_path / "data.csv",
        model_result=None,
        column_services=real_column_services,
        column_data=real_column_data,
        previous_model_name="",
    )


@pytest.fixture
def real_project(
    real_history_log: HistoryLog,
    manual_model_calculator: ManualStrategy,
    real_choice_model: ChoiceModel,
    tmp_path: Path,
) -> Project:
    """Provide a Project that already contains one real choice model to avoid create-time side effects."""
    return Project(
        history_log=real_history_log,
        model_calculator=manual_model_calculator,
        choice_models=[real_choice_model],
        survey_data_path=tmp_path,
        name="TST",
    )
