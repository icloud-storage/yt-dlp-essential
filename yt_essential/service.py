"""Bring the files that pip does not manage (essndelete, Windows scripts) up to the installed version.

The in-app update only runs pip. The installers are shipped inside the package, so on the first
start of a new version the service files can be rewritten from them, without network access.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__

PACKAGE = Path(__file__).resolve().parent
BUNDLE = PACKAGE / '_installer'


def install_root() -> Path | None:
    """The folder of a standard installation, or None (source checkout, own virtualenv)."""
    prefix = Path(sys.prefix).resolve()
    if prefix.name != 'venv':
        return None
    root = prefix.parent
    if os.name == 'nt':
        return root if (root / 'bin' / 'essn.cmd').is_file() else None
    default = Path(os.environ.get('YTES_HOME') or Path.home() / '.yt-essential').resolve()
    return root if root == default or (root / 'essndelete.sh').is_file() else None


def _refresh_posix(root: Path) -> bool:
    script = BUNDLE / 'install.sh'
    if not script.is_file():
        return False
    env = {**os.environ, 'YTES_HOME': str(root)}
    result = subprocess.run(['bash', str(script), '--refresh'], env=env, capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=30)
    return result.returncode == 0


def _refresh_windows(root: Path) -> bool:
    scripts = BUNDLE / 'windows'
    adapter = scripts / 'yt_essential_windows.py'
    if not adapter.is_file():
        return False
    shutil.copyfile(adapter, PACKAGE / 'windows_compat.py')     # takes effect on the next start
    shutil.copytree(scripts, root / 'windows', dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__'))
    # essnlogin.cmd = essn.cmd with the hidden --login switch
    launcher = (root / 'bin' / 'essn.cmd').read_bytes()
    (root / 'bin' / 'essnlogin.cmd').write_bytes(
        launcher.replace(b'yt_essential.windows_compat %*', b'yt_essential.windows_compat --login %*'))
    return True


def refresh() -> None:
    """Once per version. Never gets in the way of starting the program."""
    try:
        root = install_root()
        if root is None:
            return
        stamp = root / 'service-version'
        if stamp.is_file() and stamp.read_text(encoding='utf-8').strip() == __version__:
            return
        done = _refresh_windows(root) if os.name == 'nt' else _refresh_posix(root)
        if done:
            stamp.write_text(__version__, encoding='utf-8')
    except (OSError, subprocess.SubprocessError):
        pass        # tried again on the next start
