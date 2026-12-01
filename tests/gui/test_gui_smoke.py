import os
import tkinter as tk
from unittest.mock import patch

import pytest

pytest.importorskip("ttkbootstrap")

from pythonQEPest.gui.gui import GUI
from pythonQEPest.gui.utility.DataManager import DataManager, DataManagerMeta


@pytest.mark.skipif(
    os.name != "nt",
    reason="Tkinter GUI smoke test is enabled only on Windows by default.",
)
def test_gui_smoke_creation_and_workflow():
    DataManagerMeta._instances.pop(DataManager, None)
    root = tk.Tk()
    root.withdraw()

    try:
        gui = GUI(root)
        assert gui.entry_panel.id_entry.get() == "0"

        with patch("pythonQEPest.gui.actions.actions_other.messagebox"):
            gui.actions_other.save_from_panel(
                "add", None, (0, "mol1", 240.2127, 3.2392, 5, 1, 4, 1)
            )
            assert len(gui.actions_other.data_manager.file_data) == 1
            assert gui.actions_other.data_manager.next_file_id == 1

            gui.actions_other.process_data()
            assert len(gui.actions_other.data_manager.result_data) == 1
            assert str(gui.save_button.cget("state")) == "normal"

            gui.treeview_sort_column(gui.data_tree, "MW", False)
            gui.actions_crud.undo()
            assert len(gui.actions_other.data_manager.result_data) == 0
    finally:
        root.destroy()
