from pathlib import Path

from pydantic import BaseModel

from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.strategies.choice_column import ChoiceColumn
from src.models.project.choice_model import ChoiceModel


def _build_parameter_delta(first_model: ChoiceModel, second_model: ChoiceModel) -> list[str]:
    """This method compares two choice models and returns a list of the names of the
    parameters that were added in the second model compared to the first model.

    :param first_model : The first choice model.
    :param second_model : The second choice model.

    :return: A list of names of added parameters.
    """

    first_choice_column: ChoiceColumn = first_model.column_data.get_choice_column()
    second_choice_column: ChoiceColumn = second_model.column_data.get_choice_column()

    if first_choice_column is not None and second_choice_column is not None:

        previous_parameters: set[str] = BetaParameterManager.get_all_parameter_names(first_choice_column.alternatives)
        current_parameters: set[str] = BetaParameterManager.get_all_parameter_names(second_choice_column.alternatives)

        added_parameters: set[str] = set(current_parameters) - set(previous_parameters)
        removed_parameters: set[str] = set(previous_parameters) - set(current_parameters)

        delta_string: list[str] = ["Added Parameters:"]

        for param in added_parameters:
            delta_string.append(f"+ {param}")

        delta_string.append("Removed Parameters:")
        for param in removed_parameters:
            delta_string.append(f"- {param}")

        return delta_string
    else:
        return []


class HistoryLog(BaseModel):
    log_path: Path
    separation_string: str = "------------------------"

    def update_undo(self, number: int) -> bool:
        """This method updates the history log file after the undo operation by removing the
        changes between the removed models.

        :param number : Number of models that were undone.

        :return: True if the update succeeded, False otherwise.
        """

        sections_to_stay: int = 0
        try:
            with open(self.log_path, "r", encoding="utf-8") as file:
                lines: list[str] = file.readlines()

            for line in lines:
                if line.startswith(self.separation_string):
                    sections_to_stay += 1

            sections_to_stay -= number

            with open(self.log_path, "w", encoding="utf-8") as file:
                current_section: int = 0
                for line in lines:
                    if line.startswith(self.separation_string):
                        current_section += 1
                    if current_section <= sections_to_stay:
                        file.write(line)

            return True
        except FileNotFoundError:
            return False

    def update_log(self, choice_models: list[ChoiceModel]) -> bool:
        """
        This method updates the history log file after a new model was calculated.

        :param choice_models: All the choice models which should be compared in this history

        :return: True if the update succeeded, False otherwise.
        """

        # first clear the historylog file
        try:
            with open(self.log_path, "w", encoding="utf-8"):
                pass
        except FileNotFoundError:
            return False
        # check if first Block should be written at all
        if len(choice_models) == 0:
            return True

        self._update_log_step(new_model=choice_models[0], old_model=None)

        # iterate over all models to write the deltas
        for i in range(len(choice_models) - 1):
            if not self._update_log_step(new_model=choice_models[i + 1], old_model=choice_models[i]):
                return False

        return True

    def _update_log_step(self, new_model: ChoiceModel, old_model: ChoiceModel | None) -> bool:

        delta_string: list[str]

        if old_model is None:
            delta_string = ["Initial Model Beta-parameter: \n"]
            choice_column: ChoiceColumn = new_model.column_data.get_choice_column()
            if choice_column is not None:
                parameters = BetaParameterManager.get_all_parameter_names(choice_column.alternatives)
                for param in parameters:
                    delta_string.append(f"+ {param}")
        else:
            head: list[str] = [self.separation_string, f"Beta-parameter changes {old_model.name} --> {new_model.name}"]
            delta_string = head + _build_parameter_delta(first_model=old_model, second_model=new_model)

        try:
            with open(self.log_path, "a", encoding="utf-8") as file:
                for text in delta_string:
                    file.write(f"{text}\n")
            return True
        except FileNotFoundError:
            return False
