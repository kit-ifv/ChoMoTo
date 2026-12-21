from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager, BetaParameterProxy
from src.models.data.column.column_data import ColumnData
from src.models.data.services.automatic_column_assigner import AutomaticColumnAssigner
from src.models.data.services.column_assigner import ColumnAssigner
from src.models.data.services.column_type_handler import ColumnTypeHandler


class ColumnService:
    """This Class is the main access point for all column related services."""

    def __init__(self, column_data: ColumnData) -> None:
        """Initializes the ColumnServices

        :param column_data: ColumnData object
        """

        self._beta_parameter_manager = BetaParameterManager(column_data=column_data)
        self._column_data = column_data
        self._type_handler = ColumnTypeHandler(
            column_data=column_data, beta_parameter_manager=self._beta_parameter_manager
        )
        self._column_assigner = ColumnAssigner(column_type_handler=self.type_handler)
        self._automatic_column_assigner = AutomaticColumnAssigner(
            column_data=column_data, column_assigner=self.column_assigner, type_handler=self.type_handler
        )

    @property
    def column_data(self) -> ColumnData:
        return self._column_data

    @property
    def type_handler(self) -> ColumnTypeHandler:
        return self._type_handler

    @property
    def column_assigner(self) -> ColumnAssigner:
        return self._column_assigner

    @property
    def automatic_column_assigner(self) -> AutomaticColumnAssigner:
        return self._automatic_column_assigner

    @property
    def beta_parameter_proxy(self) -> BetaParameterProxy:
        return self._beta_parameter_manager
