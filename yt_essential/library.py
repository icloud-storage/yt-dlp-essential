"""Clean file names without losing anything.

yt-dlp works in a private staging folder, so it can never skip or overwrite a file that already
sits in the download folder. Finished files are then moved there under a plain name, with " (2)"
added when the name is taken. A small index remembers what was saved, so that asking for the
same thing again does not download a second copy.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

from . import config


def staging_dir(*parts) -> Path:
    """The same request always gets the same folder, so an interrupted download resumes."""
    key = hashlib.sha1('\0'.join(map(str, parts)).encode('utf-8')).hexdigest()[:16]
    return config.config_dir() / 'partial' / key


def _index_file() -> Path:
    return config.config_dir() / 'downloads.json'


def _load() -> dict:
    try:
        data = json.loads(_index_file().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def find(key: str) -> Path | None:
    saved = _load().get(key)
    return Path(saved) if saved and os.path.isfile(saved) else None


def remember(key: str, path: Path) -> None:
    index = _load()
    index[key] = str(path)
    try:
        _index_file().parent.mkdir(parents=True, exist_ok=True)
        temporary = _index_file().with_suffix('.tmp')
        temporary.write_text(json.dumps(index, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, _index_file())
    except OSError:
        pass        # worst case the file is downloaded again, under a " (2)" name


def deliver(source: Path, folder: Path) -> Path:
    """Move a finished file into `folder` without ever replacing an existing one."""
    folder.mkdir(parents=True, exist_ok=True)
    target, number = folder / source.name, 2
    while target.exists():
        target = folder / f'{source.stem} ({number}){source.suffix}'
        number += 1
    shutil.move(str(source), str(target))
    return target
