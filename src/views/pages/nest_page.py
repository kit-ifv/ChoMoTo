import re

from nicegui import ui

from src.viewmodels.graph_editor import ViewModelNodeType
from src.viewmodels.pages.nest_view_model import NestingViewModel
from src.views.pages.navigable_page import NavigablePage

_ROOT_SIZE = 28
_ALTERNATIVE_SIZE = 56

_NEST_SIZE = 110
_NEST_MIN_WIDTH = 110
_NEST_CHAR_WIDTH = 9
_NEST_PADDING = 40

_ALT_MIN_WIDTH = 56
_ALT_CHAR_WIDTH = 8
_ALT_PADDING = 28

_ROOT_TOP_OFFSET = 14

_CANVAS_DOM_ID = "nest-canvas"

_BLACK_BUTTON_PROPS = "flat dense round color=black"

# While a connection is being drawn, every child of a node ignores the pointer, so a click anywhere
# inside the node box (label, buttons, empty space) lands on the node itself.
_LINK_MODE_CLASSES = " [&_*]:!pointer-events-none"


class NestingPage(NavigablePage):
    _PAGE_NAME = "Nest Structure"
    _PAGE_DESCRIPTION = "Create a nest structure for your Discrete Choice Model"
    _PAGE_HELP = (
        "Build the nest structure of your discrete choice model as a graph.\n\n"
        "1. Add nests: drag the 'Nest' element onto the canvas or click it to place it at a free spot. "
        "Double-click a nest name to rename it.\n"
        "2. Connect nodes: click the link icon on the root or a nest, then click the node you want to "
        "connect it to. Connections can be deleted via the bin icon on the connection or in the list on "
        "the left.\n"
        "3. Move nests by dragging them on the canvas.\n"
        "4. Click 'Validate Graph' to check and save the structure. Unvalidated changes WON'T be applied "
        "when you leave the page; 'Reset' restores the last saved version.\n\n"
        "To go further: Validate correctly a graph."
    )

    _NEW_NEST_SENTINEL = "__new_nest__"

    def __init__(self, view_model: NestingViewModel):
        self.view_model: NestingViewModel = view_model
        self.active_alternative = None
        self._dragged: str | None = None
        self._link_source: str | None = None
        self._canvas = None
        self._canvas_width = 900
        super().__init__()

    # ------------------------------------------------------------------ #
    # Unsaved-changes guard
    # ------------------------------------------------------------------ #
    # NOTE: these two methods are the only places that talk to the viewmodel about "saved state".
    # The viewmodel needs:
    #   - has_unsaved_changes() -> bool   (current graph differs from the last validated/saved one)
    #   - reset_to_saved() -> None        (restore the last validated/saved graph)

    def _is_dirty(self) -> bool:
        return bool(self.view_model.has_unsaved_changes())

    def can_leave(self) -> bool:
        """Navigation hook: the Next button and the side list must call this before leaving the page."""
        if self._is_dirty():
            ui.notify(
                "You have unsaved changes. Validate the graph or reset it before leaving this page.",
                type="warning",
            )
            return False
        return True

    def create_ui(self):
        self.view_model.on_graph_changed.append(self._on_graph_changed)
        ui.context.client.on_disconnect(lambda: self.view_model.on_graph_changed.remove(self._on_graph_changed))

        with ui.element("div").classes("w-full flex flex-row gap-4 mt-4"):
            self._create_menu()
            with ui.column().classes("flex-1 items-center gap-2"):
                self._create_canvas()
                self._render_status()
                with ui.row().classes("gap-2"):
                    ui.button("Reset", on_click=self._on_reset).props("outline color=black")
                    ui.button("Validate Graph", on_click=self._on_validate).props("color=black").classes("text-white")

    @ui.refreshable
    def _render_status(self):
        if self._is_dirty():
            with ui.row().classes("w-full items-center justify-center gap-3 rounded bg-red-600 text-white px-4 py-3"):
                ui.icon("warning").classes("text-3xl")
                with ui.column().classes("gap-0"):
                    ui.label("WARNING: You have unvalidated changes!").classes("text-lg font-bold")
                    ui.label(
                        "They will NOT be applied if you leave this page. "
                        "Click 'Validate Graph' to keep them or 'Reset' to discard them."
                    ).classes("text-sm")

    # ------------------------------------------------------------------ #
    # Menu (left panel)
    # ------------------------------------------------------------------ #

    def _create_menu(self):
        with ui.card().classes("w-56 flex-none"):
            ui.label("Elements").classes("font-bold")
            ui.label("Drag a nest onto the canvas, or click it to add one at a free spot.").classes(
                "text-xs text-app-primary-grey"
            )
            with ui.element("div").classes(
                "w-full flex items-center justify-center gap-2 cursor-move rounded bg-black text-white "
                "py-2 mt-2 select-none"
            ).props("draggable").on("dragstart", self._start_template_drag).on(
                "click", self._add_nest_at_free_position
            ):
                ui.icon("crop_square").classes("mr-1")
                ui.label("Nest")

            ui.separator().classes("my-3")
            ui.label("Connections").classes("font-bold")
            ui.label("Click the link icon on a root/nest, then click the node you want to connect it to.").classes(
                "text-xs text-app-primary-grey mb-1"
            )
            self._render_edge_list()

    @ui.refreshable
    def _render_edge_list(self):
        edges = self.view_model.edges
        if not edges:
            ui.label("No connections yet.").classes("text-xs text-app-primary-grey")
            return
        for edge in edges:
            with ui.row().classes("items-center justify-between w-full no-wrap"):
                ui.label(
                    f"{self.view_model.node_label(edge.source_id)} → " f"{self.view_model.node_label(edge.target_id)}"
                ).classes("text-xs")
                ui.button(icon="delete", on_click=lambda e, edge_id=edge.id: self._on_remove_edge(edge_id)).props(
                    _BLACK_BUTTON_PROPS + " size=sm"
                )

    # ------------------------------------------------------------------ #
    # Canvas (right panel)
    # ------------------------------------------------------------------ #

    def _create_canvas(self):
        with ui.element("div").props(f"id={_CANVAS_DOM_ID}").classes(
            "relative w-full border rounded bg-app-primary-grey/5"
        ).style("height: 520px; overflow: auto;").on("dragover.prevent", lambda: None).on(
            "drop.prevent", self._handle_canvas_drop, ["clientX", "clientY"]
        ) as canvas:
            self._canvas = canvas
            self._render_canvas()

    @ui.refreshable
    def _render_canvas(self):
        ui.html(self._build_edges_svg(), sanitize=False).style(
            "position:absolute; left:0; top:0; width:100%; height:100%; pointer-events:none;"
        )
        for node in self.view_model.nodes:
            self._render_node(node)
        for edge in self.view_model.edges:
            self._render_edge_bin(edge)

    def _edge_endpoints(self, edge) -> tuple[float, float, float, float] | None:
        source = self.view_model.get_node(edge.source_id)
        target = self.view_model.get_node(edge.target_id)

        if source is None or target is None:
            return None

        _, source_h = self._node_dimensions(source)

        x1 = self._node_center_x(source)
        y1 = self._node_top(source) + source_h
        x2 = self._node_center_x(target)
        y2 = self._node_top(target)
        return x1, y1, x2, y2

    def _render_edge_bin(self, edge):
        points = self._edge_endpoints(edge)
        if points is None:
            return
        x1, y1, x2, y2 = points
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2

        ui.button(icon="delete", on_click=lambda e, edge_id=edge.id: self._on_remove_edge(edge_id)).props(
            "round dense unelevated size=xs color=white text-color=black"
        ).classes("border border-black").style(
            f"position:absolute; left:{mid_x}px; top:{mid_y}px; transform:translate(-50%, -50%); z-index:5;"
        ).tooltip(
            "Delete connection"
        )

    @staticmethod
    def _node_dimensions(node) -> tuple[int, int]:
        if node.node_type == ViewModelNodeType.ROOT:
            return _ROOT_SIZE, _ROOT_SIZE
        if node.node_type == ViewModelNodeType.NEST:
            width = max(_NEST_MIN_WIDTH, len(node.name) * _NEST_CHAR_WIDTH + _NEST_PADDING)
            return width, _NEST_SIZE
        width = max(_ALT_MIN_WIDTH, len(node.name) * _ALT_CHAR_WIDTH + _ALT_PADDING)
        return width, _ALTERNATIVE_SIZE

    def _node_left(self, node) -> float:
        width, _ = self._node_dimensions(node)

        if node.node_type == ViewModelNodeType.ROOT:
            return self._canvas_width / 2 - width / 2

        if node.auto_centered:
            return self._canvas_width / 2 + node.x - width / 2

        return node.x

    def _node_center_x(self, node) -> float:
        width, _ = self._node_dimensions(node)
        return self._node_left(node) + width / 2

    def _render_node(self, node):
        width, height = self._node_dimensions(node)
        left = self._node_left(node)

        style = f"position:absolute; " f"left:{left}px; " f"top:{node.y}px; " f"width:{width}px; " f"height:{height}px;"
        classes = "flex flex-col items-center justify-center text-center select-none "

        if node.node_type == ViewModelNodeType.ROOT:
            classes += "rounded-full bg-black text-white shadow"
        elif node.node_type == ViewModelNodeType.NEST:
            classes += "rounded-md border-2 border-black bg-white cursor-move shadow"
        else:  # ALTERNATIVE
            classes += "rounded-full border-2 border-black bg-white shadow"

        if self._link_source == node.id:
            classes += " ring-2 ring-offset-1 ring-orange-400"

        if self._link_source is not None:
            classes += _LINK_MODE_CLASSES

        element = ui.element("div").classes(classes).style(style)
        element.on("click.stop", lambda e, node_id=node.id: self._on_node_click(node_id))

        if node.node_type != ViewModelNodeType.ROOT:
            element.props("draggable")
            element.on("dragstart", lambda e, node_id=node.id: self._start_node_drag(node_id))

        with element:
            if node.node_type == ViewModelNodeType.ROOT:
                pass
            elif node.renamable:
                self._render_editable_label(node)
            else:
                ui.label(node.name).classes("text-sm font-medium px-1 whitespace-nowrap")

            if node.can_have_children or node.removable:
                with ui.row().classes("gap-0"):
                    if node.can_have_children:
                        ui.button(icon="link", on_click=lambda e, node_id=node.id: self._on_start_link(node_id)).props(
                            _BLACK_BUTTON_PROPS + " size=sm"
                        ).on("click.stop", lambda e: None).tooltip("Connect to another node")
                    if node.removable:
                        ui.button(
                            icon="delete", on_click=lambda e, node_id=node.id: self._on_remove_node(node_id)
                        ).props(_BLACK_BUTTON_PROPS + " size=sm").on("click.stop", lambda e: None).tooltip("Remove")

    def _render_editable_label(self, node):
        with ui.element("div").on("click.stop", lambda e: None):
            label = ui.label(node.name).classes("text-sm font-medium cursor-text px-1")
            input_field = ui.input(value=node.name).classes("text-sm").props("dense")
            input_field.set_visibility(False)

            def start_edit():
                input_field.value = node.name
                label.set_visibility(False)
                input_field.set_visibility(True)

            def commit_edit():
                new_name = input_field.value

                if not re.fullmatch(r"[A-Za-z0-9_]+", new_name or ""):
                    ui.notify(
                        "Name can only contain letters and numbers (no spaces or special characters).",
                        type="negative",
                    )
                    return  # keep editing open, don't commit

                error = self.view_model.rename_node(node_id=node.id, new_name=new_name)
                if error:
                    ui.notify(error, type="negative")
                    return  # keep editing open on backend error too

                label.set_visibility(True)
                input_field.set_visibility(False)
                self._refresh_all()

            label.on("dblclick", start_edit)
            input_field.on("keydown.enter", commit_edit)
            input_field.on("blur", commit_edit)

    def _node_top(self, node) -> float:
        if node.node_type == ViewModelNodeType.ROOT:
            return _ROOT_TOP_OFFSET
        return node.y

    def _build_edges_svg(self) -> str:
        lines = []

        for edge in self.view_model.edges:
            points = self._edge_endpoints(edge)
            if points is None:
                continue
            x1, y1, x2, y2 = points

            lines.append(
                f'<line x1="{x1}" y1="{y1}" '
                f'x2="{x2}" y2="{y2}" '
                f'stroke="#000000" stroke-width="2" '
                f'marker-end="url(#arrow)" />'
            )

        return (
            '<svg width="100%" height="100%">'
            "<defs>"
            '<marker id="arrow" markerWidth="10" markerHeight="10" '
            'refX="8" refY="3" orient="auto">'
            '<path d="M0,0 L0,6 L9,3 z" fill="#000000" />'
            "</marker>"
            "</defs>" + "".join(lines) + "</svg>"
        )

    # ------------------------------------------------------------------ #
    # Event handlers
    # ------------------------------------------------------------------ #

    def _refresh_all(self):
        self._render_canvas.refresh()
        self._render_edge_list.refresh()
        self._render_status.refresh()

    def _start_template_drag(self):
        self._dragged = self._NEW_NEST_SENTINEL

    def _start_node_drag(self, node_id: str):
        self._dragged = node_id

    def _rect_for_node(self, node) -> tuple[float, float, float, float]:
        width, height = self._node_dimensions(node)
        return self._node_left(node), self._node_top(node), width, height

    @staticmethod
    def _rects_overlap(a, b) -> bool:
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah

    def _has_collision(self, *, x: float, y: float, width: float, height: float) -> bool:
        candidate = (x, y, width, height)
        return any(self._rects_overlap(candidate, self._rect_for_node(node)) for node in self.view_model.nodes)

    async def _add_nest_at_free_position(self):
        rect = await ui.run_javascript(
            f"""
            (() => {{
                const r = document.getElementById('{_CANVAS_DOM_ID}').getBoundingClientRect();
                return {{ width: r.width }};
            }})()
            """
        )
        self._canvas_width = rect["width"]
        width, height = _NEST_MIN_WIDTH, _NEST_SIZE

        x = rect["width"] / 2 - width / 2
        y = 140.0
        step = width + 20

        while self._has_collision(x=x, y=y, width=width, height=height):
            x += step
            if x > rect["width"] - width:
                x = rect["width"] / 2 - width / 2
                y += height + 20

        self.view_model.add_nest_node(x=x, y=y)
        self._refresh_all()

    async def _handle_canvas_drop(self, e):
        client_x = (e.args or {}).get("clientX", 0)
        client_y = (e.args or {}).get("clientY", 0)

        rect = await ui.run_javascript(
            f"""
            (() => {{
                const el = document.getElementById('{_CANVAS_DOM_ID}');
                const r = el.getBoundingClientRect();
                return {{left: r.left, top: r.top, width: r.width, height: r.height}};
            }})()
            """
        )
        self._canvas_width = rect["width"]
        x = client_x - rect["left"]
        y = client_y - rect["top"]

        if self._dragged == self._NEW_NEST_SENTINEL:
            node_width, node_height = _NEST_MIN_WIDTH, _NEST_SIZE
        elif self._dragged:
            dragged_node = self.view_model.get_node(self._dragged)
            node_width, node_height = self._node_dimensions(dragged_node) if dragged_node else (0, 0)
        else:
            node_width, node_height = 0, 0

        x = max(0.0, min(x, rect["width"] - node_width))
        y = max(0.0, min(y, rect["height"] - node_height))

        if self._dragged == self._NEW_NEST_SENTINEL:
            self.view_model.add_nest_node(x=x, y=y)
        elif self._dragged:
            error = self.view_model.move_node(node_id=self._dragged, x=x, y=y)
            if error:
                ui.notify(error, type="negative")

        self._dragged = None
        self._refresh_all()

    def _on_start_link(self, node_id: str):
        if self._link_source == node_id:
            self._link_source = None
        else:
            self._link_source = node_id
            ui.notify("Now click the node you want to connect it to.")
        self._render_canvas.refresh()

    def _on_node_click(self, node_id: str):
        if self._link_source is None:
            return
        if self._link_source == node_id:
            self._link_source = None
        else:
            if self._link_source is not None:
                error = self.view_model.add_edge(source_id=self._link_source, target_id=node_id)
                if error:
                    ui.notify(error, type="negative")
            self._link_source = None
        self._refresh_all()

    def _on_remove_node(self, node_id: str):
        if self._link_source == node_id:
            self._link_source = None
        error = self.view_model.remove_node(node_id)
        if error:
            ui.notify(error, type="negative")
        self._refresh_all()

    def _on_remove_edge(self, edge_id: str):
        error = self.view_model.remove_edge(edge_id)
        if error:
            ui.notify(error, type="negative")
        self._refresh_all()

    def _on_validate(self):
        result = self.view_model.validate_graph()
        if result is None:
            ui.notify("The given graph is not valid", type="warning")
        else:
            ui.notify(f"The graph has been validated successfully. Type: {result}", type="positive")
        self._render_status.refresh()

    def _on_reset(self):
        self._link_source = None
        self.view_model.reset_to_saved()
        self._refresh_all()
        ui.notify("Graph reset to the last saved version.", type="info")

    def _on_graph_changed(self):
        self._refresh_all()
