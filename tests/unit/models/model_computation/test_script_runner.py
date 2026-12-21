import os
import shutil
import stat
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.models.model_computation.script_runner import RRunner


@pytest.fixture
def r_runner():
    return RRunner(models_directory=Path(__file__).parent / "simulation_directories/runner")


@pytest.fixture
def cleanup_output(r_runner):
    output_dir = r_runner._models_directory / "MNL_KA_Uebung_V1" / "output"

    def remove_readonly(func, path, excinfo):
        os.chmod(path, stat.S_IWRITE)
        func(path)

    if output_dir.exists():
        shutil.rmtree(output_dir, onexc=remove_readonly)
    yield
    # Optional: cleanup after test as well if desired


def test_run_script_mock_console(r_runner):
    with patch("subprocess.run"):
        with patch("subprocess.Popen") as mock_popen:
            mock_process = MagicMock()
            mock_process.__enter__.return_value = mock_process
            mock_process.stdout = ["Line 1", "Line 2"]
            mock_process.returncode = 0
            mock_popen.return_value = mock_process

            r_runner.run_script("MNL_KA_Uebung_V1")

            model_path = r_runner._models_directory / "MNL_KA_Uebung_V1"
            expected_cmd = f'Rscript "{model_path / "MNL_KA_Uebung_V1.R"}"'

            mock_popen.assert_called_once_with(
                expected_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=str(model_path),
                text=True,
                bufsize=1,
                shell=True,
            )


@pytest.mark.skip(reason="This test runs the script, which only works when R is installed")
def test_run_script_actual_run(r_runner, cleanup_output):
    model_name = "MNL_KA_Uebung_V1"
    r_runner.run_script(model_name)

    output_dir = r_runner._models_directory / model_name / "output"
    expected_files = [
        f"{model_name}_estimates.csv",
        f"{model_name}_iterations.csv",
        f"{model_name}_model.rds",
        f"{model_name}_output.txt",
    ]

    for file_name in expected_files:
        assert (output_dir / file_name).exists(), f"Expected output file {file_name} was not created."
