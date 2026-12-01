from typing import get_type_hints
from unittest.mock import MagicMock, patch

import pytest

from pythonQEPest.gui.elements import BaseTree, DataTree, ResultTree
from pythonQEPest.gui.utility.DataManager import DataManager


class TestTreeElements:
    def test_data_tree_and_result_tree_inherit_base_tree(self):
        assert issubclass(DataTree, BaseTree)
        assert issubclass(ResultTree, BaseTree)
        assert DataTree.set_actions is BaseTree.set_actions
        assert ResultTree.set_actions is BaseTree.set_actions

    def test_data_tree_initializes_expected_columns(self):
        with (
            patch("tkinter.ttk.Treeview.__init__", return_value=None) as mock_init,
            patch.object(DataTree, "heading") as mock_heading,
        ):
            parent = object()
            DataTree(parent)

        expected = ("ID", "Name", "MW", "LogP", "HBA", "HBD", "RB", "arR")
        mock_init.assert_called_once_with(parent, columns=expected, show="headings")
        assert [c.args[0] for c in mock_heading.call_args_list] == list(expected)

    def test_result_tree_initializes_expected_columns(self):
        with (
            patch("tkinter.ttk.Treeview.__init__", return_value=None) as mock_init,
            patch.object(ResultTree, "heading") as mock_heading,
        ):
            parent = object()
            ResultTree(parent)

        expected = ("ID", "Name", "QEH", "QEI", "QEF")
        mock_init.assert_called_once_with(parent, columns=expected, show="headings")
        assert [c.args[0] for c in mock_heading.call_args_list] == list(expected)

    def test_set_actions_wires_sorting_and_click_bindings(self):
        tree = object.__new__(DataTree)
        columns = ("ID", "Name")
        sort_calls = []
        actions_clicks = MagicMock()

        def fake_sort(widget, col, reverse):
            sort_calls.append((widget, col, reverse))

        heading_commands = {}

        def fake_heading(col, text=None, command=None):
            heading_commands[col] = (text, command)

        with (
            patch.object(DataTree, "__getitem__", return_value=columns),
            patch.object(DataTree, "heading", side_effect=fake_heading),
            patch.object(DataTree, "bind") as mock_bind,
        ):
            tree.set_actions(fake_sort, actions_clicks)

        assert set(heading_commands.keys()) == {"ID", "Name"}
        heading_commands["Name"][1]()
        assert sort_calls == [(tree, "Name", False)]
        mock_bind.assert_any_call("<Button-3>", actions_clicks.on_treeview_click_right)
        mock_bind.assert_any_call("<Double-1>", actions_clicks.resize_columns)


class TestDataManagerTypeHints:
    def test_remove_by_ids_type_hints_are_valid(self):
        expected = list[str | int] | set[str | int]
        assert get_type_hints(DataManager.remove_by_ids)["ids"] == expected
        assert get_type_hints(DataManager.remove_file_by_ids)["ids"] == expected
        assert get_type_hints(DataManager.remove_result_by_ids)["ids"] == expected

    def test_next_file_id_tracks_inserts_and_clears(self):
        from pythonQEPest.gui.utility.DataManagerMeta import DataManagerMeta

        DataManagerMeta._instances.pop(DataManager, None)
        dm = DataManager()
        assert dm.next_file_id == 0
        dm.add_file((0, "m0", "100", "1.0", "1", "1", "1", "1"))
        dm.add_file((5, "m5", "200", "2.0", "2", "1", "2", "1"))
        assert dm.next_file_id == 6
        dm.remove_file_by_ids({5})
        assert dm.next_file_id == 1
        dm.clear_file()
        assert dm.next_file_id == 0


class TestGUIHelpersAndGuards:
    def test_resize_columns_ignores_tree_column_zero(self):
        from pythonQEPest.gui.actions.action_clicks import GUIActionsClicks

        clicks = GUIActionsClicks(menu=MagicMock())
        event = MagicMock()
        event.widget.identify.return_value = "separator"
        event.widget.identify_column.return_value = "#0"
        event.widget.__getitem__.return_value = ("ID", "Name")

        clicks.resize_columns(event)

        event.widget.column.assert_not_called()

    def test_entry_shortcut_guard_skips_text_inputs(self):
        import tkinter as tk

        pytest.importorskip("ttkbootstrap")
        from pythonQEPest.gui.gui import GUI

        handler = MagicMock()
        gui_stub = object.__new__(GUI)
        wrapped = gui_stub._guard_entry_shortcut(handler)

        entry_event = MagicMock()
        entry_event.widget = object.__new__(tk.Entry)
        wrapped(entry_event)
        handler.assert_not_called()

        tree_event = MagicMock()
        tree_event.widget = object()
        wrapped(tree_event)
        handler.assert_called_once_with(tree_event)
