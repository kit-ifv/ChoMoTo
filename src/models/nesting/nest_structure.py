from abc import ABC
from enum import Enum

from src.models.data.alternative import Alternative
from src.models.nesting.nest_graph import AlternativeNode, Edge, NestGraph, NestNode, Node, NodeType, RootNode


class NestType(Enum):
    CROSSED_NEST_STRUCTURE = "CNL"
    SIMPLE_NEST_STRUCTURE = "NL"
    MULTINOMIAL_NEST_STRUCTURE = "MNL"


class NestStructure(ABC):
    """This abstract class represents as a parent class for nest structure of the discrete choice model.
    We will differ between SimpleNestStructure (NL) and CrossedNestStructure (CNL).
    This class contains everything, that the both structures have in common."""

    def __init__(self, nest_type: NestType, nest_graph: NestGraph, root: Node | None):
        self.nest_type = nest_type
        self.nest_graph = nest_graph
        self.root = root

    @property
    def get_nests(self) -> list[NestNode]:
        nests: list[NestNode] = []
        for node in self.nest_graph.get_nodes():
            if node.get_type() == NodeType.NEST:
                nests.append(node)

        return nests

    def get_str_children_of(self, parent: Node) -> list[str]:
        children: list[str] = []
        for edge in self.nest_graph.get_edges():
            if edge.parent == parent:
                children.append(edge.child.get_save_name())

        return children


class SimpleNestStructure(NestStructure):
    """This class represents a simple nest structure (NL).

    In this structure one alternative node can be assigned to exactly one nest at the same time."""

    def __init__(self, nest_graph: NestGraph):
        super().__init__(nest_type=NestType.SIMPLE_NEST_STRUCTURE, nest_graph=nest_graph, root=nest_graph.root)

    @staticmethod
    def create_initial_mnl(alternatives: list[Alternative]):
        """This method creates an initial multinomial nest structure (MNL) with single edges to all alternatives."""
        nest_graph: NestGraph = NestGraph()
        root = RootNode()
        nest_graph.root = root

        for alternative in alternatives:
            alternative_node = AlternativeNode(alternative=alternative)
            nest_graph.add_node(alternative_node)
            nest_graph.add_edge(Edge(parent=root, child=alternative_node, node_type=NodeType.ALTERNATIVE))

        return SimpleNestStructure(nest_graph=nest_graph)


class CrossedNestStructure(NestStructure):
    """This class represents a crossed nest structure (CNL).

    In this structure one alternative node can be assigned to more than one nest at the same time."""

    def __init__(self, nest_graph: NestGraph):
        super().__init__(nest_type=NestType.CROSSED_NEST_STRUCTURE, nest_graph=nest_graph, root=nest_graph.root)


class MultinomialNestStructure(NestStructure):
    """This class represents a multinomial nest structure (MNL).

    It is the simplest choice model structure that does not need any special formatting in Apollo."""

    def __init__(self, nest_graph: NestGraph):
        super().__init__(nest_type=NestType.MULTINOMIAL_NEST_STRUCTURE, nest_graph=nest_graph, root=nest_graph.root)
