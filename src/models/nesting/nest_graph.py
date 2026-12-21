import uuid
from abc import ABC, abstractmethod
from enum import Enum

from src.models.data.alternative import Alternative


class NodeType(str, Enum):
    """Enum representing the different node types used in the nest structure."""

    ALTERNATIVE = "alternative"
    """Says, that the node is an alternative-node"""

    NEST = "nest"
    """Says, that the node is a nest-node"""

    ROOT = "root"
    """Says, that the node is a root-node"""


class Node(ABC):
    """Abstract base class for the nodes of the nest structure."""

    def __init__(self):
        self.id: str = str(uuid.uuid4())

    @abstractmethod
    def get_type(self) -> NodeType:
        """Get the type of this node."""

    @abstractmethod
    def get_name(self) -> str:
        """Get the name of this node."""

    def get_save_name(self) -> str:
        """Get the name of this node for the script."""
        return self.get_name()


class NestNode(Node):
    """A node that represents a nest, it will contain different nest and alternative nodes."""

    def __init__(self, nest_name: str):
        super().__init__()
        self.nest_name = nest_name

    def get_type(self) -> NodeType:
        return NodeType.NEST

    def get_name(self) -> str:
        return self.nest_name


class AlternativeNode(Node):
    """A node that represents an alternative in the nest structure. It will always be a leaf of the tree."""

    def __init__(self, alternative: Alternative):
        super().__init__()
        self.alternative = alternative

    def get_type(self) -> NodeType:
        return NodeType.ALTERNATIVE

    def get_name(self) -> str:
        return self.alternative.alias.name

    def get_save_name(self) -> str:
        return self.alternative.alias.save_name


class RootNode(Node):
    """A node that represents the root of the nest structure."""

    def get_type(self) -> NodeType:
        return NodeType.ROOT

    def get_name(self) -> str:
        return "root"


class Edge:
    """A class represents an edge between two nodes.

    Attributes:
    :param parent: The parent node of the edge.
    :param child: The child node of the edge.
    :param node_type: The type of this edge (the child's node_type)
    """

    def __init__(self, parent: Node, child: Node, node_type: NodeType):
        self.parent = parent
        self.child = child
        self.node_type = node_type


class NestGraph:
    """This class will represent the graph created by the user and parsed."""

    def __init__(self):
        self._nodes: list[Node] = []
        self._edges: list[Edge] = []

        self.root: RootNode | None = None
        """The root won't be added to the self._nodes list, to avoid future bugs."""

    def add_node(self, node: Node):
        """Add a node to the graph."""
        if node is not None:
            self._nodes.append(node)

    def add_edge(self, edge: Edge):
        """Add an edge to the graph."""
        if edge is not None:
            self._edges.append(edge)

    def set_root(self, node: RootNode):
        """Set the root of the graph."""
        if node is not None:
            self.root = node

    def get_nodes(self):
        return list(self._nodes)

    def get_edges(self):
        return list(self._edges)
