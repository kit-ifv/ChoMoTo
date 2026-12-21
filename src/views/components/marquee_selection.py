from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from nicegui import ui
from nicegui.element import Element
from nicegui.events import GenericEventArguments

_DIR = Path(__file__).parent


@lru_cache(maxsize=None)
def _read(filename: str) -> str:
    return (_DIR / filename).read_text(encoding="utf-8")


class MarqueeSelection:
    """Windows-style drag selection ("rubber band") for a container of cells.

    Usage:
        MarqueeSelection.add_assets()                                  # once per page, e.g. in create_ui()
        cell.props(MarqueeSelection.cell_props(cell_id))               # mark every selectable cell
        MarqueeSelection.attach(grid, self._on_cells_selected,         # after the container was created
                                start_from_page=True)

    The callback receives the list of cell ids (ints) that the dragged rectangle touched.

    - While dragging near the edge of the scrollable area (or the window) the content scrolls automatically,
      so cells that are out of view can be marked as well.
    - With `start_from_page=True` a drag may start anywhere on the page, not only inside the container.
      Inputs, buttons, scrollbars, the app header / drawer and elements with the CSS class `marquee-ignore`
      (e.g. sticky table headers) never start a selection.
    - `attach` may be called again after the container was re-rendered; the previous installation for the
      same component is replaced (one active grid per page).
    """

    CELL_ATTRIBUTE = "data-cell"
    EVENT_NAME = "marquee_select"

    @classmethod
    def add_assets(cls) -> None:
        ui.add_css(_read("marquee_selection.css"))
        ui.add_head_html(f"<script>{_read('marquee_selection.js')}</script>")

    @classmethod
    def cell_props(cls, cell_id: int) -> str:
        return f'{cls.CELL_ATTRIBUTE}="{cell_id}"'

    @classmethod
    def attach(
        cls,
        container: Element,
        on_select: Callable[[list[int]], None],
        start_from_page: bool = False,
    ) -> None:
        container.on(cls.EVENT_NAME, lambda e: on_select(cls._extract_ids(e)), args=["detail"])
        from_page = "true" if start_from_page else "false"
        ui.run_javascript(
            f"installMarqueeSelection('c{container.id}', '{cls.CELL_ATTRIBUTE}', '{cls.EVENT_NAME}', {from_page});"
        )

    @staticmethod
    def _extract_ids(e: GenericEventArguments) -> list[int]:
        args = e.args if isinstance(e.args, dict) else {}
        detail = args.get("detail") or {}
        return [int(i) for i in detail.get("ids") or []]
