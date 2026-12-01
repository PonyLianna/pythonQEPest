from importlib import import_module

from pythonQEPest.gui.elements.BaseTree import BaseTree
from pythonQEPest.gui.elements.DataTree import DataTree
from pythonQEPest.gui.elements.ResultTree import ResultTree

_LAZY_EXPORTS = {
    "ButtonsFrame": "pythonQEPest.gui.elements.ButtonsFrame",
    "Menu": "pythonQEPest.gui.elements.Menu",
    "SaveButton": "pythonQEPest.gui.elements.SaveButton",
    "EntryPanel": "pythonQEPest.gui.elements.EntryPanel",
}

__all__ = [
    "BaseTree",
    "ResultTree",
    "DataTree",
    "ButtonsFrame",
    "Menu",
    "SaveButton",
    "EntryPanel",
]


def __getattr__(name: str):
    module_path = _LAZY_EXPORTS.get(name)
    if module_path is not None:
        module = import_module(module_path)
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
