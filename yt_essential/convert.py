"""Drag a file or a folder into the terminal and convert it.

Video and audio go through ffmpeg, images through Pillow, PDFs are merged with pypdf.
The result is saved next to the original; nothing is ever replaced.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import library, ui

IMAGES = ('.jpg', '.jpeg', '.png', '.webp', '.tiff', '.tif', '.bmp', '.gif', '.heic', '.heif')
AUDIO_OUT = ('mp3', 'm4a', 'flac', 'wav', 'opus', 'ogg')
VIDEO_OUT = ('mp4', 'mkv', 'mov', 'webm')
IMAGE_OUT = ('jpg', 'png', 'webp', 'tiff', 'bmp', 'pdf')


class ConvertError(Exception):
    pass


# ── what was dragged in ───────────────────────────────────────

def parse_paths(raw: str) -> list[Path]:
    """Paths from a line produced by dragging into a terminal; [] if it is not that.

    Only full paths count, so that a link such as youtube.com is never taken for a file.
    """
    raw = (raw or '').strip()
    if not raw:
        return []

    def full(text: str) -> Path | None:
        path = Path(text).expanduser()
        return path if path.is_absolute() and path.exists() else None

    whole = full(raw.strip('"\''))
    if whole:
        return [whole]
    try:
        if os.name == 'nt':
            words = [w.strip('"\'') for w in re.findall(r'"[^"]*"|\'[^\']*\'|\S+', raw)]
        else:
            words = shlex.split(raw)        # macOS escapes spaces with backslashes
    except ValueError:
        return []
    paths = [full(w) for w in words]
    return paths if paths and all(paths) else []


def _streams(path: Path) -> list[dict]:
    probe = shutil.which('ffprobe')
    if not probe:
        raise ConvertError('ffmpeg is not installed')
    done = subprocess.run([probe, '-v', 'error', '-show_streams', '-of', 'json', str(path)],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        return json.loads(done.stdout).get('streams', [])
    except ValueError:
        return []


def _codec(streams: list[dict], kind: str) -> str | None:
    for s in streams:
        if s.get('codec_type') == kind and not s.get('disposition', {}).get('attached_pic'):
            return s.get('codec_name')
    return None


def kind_of(path: Path) -> str:
    """'folder', 'pdf', 'image', 'video', 'audio' or 'unknown'."""
    suffix = path.suffix.lower()
    if path.is_dir():
        return 'folder'
    if suffix == '.pdf':
        return 'pdf'
    if suffix == '.gif':
        from PIL import Image
        try:
            with Image.open(path) as picture:
                return 'video' if getattr(picture, 'is_animated', False) else 'image'
        except OSError:
            return 'unknown'
    if suffix in IMAGES:
        return 'image'
    streams = _streams(path)
    if _codec(streams, 'video'):
        return 'video'
    return 'audio' if _codec(streams, 'audio') else 'unknown'


# ── conversions ───────────────────────────────────────────────

def media_args(source: Path, target: str, streams: list[dict]) -> list[str]:
    """ffmpeg output options. Streams are copied untouched when the new container allows it."""
    video, audio = _codec(streams, 'video'), _codec(streams, 'audio')
    if target in AUDIO_OUT:
        args = ['-map', '0:a:0', '-map_metadata', '0']
        if target in ('mp3', 'm4a', 'flac') and not video:       # keep the cover of an audio file
            args += ['-map', '0:v?', '-c:v', 'copy', '-disposition:v', 'attached_pic']
        else:
            args += ['-vn']
        return args + {
            'mp3': ['-c:a', 'libmp3lame', '-q:a', '0'],
            'm4a': ['-c:a', 'aac', '-b:a', '256k'],
            'flac': ['-c:a', 'flac'],
            'wav': ['-c:a', 'pcm_s16le'],
            'opus': ['-c:a', 'libopus', '-b:a', '160k'],
            'ogg': ['-c:a', 'libvorbis', '-q:a', '6'],
        }[target]

    args = ['-map', '0:V:0', '-map', '0:a?', '-map_metadata', '0']
    if target == 'mkv' and source.suffix.lower() != '.gif':
        return args + ['-c', 'copy']
    if target == 'webm':
        args += (['-c:v', 'copy'] if video in ('vp8', 'vp9', 'av1')
                 else ['-c:v', 'libvpx-vp9', '-crf', '32', '-b:v', '0', '-row-mt', '1'])
        return args + (['-c:a', 'copy'] if audio in ('opus', 'vorbis') else ['-c:a', 'libopus'])
    if video == 'h264':
        args += ['-c:v', 'copy']
    else:
        args += ['-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p',
                 '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2']
    args += ['-c:a', 'copy'] if audio in ('aac', 'mp3') else ['-c:a', 'aac', '-b:a', '192k']
    return args + ['-movflags', '+faststart']


def convert_media(source: Path, target: str, out: Path) -> None:
    command = [shutil.which('ffmpeg') or 'ffmpeg', '-hide_banner', '-loglevel', 'error', '-stats',
               '-nostdin', '-i', str(source), *media_args(source, target, _streams(source)), str(out)]
    if subprocess.run(command).returncode != 0:          # ffmpeg prints progress and errors itself
        raise ConvertError('ffmpeg could not convert this file')


def convert_image(source: Path, target: str, out: Path) -> None:
    from PIL import Image, ImageOps
    if source.suffix.lower() in ('.heic', '.heif'):
        if sys.platform != 'darwin':
            raise ConvertError('HEIC photos can only be converted on macOS')
        readable = out.with_name('heic.png')
        done = subprocess.run(['sips', '-s', 'format', 'png', str(source), '--out', str(readable)],
                              capture_output=True)
        if done.returncode != 0:
            raise ConvertError('macOS could not read this HEIC photo')
        source = readable
    with Image.open(source) as opened:
        picture = ImageOps.exif_transpose(opened)         # photos keep their orientation
        if target in ('jpg', 'bmp', 'pdf'):               # no transparency: put it on white
            rgba = picture.convert('RGBA')
            picture = Image.new('RGB', rgba.size, 'white')
            picture.paste(rgba, mask=rgba.getchannel('A'))
        elif picture.mode not in ('RGB', 'RGBA', 'L'):
            picture = picture.convert('RGBA')
        picture.save(out, **({'quality': 95} if target in ('jpg', 'webp') else {}))


def _natural(path: Path):
    """2.pdf before 10.pdf."""
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r'(\d+)', path.name)]


def default_order(path: Path):
    """Files that start with a number go first, by that number; the rest by name."""
    number = re.match(r'\s*(\d+)', path.name)
    return (0, int(number.group(1)), _natural(path)) if number else (1, 0, _natural(path))


def reorder(files: list[Path], answer: str) -> list[Path] | None:
    """'3,1' puts files 3 and 1 first and keeps the others after them; None if it is not valid."""
    words = [w for w in re.split(r'[,;\s]+', answer.strip()) if w]
    if not all(w.isdecimal() and 1 <= int(w) <= len(files) for w in words):
        return None
    picked = [int(w) - 1 for w in words]
    if len(set(picked)) != len(picked):
        return None
    return [files[i] for i in picked] + [f for i, f in enumerate(files) if i not in picked]


def pdfs_in(folder: Path) -> list[Path]:
    return sorted((p for p in folder.iterdir()
                   if p.is_file() and p.suffix.lower() == '.pdf' and not p.name.startswith('.')), key=default_order)


def merge_pdfs(sources: list[Path], out: Path) -> None:
    from pypdf import PdfWriter
    writer = PdfWriter()
    for source in sources:
        try:
            writer.append(str(source))
        except Exception as e:                            # pypdf raises many kinds for broken files
            raise ConvertError(f'{source.name}: damaged or password-protected PDF') from e
    with open(out, 'wb') as f:
        writer.write(f)


# ── the dialogue ──────────────────────────────────────────────

def _save(make, name: str, folder: Path) -> Path:
    """Build the file in a temporary folder, then move it in place under a free name."""
    with tempfile.TemporaryDirectory(prefix='essn-convert-') as tmp:
        out = Path(tmp) / name
        make(out)
        return library.deliver(out, folder)


def _merge_flow(paths: list[Path], result: dict) -> int:
    if len(paths) == 1 and paths[0].is_dir():
        sources, folder, name = pdfs_in(paths[0]), paths[0].parent, f'{paths[0].name}.pdf'
    else:
        sources = [f for p in paths for f in (pdfs_in(p) if p.is_dir() else [p])]
        folder, name = paths[0].parent, 'merged.pdf'
        sources.sort(key=default_order)
    if len(sources) < 2:
        ui.fail('At least two PDF files are needed to merge')
        return 1
    while True:
        ui.say()
        for number, source in enumerate(sources, 1):
            ui.say(f'    {number:>2}. {source.name}')
        choice = ui.choose(f'Merge {len(sources)} PDF files into {name}',
                           ['Merge in this order', 'Set order manually'], 1)
        if choice == 0:
            break
        while True:
            changed = reorder(sources, ui.ask('New order by numbers, for example 3,1,2'))
            if changed:
                break
            ui.say(f'  Use numbers from 1 to {len(sources)}, each only once')
        sources = changed
        ui.refresh('Convert')
    ui.step('Order', ', '.join(p.name for p in sources))
    saved = _save(lambda out: merge_pdfs(sources, out), name, folder)
    ui.step('Saved', str(saved))
    result['folder'] = saved.parent
    return 0


def run(paths: list[Path], result: dict | None = None) -> int:
    result = {} if result is None else result
    paths = [p.resolve() for p in paths]
    try:
        kinds = {kind_of(p) for p in paths}
        ui.step('File', paths[0].name if len(paths) == 1 else f'{len(paths)} files')
        if kinds <= {'pdf', 'folder'}:
            return _merge_flow(paths, result)
        if len(kinds) != 1 or 'unknown' in kinds:
            ui.fail('Drop video, audio or images (one kind at a time), PDF files, or a folder with PDFs')
            return 1
        kind = kinds.pop()
        if kind == 'video':
            targets = [*VIDEO_OUT]
            if any(_codec(_streams(p), 'audio') for p in paths):
                targets += AUDIO_OUT
        else:
            targets = [*(AUDIO_OUT if kind == 'audio' else IMAGE_OUT)]
        current = {p.suffix.lower()[1:].replace('jpeg', 'jpg') for p in paths}
        if len(current) == 1:
            targets = [t for t in targets if t not in current]
        labels = [f'{t.upper()} — audio only' if kind == 'video' and t in AUDIO_OUT else t.upper()
                  for t in targets]
        target = targets[ui.choose('Convert to', labels, 1)]
        ui.step('Format', target.upper())
        work = convert_image if kind == 'image' else convert_media
        failed = 0
        for source in paths:
            try:
                if target in AUDIO_OUT and kind == 'video' and not _codec(_streams(source), 'audio'):
                    raise ConvertError('this video has no sound')
                saved = _save(lambda out, s=source: work(s, target, out),
                              f'{source.stem}.{target}', source.parent)
                ui.step('Saved', str(saved))
                result['folder'] = saved.parent
            except (ConvertError, OSError, ValueError) as e:
                failed += 1
                ui.fail(f'{source.name}: {e}')
        return 1 if failed else 0
    except (ConvertError, OSError) as e:
        ui.fail(str(e))
        return 1
