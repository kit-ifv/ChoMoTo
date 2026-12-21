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

    def run_script(self, model_name: str, output_callback=None) -> int:
        """
        Executes the R script associated with the given model.
        It runs the script using 'Rscript' in a subprocess.
        :param model_name: The name of the model.
        :param output_callback: Callback for the output log.
        """
        # TODO: Error handling

        model_path = self._models_directory / model_name
        cmd = f'Rscript "{model_path / f"{model_name}.R"}"'
        if output_callback:
            output_callback(f"--- Starting R Script: {model_name} ---")

        with subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=str(model_path), text=True, bufsize=1, shell=True
        ) as process:
            if process.stdout is not None:
                for line in process.stdout:
                    if output_callback:
                        output_callback(line.strip())

            process.wait()
            if process.returncode != 0:
                if output_callback:
                    output_callback(f"R-Script ended with error code {process.returncode}")
                    # raise RuntimeError(process.returncode)
                return process.returncode
            else:
                if output_callback:
                    output_callback("--- R Script finished execution ---")

            return 0
