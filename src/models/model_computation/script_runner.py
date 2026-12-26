import shutil
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path


class ScriptRunner(ABC):
    """
    This class is the abstract base class for script runners.
    It defines the interface for executing model calculation scripts.
    """

    def __init__(self, models_directory: Path):
        """
        Initializes the ScriptRunner with the directory where models are stored.
        :param models_directory: The directory containing the models and their scripts.
        """
        self._models_directory = models_directory

    @abstractmethod
    def run_script(self, model_name: str, output_callback=None) -> int:
        """
        Executes the calculation script for the given model.
        :param model_name: The name of the model whose script should be executed.
        :param output_callback: Callback for the output log.
        :return: The exit code of the script.
        """
        pass


class RRunner(ScriptRunner):
    """
    This class is responsible for running R scripts for model calculation.
    """

    import subprocess
    import shutil
    from pathlib import Path

    def run_script(self, model_name: str, output_callback=None) -> int:
        """
        Executes the R script associated with the given model.
        """

        model_path = (self._models_directory / model_name).resolve()
        script_path = model_path / f"{model_name}.R"

        if output_callback:
            output_callback(f"--- Starting R Script: {model_name} ---")

        # Locate Rscript executable
        rscript = shutil.which("Rscript")

        if not rscript:
            if output_callback:
                output_callback("ERROR: Rscript.exe not found.")
            return 1

        if not script_path.exists():
            if output_callback:
                output_callback(f"ERROR: R script not found: {script_path}")
            return 1

        # Execute R directly, without Windows shell
        cmd = [rscript, str(script_path)]

        try:
            with subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    cwd=str(model_path),
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    shell=False
            ) as process:

                if process.stdout is not None:
                    for line in process.stdout:
                        if output_callback:
                            output_callback(line.rstrip())

                return_code = process.wait()

                if return_code != 0:
                    if output_callback:
                        output_callback(
                            f"R-Script ended with error code {return_code}"
                        )
                    return return_code

                if output_callback:
                    output_callback("--- R Script finished execution ---")

                return 0

        except Exception as e:
            if output_callback:
                output_callback(f"ERROR executing R script: {e}")
            return 1
