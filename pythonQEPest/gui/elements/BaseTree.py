from tkinter.ttk import Treeview


class BaseTree(Treeview):
    def __init__(self, parent, columns: tuple[str, ...], *args, **kwargs):
        super().__init__(parent, *args, columns=columns, show="headings", **kwargs)

        for col in columns:
            self.heading(col, text=col)

    def set_actions(self, sort_column, actions_clicks):
        for col in self["columns"]:
            self.heading(
                col, text=col, command=lambda _col=col: sort_column(self, _col, False)
            )

        self.bind("<Button-3>", actions_clicks.on_treeview_click_right)
        self.bind("<Double-1>", actions_clicks.resize_columns)
