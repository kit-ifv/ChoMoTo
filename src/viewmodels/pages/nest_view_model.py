import copy
import uuid
from collections.abc import Callable
from typing import Optional

from src.models.nesting.nest_classifier import NestClassifier
from src.models.nesting.nest_structure import SimpleNestStructure
from src.viewmodels.graph_editor import GraphEdge, GraphMapper, GraphNode, ViewModelNodeType
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class NestingViewModel(NavigableViewModel):
    """This class represents a view model for the nesting page."""

    VIEW_MODEL_NAME = "Nesting"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "nesting"
    """The route path of the view model for the nice-gui sub-page identification."""

    _ERROR_INVALID_PROJECT = "Error while loading project."
    _ERROR_MISSING_NAME = "Project name must be set."
    _ERROR_MISSING_DATA = "No data was loaded."
    _ERROR_NO_PERSON_ID = "Person ID column must be selected."
    _ERROR_NO_CHOICE = "Choice column must be selected."
    _ERROR_NO_REFERENCE = "A reference alternative must be selected."
    _ERROR_ONE_ALTERNATIVE = "Only one instance of each alternative per label is allowed."
    _ERROR_INVALID_NAME = "The given name is invalid."

    _ERROR_NODE_NOT_FOUND = "Node not found."
    _ERROR_NODE_NOT_REMOVABLE = "This node cannot be removed."
    _ERROR_NODE_NOT_RENAMABLE = "This node cannot be renamed."
    _ERROR_EMPTY_NAME = "Name must not be empty."
    _ERROR_DUPLICATE_NAME = "A node with this name already exists."
    _ERROR_SELF_LOOP = "A node cannot be connected to itself, or create a cycle."
    _ERROR_DUPLICATE_EDGE = "This connection already exists."
    _ERROR_INVALID_SOURCE = "Alternatives cannot have outgoing connections."
    _ERROR_INVALID_TARGET = "The root cannot be a target of a connection."

    ROOT_ID = "root"

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the label page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._model_object_finder = ModelObjectFinder(model_communicator=model_communicator)
        self._column_assigner = model_communicator.column_assigner
        self._column_data = model_communicator.column_data
        self._current_project = self._model_communicator.application_state.loaded_project
        self._current_choice_model = None
        if self._current_project is not None:
            self._current_choice_model = self._current_project.latest_model
        self._nodes: dict[str, GraphNode] = {}
        self._edges: dict[str, GraphEdge] = {}
        self._graph_mapper = GraphMapper(self._model_object_finder)
        self.graph_validated = False
        self.on_graph_changed: list[Callable[[], None]] = []

        # Last saved (= last successfully validated, or freshly loaded) state of the graph.
        self._saved_nodes: dict[str, GraphNode] | None = None
        self._saved_edges: dict[str, GraphEdge] | None = None
        self._saved_graph_validated = False

    def update(self):
        self._reload_services()
        self._current_project = self._model_communicator.application_state.loaded_project
        self._initialize_graph()
        print("Initialized the graph!")
        if self._current_choice_model is not None:
            print(self._current_choice_model.nest_structure)

    def _reload_services(self):
        project = self._model_communicator.application_state.loaded_project
        if project is None:
            return

        current_column_services = project.latest_model.column_services
        self._model_communicator.reload(column_service=current_column_services)
        self._model_object_finder.update(model_communicator=self._model_communicator)
        self._column_data = self._model_communicator.column_data
        self._column_assigner = self._model_communicator.column_assigner
        self._current_choice_model = project.latest_model

    def validate_navigation(self):
        if self._current_project is not self._model_communicator.application_state.loaded_project:
            return self._ERROR_INVALID_PROJECT
        if self._current_project.name is None:
            return self._ERROR_MISSING_NAME
        if self._column_data is None:
            return self._ERROR_MISSING_DATA
        if self._column_data.get_person_id_column() is None:
            return self._ERROR_NO_PERSON_ID
        if self._column_data.get_choice_column() is None:
            return self._ERROR_NO_CHOICE
        if self._column_data.get_choice_column().reference is None:
            return self._ERROR_NO_REFERENCE
        return None

    # ------------------------------------------------------------------ #
    # Graph initialization
    # ------------------------------------------------------------------ #

    def _initialize_graph(self):
        """Initializes the graph that will be shown on the page.

        If there is currently no graph set for the choice model, creates an initial MNL.
        Otherwise, it translates the existing graph from the model to be shown on the page.
        """
        if self._current_choice_model is None:
            return

        if self._current_choice_model.nest_structure is None:
            self._current_choice_model.nest_structure = SimpleNestStructure.create_initial_mnl(
                alternatives=list(self._column_data.get_choice_column().alternatives)
            )

        nest_graph = self._current_choice_model.nest_structure.nest_graph
        self._nodes, self._edges = self._graph_mapper.from_model(nest_graph)
        print(self._nodes, self._edges)
        self.validate_graph()
        # The freshly loaded graph is the baseline, even if validation did not succeed.
        self._save_snapshot()

        for callback in self.on_graph_changed:
            callback()

    def _connect(self, *, source_id: str, target_id: str) -> GraphEdge:
        edge = GraphEdge(id=str(uuid.uuid4()), source_id=source_id, target_id=target_id)
        self._edges[edge.id] = edge
        return edge

    # ------------------------------------------------------------------ #
    # Saved state (unsaved-changes tracking and reset)
    # ------------------------------------------------------------------ #

    def _save_snapshot(self):
        """Remembers the current graph as the last saved one."""
        self._saved_nodes = copy.deepcopy(self._nodes)
        self._saved_edges = copy.deepcopy(self._edges)
        self._saved_graph_validated = self.graph_validated

    @staticmethod
    def _graph_signature(nodes: dict[str, GraphNode], edges: dict[str, GraphEdge]) -> tuple[frozenset, frozenset]:
        """Describes the structure of a graph, ignoring canvas positions and edge ids."""
        node_part = frozenset((node.id, node.name, node.node_type) for node in nodes.values())
        edge_part = frozenset((edge.source_id, edge.target_id) for edge in edges.values())
        return node_part, edge_part

    def has_unsaved_changes(self) -> bool:
        """Returns True if the graph on the page differs from the last saved (validated) one.

        Only structural changes count (nodes, names, connections); moving a node does not.
        """
        if self._saved_nodes is None or self._saved_edges is None:
            return False
        return self._graph_signature(self._nodes, self._edges) != self._graph_signature(
            self._saved_nodes, self._saved_edges
        )

    def reset_to_saved(self) -> None:
        """Discards all changes and restores the last saved graph."""
        if self._saved_nodes is None or self._saved_edges is None:
            return
        self._nodes = copy.deepcopy(self._saved_nodes)
        self._edges = copy.deepcopy(self._saved_edges)
        self.graph_validated = self._saved_graph_validated

        for callback in self.on_graph_changed:
            callback()

    # ------------------------------------------------------------------ #
    # Read access for the view
    # ------------------------------------------------------------------ #

    @property
    def nodes(self) -> list[GraphNode]:
        return list(self._nodes.values())

    @property
    def edges(self) -> list[GraphEdge]:
        return list(self._edges.values())

    def get_node(self, node_id: str) -> Optional[GraphNode]:
        return self._nodes.get(node_id)

    def node_label(self, node_id: str) -> str:
        node = self._nodes.get(node_id)
        return node.name if node else "?"

    # ------------------------------------------------------------------ #
    # Mutations - nodes
    # ------------------------------------------------------------------ #

    def add_nest_node(self, *, x: float, y: float) -> GraphNode:
        """Adds a new, freely named nest node at the given canvas position."""
        base_name = "Nest"
        existing_names = {node.name for node in self._nodes.values()}
        name = base_name
        suffix = 1
        while name in existing_names:
            suffix += 1
            name = f"{base_name}_{suffix}"

        node = GraphNode(id=str(uuid.uuid4()), name=name, node_type=ViewModelNodeType.NEST, x=x, y=y)
        self._nodes[node.id] = node
        return node

    def move_node(self, *, node_id: str, x: float, y: float) -> Optional[str]:
        node = self._nodes.get(node_id)
        if node is None:
            return self._ERROR_NODE_NOT_FOUND
        if node.node_type == ViewModelNodeType.ROOT:
            return None  # root stays fixed
        node.x = x
        node.y = y
        node.auto_centered = False
        return None

    def rename_node(self, *, node_id: str, new_name: str) -> Optional[str]:
        node = self._nodes.get(node_id)
        if node is None:
            return self._ERROR_NODE_NOT_FOUND
        if not node.renamable:
            return self._ERROR_NODE_NOT_RENAMABLE
        new_name = new_name.strip()
        if " " in new_name:
            return self._ERROR_INVALID_NAME
        if not new_name:
            return self._ERROR_EMPTY_NAME
        if any(other.id != node_id and other.name == new_name for other in self._nodes.values()):
            return self._ERROR_DUPLICATE_NAME
        node.name = new_name
        return None

    def remove_node(self, node_id: str) -> Optional[str]:
        node = self._nodes.get(node_id)
        if node is None:
            return self._ERROR_NODE_NOT_FOUND
        if not node.removable:
            return self._ERROR_NODE_NOT_REMOVABLE
        self._edges = {
            edge_id: edge
            for edge_id, edge in self._edges.items()
            if edge.source_id != node_id and edge.target_id != node_id
        }
        del self._nodes[node_id]
        return None

    # ------------------------------------------------------------------ #
    # Mutations - edges
    # ------------------------------------------------------------------ #

    def add_edge(self, *, source_id: str, target_id: str) -> Optional[str]:
        source = self._nodes.get(source_id)
        target = self._nodes.get(target_id)
        if source is None or target is None:
            return self._ERROR_NODE_NOT_FOUND
        if source_id == target_id:
            return self._ERROR_SELF_LOOP
        if not source.can_have_children:
            return self._ERROR_INVALID_SOURCE
        if target.node_type == ViewModelNodeType.ROOT:
            return self._ERROR_INVALID_TARGET
        if any(edge.source_id == source_id and edge.target_id == target_id for edge in self._edges.values()):
            return self._ERROR_DUPLICATE_EDGE
        if self._creates_cycle(source_id=source_id, target_id=target_id):
            return self._ERROR_SELF_LOOP
        self._connect(source_id=source_id, target_id=target_id)
        return None

    def remove_edge(self, edge_id: str) -> Optional[str]:
        if edge_id not in self._edges:
            return self._ERROR_NODE_NOT_FOUND
        del self._edges[edge_id]
        return None

    def _creates_cycle(self, *, source_id: str, target_id: str) -> bool:
        """Returns True if adding source_id -> target_id would create a cycle."""
        visited: set[str] = set()
        stack = [target_id]
        while stack:
            current = stack.pop()
            if current == source_id:
                return True
            if current in visited:
                continue
            visited.add(current)
            stack.extend(edge.target_id for edge in self._edges.values() if edge.source_id == current)
        return False

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #

    def validate_graph(self) -> str | None:
        """Validates the current nest graph to be a MNL, CNL or NL.

        On success the graph is written to the choice model and becomes the new saved state.
        """
        nest_graph = self._graph_mapper.to_model(nodes=self._nodes, edges=self._edges)
        nest_structure = NestClassifier.classify_nest_graph(nest_graph=nest_graph)
        if nest_structure is not None:
            self._current_choice_model.nest_structure = nest_structure
            self.graph_validated = True
            self._save_snapshot()
            return nest_structure.nest_type.value
        self.graph_validated = False
        return None
