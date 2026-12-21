from src.models.application_state import ApplicationState
from src.models.data.betaparameters.beta_parameter_manager import BetaParameterProxy
from src.models.data.column.column_data import ColumnData
from src.models.data.result.model_result import ModelResult
from src.models.data.services.automatic_column_assigner import AutomaticColumnAssigner
from src.models.data.services.column_assigner import ColumnAssigner
from src.models.data.services.column_services import ColumnService
from src.models.data.services.column_type_handler import ColumnTypeHandler


class ModelCommunicator:
    """This class represents model communicator.

    Model Communicator is a tool, that will be used by the ViewModel classes to get
    access and communicate with objects of the model.

    Attributes:
        _application_state (ApplicationState): The current state of the application.
        _column_service (ColumnService): Access to all different column services.
        _current_model (Model): Choice model, that is currently being configured by the user.
    """

    def __init__(self, *, application_state: ApplicationState, column_service: ColumnService):
        """This method initializes the model communicator.

        :param application_state: current state of the application.
        :param column_service: access to all different column services.
        """
        self._application_state = application_state
        self._column_service = column_service
        if application_state.loaded_project is not None:
            self._current_model = application_state.loaded_project.latest_model

    def reload(self, column_service: ColumnService):
        self._column_service = column_service
        if self._application_state.loaded_project is not None:
            self._current_model = self._application_state.loaded_project.latest_model

    @property
    def application_state(self) -> ApplicationState:
        """This method returns the current state of the application.

        :return: current state of the application.
        """
        return self._application_state

    @property
    def column_service(self) -> ColumnService:
        return self._column_service

    @property
    def automatic_column_assigner(self) -> AutomaticColumnAssigner:
        """This method returns the automatic column assigner.

        :return: the automatic column assigner of the current choice model.
        """
        return self._column_service.automatic_column_assigner

    @property
    def column_assigner(self) -> ColumnAssigner:
        """This method returns the column assigner.

        :return: the column assigner of the current choice model.
        """
        return self._column_service.column_assigner

    @property
    def column_type_handler(self) -> ColumnTypeHandler:
        """This method returns the column type handler.

        :return: the column type handler of the current choice model.
        """
        return self._column_service.type_handler

    @property
    def beta_parameter_manager(self) -> BetaParameterProxy:
        """This method returns the beta parameter manager.


        :return: the proxy object of the beta parameter manager of the current choice model.
        """
        return self._column_service.beta_parameter_proxy

    @property
    def model_result(self) -> ModelResult:
        """This method returns the results of the choice model.


        :return: the results of the choice model.
        """
        return self._current_model.model_result

    @property
    def column_data(self) -> ColumnData:
        """This method returns the column data of the current choice model.

        :return: the column data of the current choice model.
        """
        return self._column_service.column_data

    def update_column_data_structure(self, separator: str):
        """This method updates the column data structure with a new separator.

        :param separator: the new separator to update the column data structure.
        """
        self._current_model.update_column_data_structure(separator=separator, path=self._current_model.survey_data_path)
