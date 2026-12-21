from src.models.configuration.settings import Settings
from src.models.data.alternative import Alternative
from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.column import Column
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.influence_factors import InfluenceFactor
from src.models.data.label import Label
from src.models.data.services.column_type_handler import ColumnTypeHandler


class ColumnAssigner:
    """This class provides methods to assign columns to the choice column,
    availability columns, specific influence columns, and labels."""

    def __init__(self, column_type_handler: ColumnTypeHandler):
        """Initializes the ColumnAssigner

        :param column_type_handler (ColumnTypeHandler): The column type handler to perform the type conversions.
        """
        self._column_type_handler = column_type_handler
        self._labels: list[Label] = list(Settings.get_instance().labels)

    def assign_avail(self, alternative: Alternative, avail_column: Column) -> bool:
        """Assigns the availability column to the given alternative. Therefore, the column will be converted to
        the availability type.
        If the alternative already has an availability column assigned, it will be replaced and the
        old column will be converted in its original type.

        :param alternative: The alternative to assign the availability column to.
        :param avail_column: The availability column to be assigned.

        :return: True if the availability column was assigned, False otherwise.

        """
        # check if the column can be converted to availability
        if ColumnType.AVAILABILITY not in avail_column.get_possible_conversions():
            return False

        if self._column_type_handler.convert_type(column=avail_column, target_type=ColumnType.AVAILABILITY):
            if alternative.available is not None:
                # Convert the old availability column back to its original type
                old_column = alternative.available
                self._column_type_handler.convert_type(column=old_column, target_type=old_column.initial_column_type)

            alternative.available = avail_column
            return True
        return False

    def assign_specific_influences(self, influence_factor: InfluenceFactor, alternative: Alternative) -> bool:
        """This method assigns the given Alternative to the given InfluenceFactor, making
        it an alternative specific influence factor. If there is already an alternative assigned, it gets replaced.

        :param influence_factor: the influence factor which should become alternative specific
        :param alternative: The alternative that gets assigned to the column

        :return: True if alternative got assigned
        """

        influence_factor.specific_alternative = alternative
        for parameter in influence_factor.related_beta_parameter:
            parameter.specific_alternative = alternative.name
        return True

    def withdraw_specific_influences(self, influence_factor: InfluenceFactor) -> bool:
        """This method withdraws the specific influence assignment of the given influence factor,
         making it non-alternative specific.
        If there is no alternative assigned, nothing happens.

        :arg influence_factor : The influence factor which should become non-alternative
        :return: True if the specific influence assignment got withdrawn, False otherwise

        """
        if influence_factor.specific_alternative is None:
            return False
        influence_factor.specific_alternative = None
        for parameter in influence_factor.related_beta_parameter:
            parameter.specific_alternative = None
        return True

    def assign_to_label(
        self, influence_factor: InfluenceFactor, label: Label = BetaParameterManager.DEFAULT_LABEL
    ) -> bool:
        """This method assigns the given Label to the given influence_factor.
        If there is already a Label assigned, it gets replaced. The influence_factor needs to be alternative specific
        It also assigns the label to the corresponding beta parameters.
        If the label is None, the label will be withdrawn and the default label will be
        assigned to the corresponding beta parameters.

        :param label: The label to be assigned.
        :param influence_factor: The influence factor to be assigned to.

        :return: True if the Label was assigned, False otherwise.

        """

        # check if there is an alternative assigned to the influence_factor
        if influence_factor.specific_alternative is None:
            return False

        # check if label is already assigned for this alternative
        if label is not self._column_type_handler.default_label:
            for column in self.get_alternative_columns(alternative=influence_factor.specific_alternative):
                column_as_factor = column.column_strategy.as_influence_factor()
                if (
                    column_as_factor is not None and column_as_factor.label is not None
                ) and column_as_factor.label == label:
                    return False

        # assign the label to the influence factor and the corresponding Beta-parameters
        beta_parameters = influence_factor.related_beta_parameter
        beta_parameter_manager = self._column_type_handler.beta_parameter_manager

        for parameter in beta_parameters:
            beta_parameter_manager.remove_parameter(parameter)
            beta_parameter_manager.add_parameter(parameter=parameter, label=label)

        if label is self._column_type_handler.default_label:
            label = None
        influence_factor.label = label
        return True

    def add_label(self, name: str) -> bool:
        """
        This method adds a new label with the given name to the usable labels in this project.
        If a label with the same name already exists, it will not be added.

        :param name: The name of the new label.

        :return: True if the label was added, False otherwise.
        """

        # check if the label is already in the project used labels
        for label in self._labels:
            if label.name == name:
                return False

        # add the label
        self._labels.append(Label(name=name, regex=""))
        return True

    def remove_label(self, name: str) -> bool:
        """This method removes the label with the given name from the usable labels in this project.
        It does also remove the label from all influence factors that have it assigned.
        It also assigns all beta-parameters that were assigned to this label to the default label.
        It does not remove the label from the settings, that needs to be done separately.

        :param name: The name of the label to be removed.

        :return: True if the label was removed, False otherwise.
        """

        label_to_remove = None
        for label in self._labels:
            if label.name == name:
                label_to_remove = label
                break

        if label_to_remove:
            self._labels.remove(label_to_remove)
            for column in self._column_type_handler.column_data.columns:
                influence_factor: InfluenceFactor = column.column_strategy.as_influence_factor()
                if influence_factor is not None and influence_factor.label is label_to_remove:
                    influence_factor.label = None
                    self.assign_to_label(
                        label=self._column_type_handler.default_label, influence_factor=influence_factor
                    )
            return True
        return False

    def get_alternative_columns(self, alternative: Alternative) -> list[Column]:
        """This method returns a list of columns which were specifically assigned to an alternative

        :param alternative: The alternative to be searched for

        :return: A list of columns which were specifically assigned to an alternative

        """

        columns: list[Column] = []
        for column in self._column_type_handler.column_data.columns:
            influence_factor = column.column_strategy.as_influence_factor()
            if (influence_factor is not None) and influence_factor.specific_alternative == alternative:
                columns.append(column)

        return columns

    @property
    def labels(self) -> list[Label]:
        """getter for all labels in the project"""
        return self._labels

    @labels.setter
    def labels(self, labels: list[Label]):
        self._labels = labels
