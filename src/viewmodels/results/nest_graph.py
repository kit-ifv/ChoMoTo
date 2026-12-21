from dataclasses import dataclass, field

from src.viewmodels.graph_editor import GraphEdge, GraphNode, ViewModelNodeType

_PADDING = 8
_H_GAP = 12
_V_GAP = 50

_ROOT_SIZE = 14
_NEST_HEIGHT = 28
_NEST_MIN_WIDTH = 70
_NEST_CHAR_WIDTH = 7.5
_NEST_PADDING = 24
_ALT_HEIGHT = 26
_ALT_MIN_WIDTH = 44
_ALT_CHAR_WIDTH = 6.8
_ALT_PADDING = 22


@dataclass(frozen=True)
class NestGraphNode:
    """A positioned node. x/y is the center of the node in canvas pixels."""

    label: str
    node_type: ViewModelNodeType
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class NestGraphEdge:
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(frozen=True)
class NestGraphLayout:
    """A ready-to-draw, read-only nest structure graph."""

    structure_type: str = ""
    width: float = 0.0
    height: float = 0.0
    nodes: list[NestGraphNode] = field(default_factory=list)
    edges: list[NestGraphEdge] = field(default_factory=list)


def _node_size(node: GraphNode) -> tuple[float, float]:
    if node.node_type == ViewModelNodeType.ROOT:
        return _ROOT_SIZE, _ROOT_SIZE
    if node.node_type == ViewModelNodeType.NEST:
        return max(_NEST_MIN_WIDTH, len(node.name) * _NEST_CHAR_WIDTH + _NEST_PADDING), _NEST_HEIGHT
    return max(_ALT_MIN_WIDTH, len(node.name) * _ALT_CHAR_WIDTH + _ALT_PADDING), _ALT_HEIGHT


def build_nest_graph_layout(
    nodes: list[GraphNode], edges: list[GraphEdge], structure_type: str = ""
) -> NestGraphLayout:
    """Lays the graph out as a top-down tree: root on top, nests in the middle, alternatives at the bottom.

    The canvas positions of the nest page are ignored on purpose, the layout is computed from the connections only.
    """
    by_id = {node.id: node for node in nodes}
    root = next((n for n in nodes if n.node_type == ViewModelNodeType.ROOT), None)
    if root is None:
        return NestGraphLayout(structure_type=structure_type)

    children: dict[str, list[str]] = {node.id: [] for node in nodes}
    for edge in edges:
        if edge.source_id in by_id and edge.target_id in by_id:
            children[edge.source_id].append(edge.target_id)

    sizes = {node.id: _node_size(node) for node in nodes}

    # Depth = longest path from the root, so a nest is always above everything it contains.
    depth: dict[str, int] = {}

    def assign_depth(node_id: str, level: int):
        if depth.get(node_id, -1) >= level:
            return
        depth[node_id] = level
        for child_id in children[node_id]:
            assign_depth(child_id, level + 1)

    assign_depth(root.id, 0)

    nests = [n for n in nodes if n.node_type == ViewModelNodeType.NEST]
    alternatives = [n for n in nodes if n.node_type == ViewModelNodeType.ALTERNATIVE]
    for nest in nests:
        depth.setdefault(nest.id, 1)
    bottom_level = max((depth[n.id] for n in nests), default=0) + 1
    for alt in alternatives:
        depth[alt.id] = bottom_level  # all alternatives share the bottom row

    # Alternatives left to right, in the order a depth-first walk from the root reaches them.
    alt_order: list[str] = []
    seen: set[str] = set()

    def walk(node_id: str):
        if node_id in seen:
            return
        seen.add(node_id)
        if by_id[node_id].node_type == ViewModelNodeType.ALTERNATIVE:
            alt_order.append(node_id)
        for child_id in children[node_id]:
            walk(child_id)

    walk(root.id)
    alt_order += [a.id for a in alternatives if a.id not in seen]

    center_x: dict[str, float] = {}
    cursor = 0.0
    for alt_id in alt_order:
        width = sizes[alt_id][0]
        center_x[alt_id] = cursor + width / 2
        cursor += width + _H_GAP

    def place_parents(level: int, level_nodes: list[GraphNode]):
        for node in level_nodes:
            placed = [center_x[c] for c in children[node.id] if c in center_x]
            if placed:
                center_x[node.id] = sum(placed) / len(placed)
            else:  # empty nest: park it at the end of the row
                center_x[node.id] = cursor + sizes[node.id][0] / 2

        # Keep nodes of the same row from overlapping.
        right_edge = float("-inf")
        for node in sorted(level_nodes, key=lambda n: center_x[n.id]):
            width = sizes[node.id][0]
            left = max(center_x[node.id] - width / 2, right_edge + _H_GAP)
            center_x[node.id] = left + width / 2
            right_edge = left + width

    for level in range(bottom_level - 1, 0, -1):
        place_parents(level, [n for n in nests if depth[n.id] == level])
    place_parents(0, [root])

    shift = _PADDING - min(center_x[n.id] - sizes[n.id][0] / 2 for n in nodes if n.id in center_x)
    max_height = max(h for _, h in sizes.values())

    def center_y(node_id: str) -> float:
        return _PADDING + max_height / 2 + depth[node_id] * _V_GAP

    graph_nodes = []
    positions: dict[str, tuple[float, float]] = {}
    for node in nodes:
        if node.id not in center_x:
            continue
        x, y = center_x[node.id] + shift, center_y(node.id)
        width, height = sizes[node.id]
        positions[node.id] = (x, y)
        graph_nodes.append(NestGraphNode(node.name, node.node_type, x, y, width, height))

    graph_edges = []
    for edge in edges:
        if edge.source_id not in positions or edge.target_id not in positions:
            continue
        sx, sy = positions[edge.source_id]
        tx, ty = positions[edge.target_id]
        graph_edges.append(NestGraphEdge(sx, sy + sizes[edge.source_id][1] / 2, tx, ty - sizes[edge.target_id][1] / 2))

    width = max(x + sizes[node_id][0] / 2 for node_id, (x, _) in positions.items()) + _PADDING
    height = _PADDING * 2 + max_height + bottom_level * _V_GAP
    return NestGraphLayout(structure_type, width, height, graph_nodes, graph_edges)
