"""This file will include the classes that are needed for the graph editor in the nesting viewmodel"""

import uuid
from dataclasses import dataclass
from enum import Enum, auto

from src.models.nesting.nest_graph import AlternativeNode, Edge, NestGraph, NestNode, Node, RootNode
from src.viewmodels.model_object_finder import ModelObjectFinder


class ViewModelNodeType(Enum):
    """The type of node inside the nest graph."""

    ROOT = auto()
    NEST = auto()
    ALTERNATIVE = auto()


@dataclass
class GraphNode:
    """Represents a single node (root, nest or alternative) inside the nest graph."""

    id: str
    name: str
    node_type: ViewModelNodeType
    x: float = 40.0
    y: float = 40.0
    auto_centered: bool = False
    """If True, the view is free to ignore x and render this node horizontally centered
    (used for the initial row of alternatives). Sets to False the first time the node
    is manually moved."""

    @property
    def removable(self) -> bool:
        return self.node_type == ViewModelNodeType.NEST

    @property
    def renamable(self) -> bool:
        return self.node_type == ViewModelNodeType.NEST

    @property
    def can_have_children(self) -> bool:
        return self.node_type in (ViewModelNodeType.ROOT, ViewModelNodeType.NEST)


@dataclass
class GraphEdge:
    """Represents a directed edge between two nodes of the nest graph."""

    id: str
    source_id: str
    target_id: str


