import os
from pathlib import Path

from nicegui import app, ui

from src.models.application_state import ApplicationState
from src.models.configuration.settings import Settings
from src.models.data.column.column_data import ColumnData
from src.models.data.parser.csv_parser import CSVParser
from src.models.data.parser.parser_config import CSVParserConfig
from src.models.data.services.column_services import ColumnService
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigation_manager import NavigationManager
from src.viewmodels.pages.alternatives_view_model import AlternativesViewModel
from src.viewmodels.pages.automatisation_view_model import AutomatizationViewModel
from src.viewmodels.pages.data_load_view_model import DataLoadViewModel
from src.viewmodels.pages.datatype_view_model import DatatypeViewModel
from src.viewmodels.pages.execution_view_model import ExecutionViewModel
from src.viewmodels.pages.influence_factor_view_model import InfluenceFactorViewModel
from src.viewmodels.pages.interaction_effects_view_model import InteractionEffectsViewModel
from src.viewmodels.pages.label_view_model import LabelViewModel
from src.viewmodels.pages.nest_view_model import NestingViewModel
from src.viewmodels.pages.overview_view_model import OverviewViewModel
from src.viewmodels.pages.reference_view_model import ReferenceViewModel
from src.viewmodels.pages.result_view_model import ResultViewModel
from src.viewmodels.pages.settings_view_model import SettingsViewModel
from src.viewmodels.pages.start_view_model import StartViewModel
from src.views.pages.alternatives_page import AlternativesPage
from src.views.pages.automatization_page import AutomatizationPage
from src.views.pages.data_load_page import DataLoadPage
from src.views.pages.datatype_page import DataTypePage
from src.views.pages.execution_page import ExecutionPage
from src.views.pages.influence_factor_page import InfluenceFactorPage
from src.views.pages.interaction_effects_page import InteractionEffectsPage
from src.views.pages.label_page import LabelPage
from src.views.pages.nest_page import NestingPage
from src.views.pages.overview_page import OverviewPage
from src.views.pages.reference_page import ReferencePage
from src.views.pages.result_page import ResultPage
from src.views.pages.settings_page import SettingsPage
from src.views.pages.start_page import StartPage


class Application:
    # Maps route -> (ViewModelClass, PageClass)
    _ROUTE_MAP: list[tuple[str, type, type]] = [
        ("/alternatives", AlternativesViewModel, AlternativesPage),
        ("/data_load", DataLoadViewModel, DataLoadPage),
        ("/datatypes", DatatypeViewModel, DataTypePage),
        ("/execution", ExecutionViewModel, ExecutionPage),
        ("/influence_factors", InfluenceFactorViewModel, InfluenceFactorPage),
        ("/label", LabelViewModel, LabelPage),
        ("/overview", OverviewViewModel, OverviewPage),
        ("/references", ReferenceViewModel, ReferencePage),
        ("/results", ResultViewModel, ResultPage),
        ("/start", StartViewModel, StartPage),
        ("/settings", SettingsViewModel, SettingsPage),
        ("/automatization", AutomatizationViewModel, AutomatizationPage),
        ("/effects", InteractionEffectsViewModel, InteractionEffectsPage),
        ("/nesting", NestingViewModel, NestingPage),
    ]

    # ViewModels that form the sequential pipeline (in order)
    _PIPELINE_KEYS = [
        "/start",
        "/data_load",
        "/datatypes",
        "/alternatives",
        "/nesting",
        "/label",
        "/references",
        "/influence_factors",
        "/effects",
        "/overview",
        "/execution",
        "/results",
    ]

    def __init__(self):
        self._setup_static()
        self._setup_core()
        self._setup_viewmodels()
        self._setup_navigation()
        self.setup_routes()

    def _setup_static(self):
        base_path = Path(__file__).resolve().parent.parent.parent
        static_path = base_path / "static"
        app.add_static_files("/static", str(static_path))
        css_file = static_path / "tailwind.css"
        v = os.path.getmtime(css_file) if css_file.exists() else 0
        ui.add_head_html(f'<link rel="stylesheet" href="/static/tailwind.css?v={v}">', shared=True)

    def _setup_core(self):
        path = Path("tests/models/data/parser/test_input_file.csv")
        self.settings = Settings.get_instance()
        self.application_state = ApplicationState(settings=self.settings, loaded_project=None, recent_projects={})
        self.column_parser = CSVParser(CSVParserConfig(separator=self.settings.basic_separator, path=path))
        self.column_data = ColumnData.create(column_parser=self.column_parser)
        self.column_service = ColumnService(column_data=self.column_data)
        self.navigation_manager = NavigationManager()
        self.model_communicator = ModelCommunicator(
            application_state=self.application_state,
            column_service=self.column_service,
        )

    def _setup_viewmodels(self):
        shared = dict(navigation_manager=self.navigation_manager, model_communicator=self.model_communicator)
        self._view_models: dict[str, object] = {route: vm_cls(**shared) for route, vm_cls, _ in self._ROUTE_MAP}

    def _setup_navigation(self):
        pipeline = [self._view_models[key] for key in self._PIPELINE_KEYS]
        self.navigation_manager.set_pipeline(
            pipeline,
            self._view_models["/settings"],
            self._view_models["/automatization"],
        )

    def setup_routes(self):
        @ui.page("/")
        def root_page():
            self.navigation_manager.to_current_page()

        for route, _, page_cls in self._ROUTE_MAP:
            vm = self._view_models[route]

            # A default-argument cell captures the loop variables by value
            def make_handler(p=page_cls, v=vm):
                @ui.page(route)
                def handler():
                    return p(v)

            make_handler()

    def run(self):
        ui.run(title="Chomoto")
