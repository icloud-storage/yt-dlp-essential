import os
import sys


def _entry():
    if os.name == 'nt':
        # installed by windows/install.ps1: the restart after an update must keep the adapter
        try:
            from .windows_compat import main
            return main
        except ImportError:
            pass
    from .cli import main
    return main


sys.exit(_entry()())
