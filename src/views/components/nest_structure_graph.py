from html import escape

from nicegui import ui

from src.viewmodels.graph_editor import ViewModelNodeType
from src.viewmodels.results.nest_graph import NestGraphLayout


class NestStructureGraph:
    """A read-only picture of the nest structure of a choice model (no dragging, no editing)."""

    _TITLE = "Nest structure"
    _MARKER_ID = "nest-result-arrow"

    def __init__(self, layout: NestGraphLayout):
        self._layout = layout

    def render(self):
        layout = self._layout

        with ui.card().classes("settings-card !w-auto flex-initial min-w-0 max-w-full"):
            with ui.row().classes("items-baseline gap-2"):
                ui.label(self._TITLE).classes("text-l")
                if layout.structure_type:
                    ui.label(layout.structure_type).classes("text-sm text-app-primary-grey")
            with ui.element("div").classes("overflow-auto max-w-full mt-2"):
                ui.html(self._build_svg(), sanitize=False)

    def _build_svg(self) -> str:
        layout = self._layout
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{layout.width:.0f}" height="{layout.height:.0f}" '
            f'viewBox="0 0 {layout.width:.0f} {layout.height:.0f}" style="font-family: inherit;">',
            f'<defs><marker id="{self._MARKER_ID}" markerWidth="8" markerHeight="8" refX="7" refY="3" '
            'orient="auto"><path d="M0,0 L0,6 L8,3 z" fill="#000000" /></marker></defs>',
        ]

        for edge in layout.edges:
            parts.append(
                f'<line x1="{edge.x1:.1f}" y1="{edge.y1:.1f}" x2="{edge.x2:.1f}" y2="{edge.y2:.1f}" '
                f'stroke="#000000" stroke-width="1.5" marker-end="url(#{self._MARKER_ID})" />'
            )

        for node in layout.nodes:
            left, top = node.x - node.width / 2, node.y - node.height / 2
            if node.node_type == ViewModelNodeType.ROOT:
                parts.append(f'<circle cx="{node.x:.1f}" cy="{node.y:.1f}" r="{node.width / 2:.1f}" fill="#000000" />')
                continue

            radius = 5 if node.node_type == ViewModelNodeType.NEST else node.height / 2
            parts.append(
                f'<rect x="{left:.1f}" y="{top:.1f}" width="{node.width:.1f}" height="{node.height:.1f}" '
                f'rx="{radius:.1f}" fill="#ffffff" stroke="#000000" stroke-width="1.5" />'
            )
            parts.append(
                f'<text x="{node.x:.1f}" y="{node.y:.1f}" text-anchor="middle" dominant-baseline="central" '
                f'font-size="12" font-weight="500" fill="#000000">{escape(node.label)}</text>'
            )

        parts.append("</svg>")
        return "".join(parts)
