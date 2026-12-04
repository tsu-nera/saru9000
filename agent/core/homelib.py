"""Call a function of a module in the repo's home/ (ha.py, switchbot.py).

Those modules read home/config.json at import, so they are imported when called,
not at the top of a core module. They exit (SystemExit) when a key is missing from
.env; that is turned into RuntimeError so it does not stop the server.
"""

import importlib
import sys
from pathlib import Path

HOME_DIR = str(Path(__file__).resolve().parents[2] / "home")


def call(what, module, function, *args, **kwargs):
    """home/<module>.py's function(*args, **kwargs); `what` names the service in the error."""
    if HOME_DIR not in sys.path:
        sys.path.insert(0, HOME_DIR)
    try:
        return getattr(importlib.import_module(module), function)(*args, **kwargs)
    except SystemExit as e:
        raise RuntimeError(f"{what} is not configured: {e}") from e
