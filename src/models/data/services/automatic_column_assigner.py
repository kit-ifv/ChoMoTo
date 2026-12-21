import re
from typing import Final

from src.models.data.alternative import Alternative
from src.models.data.column.column import Column
from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.data.label import Label
from src.models.data.services.column_assigner import ColumnAssigner
from src.models.data.services.column_type_handler import ColumnTypeHandler


class AutomaticColumnAssigner:
    """This class provides methods to automatically assign columns to the choice column,
    availability columns, specific influence columns, and labels based on regex patterns.

    """

    _CHOICE_COLUMN_NAME: Final[str] = "choice"
    _CHOICE_REGEX = "choice|chosen|selected|selection|cho"
    _PERSON_ID_REGEX = "PersID|PersonID|Person_ID"

    def __init__(self, column_data: ColumnData, column_assigner: ColumnAssigner, type_handler: ColumnTypeHandler):
        """Initializes the AutomaticColumnAssigner

        :param column_data (ColumnData): The column data to be assigned.
        :param column_assigner (ColumnAssigner): The column assigner to perform the assignments.
        """

        self._column_data = column_data
        self._column_type_handler = type_handler
        self._column_assigner = column_assigner
        self._ALTERNATIVE_PLACEHOLDER: Final[str] = "choice"

    def find_person_id_suggestion(self) -> Column | None:
        """
        Finds the most likely column representing a Person ID
        based on predefined regex patterns.

        :return: The best matching column if found, otherwise None.
        """
        potential_columns = self._search_regex(self._PERSON_ID_REGEX)

        # at the moment just returns the first not the best match

        if potential_columns:
            return potential_columns[0]

        return None

    def find_choice_suggestion(self) -> Column:
        """Finds a column that is likely to be the choice column based on its name.

        :return Column: The column that is the best match for the choice column.
                if no suitable column is found, the first column is returned as a fallback.
        """

        potential_columns = self._search_regex(self._CHOICE_REGEX)
        pattern = re.compile(rf"\b{self._CHOICE_REGEX}\b")
        columns_scored: list[tuple[Column, int]] = []
        # the potential columns get ranked based on certain criteria to determine the best match
        for column in potential_columns:
            name = column.column_strategy.name.lower()
            score = 0
            if name == self._CHOICE_COLUMN_NAME:
                score += 100
            if re.search(pattern, name):
                score += 50
            if name.startswith(self._CHOICE_COLUMN_NAME):
                score += 20

            score += max(0, 30 - len(name))
            if ColumnType.CHOICE in self._column_type_handler.get_possible_conversions(column=column):
                columns_scored.append((column, score))

        if not columns_scored:
            # fallback to the first column if no column was found
            return self._column_data.columns[0] if self._column_data.columns else None

        # return the Column with the highest score
        return max(columns_scored, key=lambda cs: cs[1])[0]

    def assign_avail(self, regex: str) -> bool:
        """Assigns the availability columns based on a given regex pattern.
        The given regex must match ".*choice.*" where choiceAlternative gets replaced.

        :arg regex: The regex pattern to match the availability columns.

        :return: True if at least one availability column was assigned; False otherwise.
        """
        # check if the regex contains the alternative placeholder
        if self._ALTERNATIVE_PLACEHOLDER not in regex:
            return False
        potential_avail_columns = self._search_regex(regex.replace(self._ALTERNATIVE_PLACEHOLDER, ""))
        success = False
        choice_column = self._column_data.get_choice_column()

        # iterate over all alternatives and assign matching columns
        for alternative in choice_column.alternatives:
            pattern = re.compile(regex.replace(self._ALTERNATIVE_PLACEHOLDER, alternative.name), re.IGNORECASE)
            for column in potential_avail_columns:
                if pattern.search(column.column_strategy.name):
                    self._column_assigner.assign_avail(alternative, column)
                    potential_avail_columns.remove(column)
                    success = True
                    break
        return success

    def assign_specific_influences(self, regex: str, alternative: Alternative) -> bool:
        """Assigns specific influence columns for a given alternative based on a given regex pattern.


        :param regex: The regex pattern.
        :param alternative: The alternative to assign the specific influence columns to.

        :return: True if at least one specific influence column was assigned; False otherwise.
        """

        pattern = re.compile(regex, re.IGNORECASE)
        assigned = False
        # iterate over all columns and assign those that match the regex
        for column in self._column_data.columns:
            if pattern.search(column.column_strategy.name):
                self._column_assigner.assign_specific_influences(
                    column.column_strategy.as_influence_factor(), alternative
                )
                # set True if at least one column was assigned
                assigned = True

        return assigned

    def assign_to_label(self, label: Label, regex: str) -> bool:
        """Assigns columns to a label based on a regex pattern.
        The check if the matched column is eligible for labeling is done in the ColumnAssigner.assign_to_label method.


        :param label: The label to assign columns to.
        :param regex: The regex pattern to match columns.

        :return: True if at least one column was assigned to the label; False otherwise.

        """

        if re.search(string=regex, pattern=f".*{self._ALTERNATIVE_PLACEHOLDER}.*") is None:
            return False

        # initially False
        success = False

        for alternative in self._column_data.get_choice_column().alternatives:
            pattern = re.compile(
                pattern=regex.replace(self._ALTERNATIVE_PLACEHOLDER, alternative.name), flags=re.IGNORECASE
            )
            alternative_columns = self._column_assigner.get_alternative_columns(alternative=alternative)
            for column in alternative_columns:
                column_strategy: ColumnStrategy = column.column_strategy
                if pattern.search(column_strategy.name):
                    if self._column_assigner.assign_to_label(
                        label=label, influence_factor=column_strategy.as_influence_factor()
                    ):
                        success = True
                        # go to next alternative
                        break
            #
        return success

    def _search_regex(self, regex: str) -> list[Column]:
        pattern = re.compile(regex, re.IGNORECASE)
        return [column for column in self._column_data.columns if pattern.search(column.column_strategy.name)]
