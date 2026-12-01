from pythonQEPest.gui.elements.BaseTree import BaseTree


class DataTree(BaseTree):
    def __init__(self, parent, *args, **kwargs):
        columns = ("ID", "Name", "MW", "LogP", "HBA", "HBD", "RB", "arR")
        super().__init__(parent, columns, *args, **kwargs)
