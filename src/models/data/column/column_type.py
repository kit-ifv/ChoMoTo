from __future__ import annotations

from enum import Enum


class ColumnType(Enum):
    """
    Represents different types of a column in the survey data.
    """

    BINARY = "Binary"
    """Represents a column with only 0 or 1 as entries."""

    NUMERIC = "Numeric"
    """Represents a column with only numeric entries."""

    CATEGORICAL = "Categorical"
    """
    Represents a column with different categories of a value as entries.
    The entries can be all possible strings.
    """

    CHOICE = "Choice"
    """
    Represents the choice column in the survey data.
    This column has to be unique within the dataset.
    """

    AVAILABILITY = "Availability"
    """
    Represents a column that was assigned to an alternative as its availability column.
    Columns with this type won't show up when selecting the wanted beta parameters.
    """

    IGNORED = "Ignored"
    """
    Represents a column that has been ignored by the user for the whole model configuration process.
    """

    PERSON_ID = "Person ID"
    """
    Represents a column that identifies the person, who provided the data from the specific row.
    """

    def is_compatible_with(self, initial_column_type: ColumnType) -> bool:
        """
        Checks if this column type is allowed based on the initial raw data type.

        This method enforces type strictness:
        - BINARY and AVAILABILITY types require strictly BINARY data.
        - NUMERIC and PERSON_ID types allow NUMERIC or BINARY data.
        - All other types (CATEGORICAL, CHOICE, IGNORED) are compatible with any data.

        :param initial_column_type: The type detected by the parser
            (possible types: BINARY, NUMERIC, or CATEGORICAL).


        :return: True if the conversion to 'self' is valid, False otherwise.
        """
        if self in (ColumnType.BINARY, ColumnType.AVAILABILITY):
            return initial_column_type == ColumnType.BINARY

        if self in (ColumnType.NUMERIC, ColumnType.PERSON_ID):
            return initial_column_type in (ColumnType.NUMERIC, ColumnType.BINARY)

        return True

    @staticmethod
    def get_column_type_by_name(name: str) -> ColumnType | None:
        """This method return the ColumnType which corresponds to the given name.
        :param name: The name of the column type to find.
        :return: The ColumnType with the given name, or None if no such type exists
        """
        for column_type in ColumnType:
            if column_type.value == name:
                return column_type
        return None

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ColumnType):
            return False
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)
