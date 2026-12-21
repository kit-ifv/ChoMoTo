from typing import Final

from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.column import Column
from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.label import Label


class ColumnTypeHandler:
    """This class provides methods to convert the
    type of a column and to get possible conversions for a column."""

    def __init__(self, column_data: ColumnData, beta_parameter_manager: BetaParameterManager):
        self._CATEGORICAL_VALUE_AMOUNT_THRESHOLD: Final[int] = 50
        self._column_data = column_data
        self._beta_parameter_manager = beta_parameter_manager
        self._default_label = BetaParameterManager.DEFAULT_LABEL

    def convert_type(self, column: Column, target_type: ColumnType) -> bool:
        """Converts the type of the given column to the target type if possible.

        :param column: The column to convert.
        :param target_type: The target type to convert to.

        :return: True if the conversion was successful, False otherwise.
        """

        # check if conversion is possible and if the target type is not the same as the current type
        if target_type not in self.get_possible_conversions(column) or target_type == column.column_strategy.type:
            return False

        # perform conversion
        # column strategy must be converted and if necessary beta parameters must be assigned/removed
        # the different types are handled differently
        no_beta_parameter_types = [ColumnType.IGNORED, ColumnType.AVAILABILITY, ColumnType.CHOICE, ColumnType.PERSON_ID]
        beta_parameter_types = {ColumnType.CATEGORICAL, ColumnType.NUMERIC, ColumnType.BINARY}
        column_type = column.column_strategy.type
        success: bool = False

        if column_type == ColumnType.CHOICE:
            # the column was a choice column so the conversion is done and a new beta_parameter_manager is created
            column.convert_to(target_type)
            success = True
        elif target_type == ColumnType.CHOICE:
            # the whole data structure is still like it was with the old choice column,
            # so the conversion is done and the old beta_parameter_manager is deleted and a new one is created
            if column_type in no_beta_parameter_types:
                column.convert_to(target_type)
                success = True
            else:
                success = self._delete_then_convert(column, target_type)

            self._remove_alternative_relations_from_data()

        elif column_type in no_beta_parameter_types and target_type in no_beta_parameter_types:
            # a new choice-column is assigned or no beta parameters are involved so the conversion
            # is done without further actions
            column.convert_to(target_type)
            success = True
        elif column_type in no_beta_parameter_types and target_type in beta_parameter_types:
            # there were no parameters but now there should be so
            # the conversion is done and then the parameters are created
            success = self._convert_then_recreate(column, target_type)
        elif column_type in beta_parameter_types and target_type in beta_parameter_types:
            # there were parameters and there should be in the future so
            # the parameters are deleted, the conversion is done and then new parameters are created
            success = self._delete_then_convert_then_recreate(column, target_type)
        elif column_type in beta_parameter_types and target_type in no_beta_parameter_types:
            # there were parameters but now there should be none so
            # the parameters are deleted and the conversion is done
            success = self._delete_then_convert(column, target_type)
        return success

    def get_possible_conversions(self, column: Column) -> set[ColumnType]:
        """Returns a set of all ColumnTypes that are possible for the current column.
        This method also considers if unique Types like CHOICE are already assigned.

        :param column: The column to check possible conversions for.
        :return: set[ColumnType]: A set of possible ColumnTypes for the column.
        """
        type_candidates = column.get_possible_conversions()

        if column.unique_value_amount > self._CATEGORICAL_VALUE_AMOUNT_THRESHOLD:
            type_candidates.discard(ColumnType.CATEGORICAL)
            type_candidates.discard(ColumnType.CHOICE)

        if self._column_data.get_choice_column() is not None:
            type_candidates.discard(ColumnType.CHOICE)

        if self._column_data.get_person_id_column() is not None:
            type_candidates.discard(ColumnType.PERSON_ID)

        return type_candidates

    @property
    def column_data(self) -> ColumnData:
        return self._column_data

    @property
    def beta_parameter_manager(
        self,
    ) -> BetaParameterManager:
        return self._beta_parameter_manager

    def _delete_then_convert_then_recreate(self, column: Column, target_type: ColumnType) -> bool:
        influence_factor = column.column_strategy.as_influence_factor()
        if influence_factor is not None:
            beta_parameters_old = influence_factor.related_beta_parameter
            column.convert_to(target_type)
            self._delete_parameters(beta_parameters_old)
            self._create_parameters(column)
            return True
        return False

    def _delete_then_convert(self, column: Column, target_type: ColumnType) -> bool:
        influence_factor = column.column_strategy.as_influence_factor()
        if influence_factor is not None:
            beta_parameters_old = influence_factor.related_beta_parameter
            column.convert_to(target_type)
            self._delete_parameters(beta_parameters_old)
            return True
        return False

    def _convert_then_recreate(self, column: Column, target_type: ColumnType) -> bool:
        column.convert_to(target_type)
        self._create_parameters(column)
        return True

    def _delete_parameters(self, parameters: set[BetaParameter]) -> None:
        for param in parameters:
            self._beta_parameter_manager.remove_parameter(param)

    def _create_parameters(self, column: Column) -> None:
        influence_factor = column.column_strategy.as_influence_factor()
        if influence_factor is not None:
            beta_parameters_new = influence_factor.related_beta_parameter
            for new_bp in beta_parameters_new:
                if new_bp is not None:
                    self._beta_parameter_manager.add_parameter(parameter=new_bp, label=self._default_label)

    def _remove_alternative_relations_from_data(self) -> None:
        # remove availability
        avail_columns = self._column_data.get_columns_by_type(ColumnType.AVAILABILITY)
        for column in avail_columns:
            self._convert_then_recreate(column, ColumnType.BINARY)

        # clean influence factors
        influence_factors = self._column_data.get_influence_factors()
        for column in influence_factors:
            influence_factor = column.column_strategy.as_influence_factor()
            if influence_factor is not None:
                column_type = influence_factor.type
                self._delete_then_convert_then_recreate(column, column_type)

    @property
    def default_label(self) -> Label:
        """getter for the default label"""
        return self._default_label

    def is_type(self, parameter_name: str, column_type: ColumnType) -> bool:
        """Checks if the column belonging to the parameter has the given type"""
        for column in self._column_data.get_columns_by_type(column_type):
            if column.column_strategy.name == parameter_name:
                return True
        return False