class GraphMapper:
    """This class will be used to map user-created front-end Graph to its equivalent model version in both directions"""

    _ROOT_ID = "root"
    _ROOT_Y = 20.0
    _ROW_HEIGHT = 150.0
    _LEAF_SPACING = 150.0

    def __init__(self, model_object_finder: ModelObjectFinder):
        self._model_object_finder = model_object_finder

    def to_model(self, nodes: dict[str, GraphNode], edges: dict[str, GraphEdge]) -> NestGraph:
        """This class converts viewmodels graph to the models graph."""
        model_graph = NestGraph()
        model_nodes = self._convert_nodes_to_model(nodes=nodes, model_graph=model_graph)

        if model_graph.root is None:
            raise AssertionError(
                "Graph mapping invariant violated: no ROOT node found. " "This should be prevented by the UI."
            )

        self._convert_edges_to_model(edges=edges, model_nodes=model_nodes, model_graph=model_graph)

        return model_graph

    def _convert_nodes_to_model(self, nodes, model_graph) -> dict[str, Node]:
        model_nodes: dict[str, Node] = {}
        for node in nodes.values():
            match node.node_type:
                case ViewModelNodeType.ROOT:
                    if model_graph.root is not None:
                        raise AssertionError(
                            "Graph mapping invariant violated: multiple ROOT nodes found. "
                            "This should be prevented by the UI."
                        )
                    model_root = RootNode()
                    model_graph.set_root(node=model_root)
                    model_nodes[node.id] = model_root

                case ViewModelNodeType.NEST:
                    model_nest_node = NestNode(nest_name=node.name)
                    model_graph.add_node(node=model_nest_node)
                    model_nodes[node.id] = model_nest_node

                case ViewModelNodeType.ALTERNATIVE:
                    alternative = self._model_object_finder.find_alternative_by_name(node.name)
                    model_alt_node = AlternativeNode(alternative=alternative)
                    model_graph.add_node(node=model_alt_node)
                    model_nodes[node.id] = model_alt_node

        return model_nodes

    @staticmethod
    def _convert_edges_to_model(edges, model_nodes, model_graph):
        for edge in edges.values():
            model_parent = model_nodes[edge.source_id]
            model_child = model_nodes[edge.target_id]
            if model_parent is not None and model_child is not None:
                model_edge = Edge(parent=model_parent, child=model_child, node_type=model_child.get_type())
                model_graph.add_edge(edge=model_edge)

    def from_model(self, nest_graph: NestGraph) -> tuple[dict[str, GraphNode], dict[str, GraphEdge]]:
        """This method converts the nest graph from the model into its viewmodel version with initial values."""
        if nest_graph.root is None:
            return {}, {}

        children = self._build_children_map(nest_graph)
        node_ids = self._assign_ids(nest_graph)

        depths = self._compute_depths(nest_graph.root, children)
        x_positions = self._compute_x_positions(nest_graph.root, children)
        self._resolve_x_collisions(depths=depths, x_positions=x_positions)

        graph_nodes = self._build_graph_nodes(
            nest_graph=nest_graph, node_ids=node_ids, x_positions=x_positions, depths=depths
        )
        graph_edges = self._build_graph_edges(nest_graph=nest_graph, node_ids=node_ids)

        return graph_nodes, graph_edges

    @staticmethod
    def _build_children_map(nest_graph: NestGraph) -> dict[Node, list[Node]]:
        children: dict[Node, list[Node]] = {}
        for edge in nest_graph.get_edges():
            children.setdefault(edge.parent, []).append(edge.child)
        return children

    def _assign_ids(self, nest_graph: NestGraph) -> dict[Node, str]:
        node_ids: dict[Node, str] = {nest_graph.root: self._ROOT_ID}
        for node in nest_graph.get_nodes():
            if isinstance(node, AlternativeNode):
                node_ids[node] = f"alternative-{node.alternative.alias.name}"
            elif isinstance(node, NestNode):
                node_ids[node] = str(uuid.uuid4())
        return node_ids

    @staticmethod
    def _compute_depths(root: Node, children: dict[Node, list[Node]]) -> dict[Node, int]:
        depths: dict[Node, int] = {root: 0}
        queue = [root]
        i = 0
        while i < len(queue):
            current = queue[i]
            i += 1
            for child in children.get(current, []):
                if child not in depths:
                    depths[child] = depths[current] + 1
                    queue.append(child)
        return depths

    def _compute_x_positions(self, root: Node, children: dict[Node, list[Node]]) -> dict[Node, float]:
        leaves: list[Node] = []

        def collect_leaves(node: Node):
            node_children = children.get(node, [])
            if not node_children:
                leaves.append(node)
                return
            for child in node_children:
                collect_leaves(child)

        collect_leaves(root)

        start_x = -(len(leaves) - 1) * self._LEAF_SPACING / 2
        x_positions: dict[Node, float] = {leaf: start_x + i * self._LEAF_SPACING for i, leaf in enumerate(leaves)}

        def compute_x(node: Node) -> float:
            if node in x_positions:
                return x_positions[node]
            node_children = children.get(node, [])
            child_xs = [compute_x(child) for child in node_children]
            x = sum(child_xs) / len(child_xs) if child_xs else 0.0
            x_positions[node] = x
            return x

        compute_x(root)
        return x_positions

    def _y_for_depth(self, depth: int) -> float:
        return self._ROOT_Y + self._ROW_HEIGHT * depth

    def _build_graph_nodes(self, *, nest_graph, node_ids, x_positions, depths) -> dict[str, GraphNode]:
        graph_nodes: dict[str, GraphNode] = {}
        for node, node_id in node_ids.items():
            if node is nest_graph.root:
                node_type, name = ViewModelNodeType.ROOT, "Root"
            elif isinstance(node, NestNode):
                node_type, name = ViewModelNodeType.NEST, node.nest_name
            else:
                node_type, name = ViewModelNodeType.ALTERNATIVE, node.alternative.alias.name

            graph_nodes[node_id] = GraphNode(
                id=node_id,
                name=name,
                node_type=node_type,
                x=x_positions.get(node, 0.0),
                y=self._y_for_depth(depths.get(node, 0)),
                auto_centered=True,
            )
        return graph_nodes

    @staticmethod
    def _build_graph_edges(*, nest_graph, node_ids) -> dict[str, GraphEdge]:
        graph_edges: dict[str, GraphEdge] = {}
        for edge in nest_graph.get_edges():
            source_id = node_ids.get(edge.parent)
            target_id = node_ids.get(edge.child)
            if source_id is None or target_id is None:
                continue
            graph_edge = GraphEdge(id=str(uuid.uuid4()), source_id=source_id, target_id=target_id)
            graph_edges[graph_edge.id] = graph_edge
        return graph_edges

    def _resolve_x_collisions(self, *, depths: dict[Node, int], x_positions: dict[Node, float]) -> None:
        """Ensures no two nodes at the same depth end up at (near-)identical x positions.

        This can otherwise happen in cross-nested graphs: a node reachable from root via
        multiple paths is assigned a single BFS depth, and a nest whose only child is that
        node inherits its exact x position (since a parent's x is the average of its
        children's x). Without this pass, the nest would render directly on top of the node.
        """
        by_depth: dict[int, list[Node]] = {}
        for node, depth in depths.items():
            by_depth.setdefault(depth, []).append(node)

        for nodes_at_depth in by_depth.values():
            nodes_at_depth.sort(key=lambda n: x_positions.get(n, 0.0))
            prev_x: float | None = None
            for node in nodes_at_depth:
                x = x_positions[node]
                if prev_x is not None and x - prev_x < self._LEAF_SPACING:
                    x = prev_x + self._LEAF_SPACING
                    x_positions[node] = x
                prev_x = x
