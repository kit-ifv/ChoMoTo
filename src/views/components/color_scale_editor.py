from nicegui import ui


class ColorScaleEditor(ui.column):
    def __init__(self, view_model):
        super().__init__()
        self.view_model = view_model
        self.classes("w-full")
        self._render()

    def _render(self):
        @ui.refreshable
        def color_scale_dropdown():
            options = list(self.view_model.color_scale.keys())
            if not self.view_model.selected_result and options:
                self.view_model.selected_result = options[0]

            ui.select(
                options=options,
                value=self.view_model.selected_result,
                on_change=lambda e: [self.view_model.on_change_column(e.value), color_scale_editor.refresh()],
            ).props("dropdown-icon='keyboard_arrow_down' popup-content-class='select-menu-base'").classes(
                "select-base mb-8 w-full"
            )

        @ui.refreshable
        def color_scale_editor():
            column_key = self.view_model.selected_result
            if not column_key or column_key not in self.view_model.color_scale:
                ui.label("No column selected").classes("text-app-secondary-grey")
                return

            items = self.view_model.color_scale[column_key]
            items.sort(key=lambda x: x["threshold"])

            with ui.row().classes("w-full grid-layout grid-layout-2-col gap-12 border-none"):
                for index, item in enumerate(items):
                    self._render_color_item(item, index, column_key, color_scale_editor)

            ui.button(
                "Add Color", on_click=lambda: [self.view_model.on_add_color(column_key), color_scale_editor.refresh()]
            ).classes("button-base button-primary mt-4")

        color_scale_dropdown()
        color_scale_editor()

    def _render_color_item(self, item, index, column_key, refresh_function):
        is_basis = item["original_threshold"] == float("-inf")
        with ui.column():
            if is_basis:
                ui.label("Base color").classes("text-sm text-app-secondary-grey h-5 mt-2 mb-3")
            else:
                with ui.row().classes("items-center gap-2 no-wrap"):
                    ui.label(f"Threshold {index}:").classes("text-sm")
                    ui.number(value=item["threshold"], step=0.1, format="%.1f").bind_value(item, "threshold").classes(
                        "input-base w-20 text-center"
                    ).on("blur", lambda: self.view_model.on_update_color_item_threshold(column_key, item))
                    ui.button(
                        icon="close",
                        on_click=lambda: [
                            self.view_model.on_remove_color_item(column_key, item),
                            refresh_function.refresh(),
                        ],
                    ).classes("button-base button-remove")

            with ui.row().classes("color-picker-frame") as frame:
                swatch = ui.element("div").classes("color-swatch").style(f"background-color: {item['color']}")
                ui.icon("expand_more").classes("color-picker-icon")

                picker = ui.color_picker(
                    on_pick=lambda e: [
                        swatch.style(f"background-color: {e.color}"),
                        self.view_model.on_update_color_item_color(column_key, item, e.color),
                    ]
                )

                frame.on("click", picker.open)
