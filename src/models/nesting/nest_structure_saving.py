from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

from src.models.data.alternative_saving import AlternativeMapper, AlternativeModel
from src.models.nesting.nest_graph import AlternativeNode, Edge, NestGraph, NestNode, Node, NodeType, RootNode
from src.models.nesting.nest_structure import (
    CrossedNestStructure,
    MultinomialNestStructure,
    NestStructure,
    NestType,
    SimpleNestStructure,
)


class RootNodeModel(BaseModel):
    id: str
    node_type: Literal[NodeType.ROOT] = NodeType.ROOT


class NestNodeModel(BaseModel):
    id: str
    node_type: Literal[NodeType.NEST] = NodeType.NEST
    nest_name: str


class AlternativeNodeModel(BaseModel):
    id: str
    node_type: Literal[NodeType.ALTERNATIVE] = NodeType.ALTERNATIVE
    alternative: AlternativeModel


NodeModel = Annotated[
    Union[RootNodeModel, NestNodeModel, AlternativeNodeModel],
    Field(discriminator="node_type"),
]


class EdgeModel(BaseModel):
    parent_id: str
    child_id: str
    node_type: NodeType


class NestGraphModel(BaseModel):
    nodes: list[NodeModel] = Field(default_factory=list)
    edges: list[EdgeModel] = Field(default_factory=list)
    root_id: str | None = None


class NestGraphMapper:
    @staticmethod
    def node_to_model(node: Node) -> NodeModel:
        if node.get_type() == NodeType.ROOT:
            return RootNodeModel(id=node.id)
        if isinstance(node, NestNode):
            return NestNodeModel(id=node.id, nest_name=node.nest_name)
        if isinstance(node, AlternativeNode):
            return AlternativeNodeModel(id=node.id, alternative=AlternativeMapper.to_model(node.alternative))
        raise ValueError(f"Unknown node type: {node.get_type()}")

    @staticmethod
    def to_model(graph: NestGraph) -> NestGraphModel:
        nodes_to_serialize: list[Node] = []
        if graph.root is not None:
            nodes_to_serialize.append(graph.root)
        nodes_to_serialize.extend(graph.get_nodes())

        node_models = [NestGraphMapper.node_to_model(node) for node in nodes_to_serialize]
        edge_models = [
            EdgeModel(parent_id=edge.parent.id, child_id=edge.child.id, node_type=edge.node_type)
            for edge in graph.get_edges()
        ]
        root_id = graph.root.id if graph.root is not None else None

        return NestGraphModel(nodes=node_models, edges=edge_models, root_id=root_id)

    @staticmethod
    def model_to_node(model: NodeModel) -> Node:
        if model.node_type == NodeType.ROOT:
            node = RootNode()
        elif model.node_type == NodeType.NEST:
            node = NestNode(nest_name=model.nest_name)
        elif model.node_type == NodeType.ALTERNATIVE:
            node = AlternativeNode(alternative=AlternativeMapper.from_model(model.alternative))
        else:
            raise ValueError(f"Unknown node type: {model.node_type}")
        node.id = model.id
        return node

    @staticmethod
    def from_model(model: NestGraphModel) -> NestGraph:
        graph = NestGraph()
        id_to_node: dict[str, Node] = {}

        for node_model in model.nodes:
            node = NestGraphMapper.model_to_node(node_model)
            id_to_node[node.id] = node
            if not isinstance(node, RootNode):
                graph.add_node(node)

        if model.root_id is not None:
            graph.root = id_to_node[model.root_id]

        for edge_model in model.edges:
            parent = id_to_node[edge_model.parent_id]
            child = id_to_node[edge_model.child_id]
            graph.add_edge(Edge(parent=parent, child=child, node_type=edge_model.node_type))

        return graph


class NestStructureModel(BaseModel):
    nest_type: NestType
    nest_graph: NestGraphModel
    root: RootNodeModel | None = None


class NestStructureMapper:
    """This class maps a nest structure to it's model and vice versa."""

    @staticmethod
    def to_model(nest_structure: NestStructure) -> NestStructureModel | None:
        if nest_structure is None:
            return None
        root_model: RootNodeModel | None = None
        if nest_structure.root is not None:
            root_model = NestGraphMapper.node_to_model(nest_structure.root)
        return NestStructureModel(
            nest_type=nest_structure.nest_type,
            nest_graph=NestGraphMapper.to_model(nest_structure.nest_graph),
            root=root_model,
        )

    @staticmethod
    def from_model(model: NestStructureModel) -> NestStructure | None:
        if model is None:
            return None
        graph = NestGraphMapper.from_model(model.nest_graph)
        cls_by_type: dict[NestType, type[NestStructure]] = {
            NestType.SIMPLE_NEST_STRUCTURE: SimpleNestStructure,
            NestType.CROSSED_NEST_STRUCTURE: CrossedNestStructure,
            NestType.MULTINOMIAL_NEST_STRUCTURE: MultinomialNestStructure,
        }
        return cls_by_type[model.nest_type](nest_graph=graph)
