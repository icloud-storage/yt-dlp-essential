"""`essnlogin`: sign in to YouTube once, in a Firefox profile used only by essential.

essential never sees the password: Firefox keeps the session, and yt-dlp reads its cookies
from that profile when YouTube asks for an account.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from . import config, ui

START_PAGE = 'https://www.youtube.com/'


def profile_dir() -> Path:
    return config.config_dir() / 'firefox-login'


def is_logged_in() -> bool:
    database = profile_dir() / 'cookies.sqlite'
    if not database.is_file():
        return False
    try:
        # work on a copy: Firefox may hold the database open
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / 'cookies.sqlite'
            shutil.copyfile(database, copy)
            wal = database.with_name('cookies.sqlite-wal')
            if wal.is_file():
                shutil.copyfile(wal, copy.with_name('cookies.sqlite-wal'))
            db = sqlite3.connect(copy)
            try:
                return db.execute("SELECT 1 FROM moz_cookies WHERE name = 'LOGIN_INFO' "
                                  "AND host LIKE '%youtube.com' LIMIT 1").fetchone() is not None
            finally:
                db.close()
    except (OSError, sqlite3.Error):
        return False


def cookie_source() -> str:
    return f'firefox:{profile_dir()}'


def is_youtube(url: str) -> bool:
    host = (urlsplit(url).hostname or '').lower()
    return host == 'youtu.be' or host == 'youtube.com' or host.endswith('.youtube.com')


def find_firefox() -> str | None:
    if os.name == 'nt':
        candidates = [Path(os.environ[v]) / 'Mozilla Firefox' / 'firefox.exe'
                      for v in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA') if os.environ.get(v)]
    else:
        candidates = [root / 'Firefox.app' / 'Contents' / 'MacOS' / 'firefox'
                      for root in (Path('/Applications'), Path.home() / 'Applications')]
    for path in candidates:
        if path.is_file():
            return str(path)
    return shutil.which('firefox')


def logout() -> int:
    if profile_dir().is_dir():
        try:
            shutil.rmtree(profile_dir())
        except OSError:
            ui.say('Could not remove the sign-in. Quit that Firefox window and try again.')
            return 1
    ui.say('Signed out: the essential Firefox profile was removed.')
    return 0


def login() -> int:
    firefox = find_firefox()
    if not firefox:
        command = ('winget install --exact --id Mozilla.Firefox' if os.name == 'nt'
                   else 'brew install --cask firefox')
        ui.say(f'Firefox is needed for this. Install it and run essnlogin again:\n  {command}')
        return 1
    profile_dir().mkdir(parents=True, exist_ok=True, mode=0o700)
    ui.say('A separate Firefox window will open. It does not touch your usual browser.')
    ui.say('A second Google account is safer: YouTube can restrict accounts used for downloading.')
    ui.say('1. Sign in to YouTube in that window.')
    ui.say('2. Quit that Firefox (' + ('close the window' if os.name == 'nt' else '⌘Q') + ').')
    ui.say('3. Come back here and press Enter.')
    try:
        subprocess.Popen([firefox, '-no-remote', '-profile', str(profile_dir()), START_PAGE],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        input()
    except OSError as e:
        ui.say(f'Could not start Firefox: {e}')
        return 1
    except (EOFError, KeyboardInterrupt):
        return 130
    if is_logged_in():
        ui.say('Signed in. essential will use this account when YouTube asks for one.')
        ui.say('To sign out: essnlogin --logout')
        return 0
    ui.say('No YouTube sign-in found. Run essnlogin again and quit that Firefox before pressing Enter.')
    return 1


def run(args: list[str]) -> int:
    return logout() if args[:1] == ['--logout'] else login()


def main() -> int:
    """Entry point of the `essnlogin` command (macOS / Linux)."""
    from .cli import main as cli_main
    return cli_main(['--login', *sys.argv[1:]])
