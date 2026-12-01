from pythonQEPest.gui.elements.BaseTree import BaseTree


class ResultTree(BaseTree):
    def __init__(self, parent, *args, **kwargs):
        columns = ("ID", "Name", "QEH", "QEI", "QEF")
        super().__init__(parent, columns, *args, **kwargs)
