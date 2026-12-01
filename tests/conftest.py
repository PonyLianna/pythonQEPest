import getpass
import os
import tempfile
from pathlib import Path


def pytest_configure(config) -> None:
    if config.option.basetemp:
        return

    user = getpass.getuser()
    default_root = Path(tempfile.gettempdir()) / f"pytest-of-{user}"
    try:
        if default_root.exists():
            os.scandir(default_root).close()
    except PermissionError:
        fallback = Path(config.rootpath) / ".pytest_cache" / "tmp"
        fallback.parent.mkdir(parents=True, exist_ok=True)
        config.option.basetemp = str(fallback)
