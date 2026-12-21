from src.models.nesting.nest_graph import Edge, NestGraph, Node, NodeType, RootNode
from src.models.nesting.nest_structure import (
    CrossedNestStructure,
    MultinomialNestStructure,
    NestStructure,
    SimpleNestStructure,
)


class NestClassifier:
    """This class will be used to classify given nest structure as simple (NL), crossed (CNL) or multinomial (MNL).

    It will be used to find out, what type of structure did the user give,
    so the correct Apollo-script can be generated later. This method will validate the given nest structure,
    by checking if the lambda or/and alpha parameters are well-defined.
    """

    @staticmethod
    def classify_nest_graph(nest_graph: NestGraph) -> NestStructure | None:
        """This method will classify given nest structure as simple or crossed and create the correct object.

        Args:
            nest_graph (NestGraph): user defined nest structure
        Returns:
            Correct object if CNL, NL or MNL. None if the Graph is not Valid.
        """
        nodes = nest_graph.get_nodes()
        edges = nest_graph.get_edges()
        root = nest_graph.root

        if not NestClassifier._basic_check(nodes, edges, root):
            return None

        if NestClassifier._check_mnl(nodes, edges, root):
            return MultinomialNestStructure(nest_graph=nest_graph)

        if NestClassifier._check_nl(nodes, edges, root):
            return SimpleNestStructure(nest_graph=nest_graph)

        if NestClassifier._check_cnl(edges, root):
            return CrossedNestStructure(nest_graph=nest_graph)

        return None

    @staticmethod
    def _basic_check(nodes: list[Node], edges: list[Edge], root: RootNode | None) -> bool:
        if root is None:
            return False

        nodes_with_parent = {edge.child for edge in edges}

        nodes_with_kids = {edge.parent for edge in edges}

        for node in nodes:
            is_root = node is root
            is_leaf = node.get_type() == NodeType.ALTERNATIVE

            has_parent = node in nodes_with_parent
            if is_root and has_parent:
                return False
            if not is_root and not has_parent:
                return False

            has_kids = node in nodes_with_kids
            if is_leaf and has_kids:
                return False
            if not is_leaf and not has_kids:
                return False

        return True

    @staticmethod
    def _check_mnl(nodes: list[Node], edges: list[Edge], root: RootNode | None) -> bool:
        """This method checks, if the given graph is a correct multinomial nest structure.
        For the MNL:
            1. There should be no nests in the graph
            2. All edges should go from the root to the alternative
            3. There should be no crossing.
        """
        if root is None:
            return False

        used_nodes: dict[Node, bool] = {}
        for node in nodes:
            if node.get_type() == NodeType.NEST:
                return False
            used_nodes[node] = False

        for edge in edges:
            if edge.parent.get_type() != NodeType.ROOT and edge.child.get_type() != NodeType.ALTERNATIVE:
                return False
            if edge.child == root:
                return False
            if not used_nodes[edge.child]:
                used_nodes[edge.child] = True
            else:
                return False

        return True

    @staticmethod
    def _check_nl(nodes: list[Node], edges: list[Edge], root: RootNode | None) -> bool:
        """This method checks, if the given graph is a correct simple nest structure.
        For the NL there should be no crossing.
        """

        if root is None:
            return False

        used_nodes: dict[Node, bool] = {}
        for node in nodes:
            used_nodes[node] = False

        for edge in edges:
            if not used_nodes[edge.child]:
                used_nodes[edge.child] = True
            else:
                return False

            if edge.child == root:
                return False

        return True

    @staticmethod
    def _check_cnl(edges: list[Edge], root: RootNode | None) -> bool:
        """This method checks, if the given graph is a correct crossed-nested structure."""
        if root is None:
            return False

        for edge in edges:
            if edge.child == root:
                return False

        return True
