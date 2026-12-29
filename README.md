# yt-dlp Essential

[<img src="assets/flag-en.svg" width="36" height="24" alt="English" title="English">](README.md) &nbsp; [<img src="assets/flag-ru.svg" width="36" height="24" alt="Русский" title="Русский">](README_RU.md)

**Download video and audio from almost any website with a few simple questions — no flags, no formats to memorise.**

- Video and audio downloads with format, quality and fragment selection, playlists and channels
- Embedded covers and clean file names
- Images and posts from Instagram and Pinterest
- A built-in converter for video, audio and images, and PDF merging
- One-command installation and in-app updates

A friendly terminal front-end for [yt-dlp](https://github.com/yt-dlp/yt-dlp) (and, as an extra, [gallery-dl](https://github.com/mikf/gallery-dl)), built for macOS and Windows.

## Installation

### macOS

Open **Terminal** and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/icloud-storage/yt-dlp-essential/main/install.sh | bash
```

The installer installs missing dependencies through Homebrew (FFmpeg, Deno for YouTube, and Python 3.11+ if needed) and puts `essn` and `essndelete` on your PATH. If Homebrew itself is missing, the installer runs the official Homebrew installer, which asks for your Mac password (an administrator account is required). Program files and the virtual environment live in `~/.yt-essential`; no `sudo` is required.

For a local checkout:

```bash
cd yt-dlp-essential && YTES_SOURCE="$PWD" bash install.sh
```

### Windows 10/11 (x64)

Supported baseline: **Windows 10 version 1709 (build 16299) or later, or Windows 11; 64-bit; Windows PowerShell 5.1 or PowerShell 7+.**

Open **PowerShell** and paste:

```powershell
irm https://raw.githubusercontent.com/icloud-storage/yt-dlp-essential/main/install.ps1 | iex
```

Or install manually:

1. Download the repository using **Code → Download ZIP**, or clone it:

   ```powershell
   git clone https://github.com/icloud-storage/yt-dlp-essential.git
   cd yt-dlp-essential
   ```

2. Open PowerShell in the extracted repository folder (the folder containing `pyproject.toml` and `windows\`).
3. Run the installer:

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass -Force
   .\windows\install.ps1
   ```

   Alternatively, double-click `windows\install.bat`.
4. Open a **new** PowerShell or Windows Terminal window and run:

   ```powershell
   essn
   ```

The installer checks for 64-bit Python 3.11+, FFmpeg/ffprobe, and Deno 2.3+. If WinGet is available, it attempts to install missing Python, FFmpeg, and Deno packages. WinGet is optional: if it is unavailable or a package installation fails, install the missing component manually and rerun the installer. Do not start PowerShell as Administrator pre-emptively; WinGet may request elevation when a particular package requires it.

To skip automatic installation of system dependencies:

```powershell
.\windows\install.ps1 -SkipSystemDependencies
```

To install from a local checkout explicitly:

```powershell
.\windows\install.ps1 -SourcePath 'C:\path\to\yt-dlp-essential'
```

After a successful installation, `essn` is added to the current user's PATH. If Windows does not recognize the command immediately, open a new terminal window. The installer log is written to `%APPDATA%\yt-essential\logs`.

## Use

```text
essn                  # opens the menu
essn <link>           # analyzes the link and starts straight away
essn <file or folder> # converts a file, or merges a folder of PDFs
```

`essn` opens a guided menu (↑↓ + Enter, or press a number; `U` update, `V` version, `Q` quit; the keys also work with the Russian keyboard layout). When a new essential, yt-dlp or gallery-dl version exists, a notice with the current and new versions appears at the top.

What the download flow does, step by step (every finished step gets a ✓):

1. **Detects the platform** automatically (YouTube, Vimeo, X, TikTok, SoundCloud, VK, and other sites supported by yt-dlp).
2. **Single video** — choose Video + Audio or Only Audio, then a format (MP4, MKV, WebM, or MP3, M4A, Opus, FLAC, WAV for audio), quality, and (for both video and audio) optionally a time range such as `0:30-1:45` (`0-90` means seconds; `1:00-` means to the end).
3. **Playlist or channel** — download everything or select entries by numbers and ranges such as `1,3,5-8`. Channels with sections (Videos / Shorts / Live) let you choose a section.
4. **Login required?** If a site requires sign-in, an age check, or a bot check, the app offers to extract cookies from a supported browser and retry.
5. **Choose a destination** — use the saved folder or choose a new one. A new folder becomes the saved one; the folder prompt can be disabled from the menu.

### Saved files

- Everything goes straight into the chosen folder (`Downloads` by default). No subfolders are created, also for playlists; playlist files are numbered.
- File names are just the title; a fragment also gets its time range. If a name is taken, ` (2)` is added and nothing is overwritten.
- The same video in the same format and quality is not downloaded twice.
- The thumbnail is embedded into MP4, MKV, MP3, M4A, Opus and FLAC files (WebM and WAV cannot carry one). Audio tracks that belong to an album get a square cover.
- Above 1080p an MP4 may contain VP9 or AV1 video, which QuickTime cannot always play. Choose up to 1080p for the best compatibility.

**Images, posts and stories (extra).** Instagram, Pinterest, and supported direct image links are handled through gallery-dl. Instagram commonly requires a valid logged-in session. Cookie extraction depends on the browser, profile, OS encryption and the site's current authentication requirements; selecting a browser does not itself mean that a valid session was extracted.

## Converting files

Type `essn ` and drag a file into the terminal, or choose **Convert** in the menu. You can also drop a file into the link field.

| You drop | You can get |
|---|---|
| Video | MP4, MKV, MOV, WebM, or audio only |
| Audio | MP3, M4A, FLAC, WAV, Opus, OGG |
| Image | JPG, PNG, WebP, TIFF, BMP, PDF (HEIC input on macOS only) |
| PDF files or a folder of PDFs | one merged PDF |

PDFs are listed by name before merging; names that start with a number go first, in numeric order. Choose **Merge in this order**, or **Set order manually** and type the numbers, for example `3,1,2` (typing only `3` moves that file to the front).

Several files of one kind can be dropped at once. Results are saved next to the original; the original stays and nothing is overwritten. Animated GIFs are treated as video.

## Menu items

| Item | What it does |
|---|---|
| Download | Paste a link and follow the steps |
| Folder | Choose the destination folder |
| Ask folder | Choose the saved folder or a new one before each download |
| Cookies | Remember which browser to extract cookies from |
| Update | Update essential, yt-dlp and gallery-dl (websites change often; update when something stops working) |
| Convert | Convert a file or merge PDFs |

## Configuration and file locations

| Platform | Program files | Configuration | Default downloads |
|---|---|---|---|
| macOS | `~/.yt-essential` | `~/.config/yt-essential/config.json` | `~/Downloads` |
| Windows | `%LOCALAPPDATA%\yt-essential` | `%APPDATA%\yt-essential\config.json` | `%USERPROFILE%\Downloads` |

On Windows, logs are stored in `%APPDATA%\yt-essential\logs`. The compatibility layer also supports `YTES_CONFIG_DIR` as an explicit configuration-directory override.

The configuration folder also holds `downloads.json` (the list of saved files) and unfinished downloads.

## Dependencies

- **Python 3.11+ (64-bit on Windows)** — application runtime.
- **FFmpeg and ffprobe** — required for merging separate audio/video streams, audio extraction/conversion, and some fragment operations. Simple downloads of already-muxed streams may work without FFmpeg.
- **Deno 2.3+ (recommended for current YouTube JavaScript challenges)** — yt-dlp also needs its EJS companion package, installed through the declared yt-dlp dependency.
- **Pillow and pypdf** — image conversion and PDF merging, installed automatically.
- **WinGet (Windows only, optional)** — used by the Windows installer to install missing system dependencies. Without WinGet, install them manually.

### Windows browser cookies

The Windows adapter offers installed browsers such as Edge, Chrome, Firefox, Brave, Vivaldi and Opera. The browser must contain an active session for the site being accessed. On some Windows/Chrome configurations, DPAPI or Chrome App-Bound Encryption can prevent third-party tools from decrypting cookies. Firefox may be used as an alternative if it contains a valid logged-in session. A successful cookie database read is not proof that the site session is authenticated; the site may still return `401 Unauthorized` or `403 Forbidden`.

## Update / uninstall

### Updating

Press `U` in the menu. It updates essential, yt-dlp and gallery-dl and then restarts; the service commands are refreshed as well. When you start with a link (`essn <link>`), a notice about a new version appears after the download. The check is cached for 6 hours; `U` checks again immediately.

### Uninstalling on macOS

```bash
essndelete
```

It removes the program, its settings and caches, and asks before touching Homebrew packages it has no record of installing. Downloaded files, Homebrew and Xcode tools are kept.

### Uninstalling on Windows

The maintenance scripts are installed with the program, so no repository folder is needed:

```powershell
# check the installation
powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\yt-essential\windows\doctor.ps1"
# uninstall
powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\yt-essential\windows\uninstall.ps1"
```

The Windows uninstaller removes the installed program, virtual environment and PATH entry. It keeps Python, FFmpeg, Deno, your configuration and downloaded files.

## Troubleshooting on macOS

- **`command not found: essn`:** open a new Terminal window; if it persists, run the installation command again.
- **A site stopped working:** press `U`.

## Windows troubleshooting

- **`essn` is not recognized:** open a new terminal after installation; verify `%LOCALAPPDATA%\yt-essential\bin` is in the user PATH.
- **FFmpeg or ffprobe missing:** install FFmpeg, reopen the terminal, and check `ffmpeg -version` and `ffprobe -version`.
- **YouTube JavaScript challenge errors:** verify `deno --version` reports 2.3 or newer.
- **PowerShell script execution is blocked:** use `Set-ExecutionPolicy -Scope Process Bypass -Force` in the current terminal, then rerun the script. This does not change the machine-wide policy.
- **FFmpeg fails only when a proxy is configured:** update the Windows compatibility layer using `windows\update.ps1`; the Windows adapter forwards supported HTTP(S) proxy settings to yt-dlp's FFmpeg input downloader. SOCKS proxy forwarding to FFmpeg is not implemented by this adapter.
- **Browser cookies fail:** close the browser completely, ensure the profile is logged in to the target site, and inspect the diagnostic output. DPAPI/App-Bound Encryption or site-side authentication checks may still prevent access.

## For developers

```bash
git clone https://github.com/icloud-storage/yt-dlp-essential.git
cd yt-dlp-essential
python -m venv .venv
```

On macOS/Linux:

```bash
. .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -t . -v
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tests -t . -v
```

The tests that exercise real downloads may require FFmpeg and network access. Windows-specific compatibility tests are in `tests/test_windows_compat.py`. PowerShell scripts should also be parsed/run on Windows PowerShell 5.1 and PowerShell 7 in CI.

Layout: `cli.py` (dialogue and entry point), `menu.py` (main menu), `ui.py` (terminal UI, keys, spinner), `engine.py` (yt-dlp integration), `gallery.py` (gallery-dl), `formats.py` (quality menu), `parsing.py` (selection and time ranges), `updates.py` (version checks), `convert.py` (converter), `library.py` (file names and saved-file list), `service.py` (refreshes service files after an update), `config.py` (settings), and `windows/` (Windows installer, launchers, diagnostics and compatibility adapter).

## Credits and legal notes

Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) and [gallery-dl](https://github.com/mikf/gallery-dl) (GPL-2.0), installed as separate dependencies and not bundled here. FFmpeg and Deno are also external tools and are installed separately. Respect website terms of service and content-owner rights. The original project is released under the Unlicense; third-party components retain their own licenses.

## Releasing an update (maintainers)

Bump the version in both `yt_essential/__init__.py` (`__version__`) and `pyproject.toml`, commit and push the release to `main`, then create a matching Git tag and GitHub Release. The menu checks the repository version and announces updates. Before a Windows release, run the Windows CI job and the manual smoke-test checklist for supported Windows versions, PowerShell versions, browser cookie handling, FFmpeg/proxy and paths containing spaces or non-ASCII characters.
