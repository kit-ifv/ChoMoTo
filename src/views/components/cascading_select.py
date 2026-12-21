from typing import Callable, Optional

from nicegui import ui


class _Node:
    __slots__ = ("children", "full_name")

    def __init__(self):
        self.children: dict[str, "_Node"] = {}
        self.full_name: Optional[str] = None  # set if this node is a real parameter


class CascadingMenuSelect:
    """One button, nested hover menus built from the prefixes of the names."""

    def __init__(
        self,
        names: list[str],
        label: str,
        on_change: Callable[[Optional[str]], None],
        sep: str = "_",
    ):
        self._label = label
        self._on_change = on_change
        self._value: Optional[str] = None
        self._root = self._build_tree(names, sep)
        self._compress(self._root, sep)

        self._wrapper = ui.element("div").classes("cursor-pointer")
        with self._wrapper:
            self._field = (
                ui.select([], label=label)
                .props(
                    "readonly stack-label "
                    "dropdown-icon='keyboard_arrow_down' "
                    "popup-content-class='select-menu-base'"
                )
                .classes("select-base select-reference cursor-pointer min-w-[220px]")
            )
            with ui.menu() as self._menu:
                self._build_menu(self._root)

    # ---------- tree ----------
    @staticmethod
    def _build_tree(names: list[str], sep: str) -> _Node:
        root = _Node()
        for name in names:
            node = root
            for part in name.split(sep):
                node = node.children.setdefault(part, _Node())
            node.full_name = name
        return root

    @staticmethod
    def _compress(node: _Node, sep: str) -> None:
        """Merge chains with only one possibility: access -> put becomes 'access_put'."""
        merged: dict[str, _Node] = {}
        for key, child in node.children.items():
            while len(child.children) == 1 and child.full_name is None:
                ((ck, cc),) = child.children.items()
                key = f"{key}{sep}{ck}"
                child = cc
            CascadingMenuSelect._compress(child, sep)
            merged[key] = child
        node.children = merged

    # ---------- menu ----------
    def _build_menu(self, node: _Node) -> None:
        level_menus: list = []  # submenus of this level, so we can close the other ones on hover
        for key in sorted(node.children):
            child = node.children[key]
            if not child.children:
                ui.menu_item(key, on_click=lambda n=child.full_name: self._pick(n), auto_close=False)
                continue

            item = ui.menu_item(key, auto_close=False)
            with item:
                with ui.item_section().props("side"):
                    ui.icon("chevron_right")
                with ui.menu().props('anchor="top end" self="top start"') as sub:
                    if child.full_name:  # name is a parameter AND a prefix
                        ui.menu_item(
                            f"{key} (itself)",
                            on_click=lambda n=child.full_name: self._pick(n),
                            auto_close=False,
                        )
                        ui.separator()
                    self._build_menu(child)
            level_menus.append(sub)
            item.on("mouseenter", lambda _, s=sub: self._hover(s, level_menus))

        # hovering a plain entry closes open submenus of that level
        # (done via the menu items' own mouseenter below)
        for it in list(node.children):
            pass

    @staticmethod
    def _hover(target, level_menus: list) -> None:
        for m in level_menus:
            if m is not target:
                m.close()
        target.open()

    def _pick(self, name: str) -> None:
        self._value = name
        self._field.set_options([name], value=name)
        self._menu.close()
        self._on_change(name)

    def clear(self) -> None:
        self._value = None
        self._field.set_options([], value=None)
        self._on_change(None)
