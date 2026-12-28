#!/usr/bin/env bash
# essential (yt-dlp essential) — installer for macOS (also works on Linux).
#
#   curl -fsSL https://raw.githubusercontent.com/icloud-storage/yt-dlp-essential/main/install.sh | bash
#
# Local install from an unpacked folder (no GitHub needed):
#   cd yt-dlp-essential && YTES_SOURCE="$PWD" bash install.sh
#
# Uninstall:  essndelete   (or: bash install.sh --uninstall)
# Advanced env vars: YTES_REPO=user/repo  YTES_BRANCH=main  YTES_SOURCE=<pip spec>
set -euo pipefail

main() {

REPO="${YTES_REPO:-icloud-storage/yt-dlp-essential}"
BRANCH="${YTES_BRANCH:-main}"
SOURCE="${YTES_SOURCE:-https://github.com/${REPO}/archive/refs/heads/${BRANCH}.zip}"
HOME_DIR="${YTES_HOME:-$HOME/.yt-essential}"
VENV="$HOME_DIR/venv"
BIN_DIR="${YTES_BIN_DIR:-$(cat "$HOME_DIR/bin-dir" 2>/dev/null || echo "$HOME/.local/bin")}"

step() { printf '\n\033[1m▸ %s\033[0m\n' "$1"; }
ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m! %s\033[0m\n' "$1"; }
die()  { printf '\n\033[31m✗ %s\033[0m\n' "$1" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

# ── uninstall ─────────────────────────────────────────────────
# The same script serves `essndelete` and `install.sh --uninstall`.
write_uninstaller() {
  {
    echo '#!/usr/bin/env bash'
    echo '# essndelete — removes yt-dlp essential. Keeps Homebrew, Xcode tools and downloads.'
    printf 'HOME_DIR=%q\nBIN_DIR=%q\n' "$HOME_DIR" "$BIN_DIR"
    cat <<'UNINSTALL'
set -u

main() {
  local yes="" venv="$HOME_DIR/venv" record="$HOME_DIR/brew-packages"
  local config="${YTES_CONFIG_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/yt-essential}"
  local cache="${XDG_CACHE_HOME:-$HOME/.cache}"
  local brew="" b p rc tmp removed_brew=""
  [ "${1:-}" = "--yes" ] && yes=1

  ask() {
    local answer=""
    printf '%s [y/N] ' "$1"
    read -r answer || echo
    case "$answer" in [yY]*) return 0 ;; *) return 1 ;; esac
  }

  echo "This removes yt-dlp essential: the program with yt-dlp and gallery-dl,"
  echo "its settings, the yt-dlp and gallery-dl caches and the PATH line."
  echo "Downloaded files, Homebrew and Xcode tools are kept."
  if [ -z "$yes" ] && ! ask "Continue?"; then echo "Cancelled, nothing was removed."; return 0; fi

  for b in "$(command -v brew || true)" /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [ -n "$b" ] && [ -x "$b" ]; then brew="$b"; break; fi
  done
  if [ -n "$brew" ]; then
    for p in ffmpeg deno python@3.12; do
      "$brew" list --formula "$p" >/dev/null 2>&1 </dev/null || continue
      if ! grep -qx "$p" "$record" 2>/dev/null; then
        # no record that we installed it: never remove it without an explicit answer
        [ -z "$yes" ] || continue
        ask "Remove $p too? Other programs may use it." || continue
      fi
      if "$brew" uninstall --formula "$p" </dev/null; then
        removed_brew=1
        [ "$p" != deno ] || rm -rf "$HOME/Library/Caches/deno"
      else
        echo "! $p was kept: Homebrew could not remove it (something else may need it)"
      fi
    done
    if [ -n "$removed_brew" ] && [ -z "$yes" ] && ask "Also remove Homebrew libraries that nothing needs any more?"; then
      "$brew" autoremove </dev/null
    fi
  fi

  for p in "$venv" "$venv.old"; do
    if [ -f "$p/pyvenv.cfg" ] || [ -x "$p/bin/essn" ]; then rm -rf "$p"; fi
  done
  rm -rf "$cache/yt-dlp" "$cache/gallery-dl"
  rm -rf "$config/firefox-login"     # the essnlogin session
  rm -rf "$config/partial"           # unfinished downloads
  rm -f "$config/downloads.json" "$config/downloads.tmp"
  # only our own files: the folder may hold something else
  rm -f "$config/config.json" "$config/update-check.json" "$config"/.cfg-*
  rmdir "$config" 2>/dev/null || true
  for rc in "$HOME/.zshrc" "$HOME/.bash_profile"; do
    if grep -q '# yt-dlp essential$' "$rc" 2>/dev/null; then
      tmp="$(mktemp)" || continue
      grep -v '^export PATH=.*# yt-dlp essential$' "$rc" > "$tmp"
      cat "$tmp" > "$rc"
      rm -f "$tmp"
    fi
  done
  rm -f "$BIN_DIR/essn" "$BIN_DIR/essndelete" "$BIN_DIR/essnlogin" "$BIN_DIR/yt-es" "$BIN_DIR/ytes"
  rm -f "$record" "$HOME_DIR/essndelete.sh" "$HOME_DIR/service-version" "$HOME_DIR/bin-dir"
  rmdir "$HOME_DIR" 2>/dev/null || true
  echo "yt-dlp essential was removed."
}

main "$@"; exit
UNINSTALL
  } > "$1"
}

install_uninstaller() {
  mkdir -p "$HOME_DIR" "$BIN_DIR"
  # written aside and renamed, so a running essndelete is never rewritten in place
  write_uninstaller "$HOME_DIR/essndelete.new"
  chmod +x "$HOME_DIR/essndelete.new"
  mv -f "$HOME_DIR/essndelete.new" "$HOME_DIR/essndelete.sh"
  ln -sf "$HOME_DIR/essndelete.sh" "$BIN_DIR/essndelete"
  if [ -x "$HOME_DIR/venv/bin/essnlogin" ]; then ln -sf "$HOME_DIR/venv/bin/essnlogin" "$BIN_DIR/essnlogin"; fi
  printf '%s\n' "$BIN_DIR" > "$HOME_DIR/bin-dir"
}

# used by the program after an in-app update
if [ "${1:-}" = "--refresh" ]; then
  install_uninstaller
  exit 0
fi

if [ "${1:-}" = "--uninstall" ]; then
  tmp="$(mktemp)"
  write_uninstaller "$tmp"
  if [ "${2:-}" != "--yes" ] && (: </dev/tty) 2>/dev/null; then
    bash "$tmp" </dev/tty
  else
    bash "$tmp" "${2:-}"
  fi
  rm -f "$tmp"
  exit 0
fi

step "Installing essential"

# ── system: Homebrew deps ─────────────────────────────────────
# Homebrew may be installed but not yet on PATH
load_brew() {
  local b
  for b in "$(command -v brew || true)" /opt/homebrew/bin/brew /usr/local/bin/brew; do
    [ -n "$b" ] && [ -x "$b" ] || continue
    eval "$("$b" shellenv)"
    # new Terminal windows must find ffmpeg and deno too
    if [ "$(uname -s)" = "Darwin" ] && ! grep -qs "brew shellenv" "$HOME/.zprofile" "$HOME/.zshrc"; then
      printf '\neval "$(%s shellenv)"\n' "$b" >> "$HOME/.zprofile"
    fi
    return 0
  done
  return 1
}
load_brew || true

need_brew_pkgs=""
find_python() {
  for c in python3.14 python3.13 python3.12 python3.11 python3; do
    if have "$c" && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      command -v "$c"; return 0
    fi
  done
  return 1
}
PY="$(find_python || true)"
[ -n "$PY" ] || need_brew_pkgs="$need_brew_pkgs python@3.12"
have ffmpeg || need_brew_pkgs="$need_brew_pkgs ffmpeg"
# JavaScript runtime — required by YouTube extraction in current yt-dlp
if ! have deno; then need_brew_pkgs="$need_brew_pkgs deno"; fi

if [ -n "$need_brew_pkgs" ] && ! have brew && [ "$(uname -s)" = "Darwin" ]; then
  if (: </dev/tty) 2>/dev/null; then
    step "Installing Homebrew (it will ask for your Mac password)"
    brew_installer="$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" \
      || die "Could not download the Homebrew installer."
    /bin/bash -c "$brew_installer" </dev/tty || die "Homebrew installation failed (see the messages above)."
    load_brew || die "Homebrew was installed but 'brew' was not found."
  fi
fi

if [ -n "$need_brew_pkgs" ]; then
  if have brew; then
    step "Installing with Homebrew:${need_brew_pkgs}"
    new_pkgs=""
    for p in $need_brew_pkgs; do
      brew list --formula "$p" >/dev/null 2>&1 || new_pkgs="$new_pkgs $p"
    done
    # shellcheck disable=SC2086
    brew install $need_brew_pkgs
    mkdir -p "$HOME_DIR"
    for p in $new_pkgs; do echo "$p" >> "$HOME_DIR/brew-packages"; done
    PY="$(find_python || true)"
  else
    warn "Homebrew is not installed, but these are missing:${need_brew_pkgs}. Install Homebrew from https://brew.sh and run this command again."
  fi
fi
[ -n "$PY" ] || die "Python 3.11 or newer is required."
ok "Python: $("$PY" --version 2>&1)"
if have ffmpeg; then ok "ffmpeg found"; else warn "ffmpeg is missing — merging, audio and fragments need it (brew install ffmpeg)"; fi

# ── isolated virtual environment ──────────────────────────────
step "Creating isolated environment"
mkdir -p "$HOME_DIR" "$BIN_DIR"
# keep the previous installation until the new one is proven to work
OLD="$VENV.old"
restore_previous() {
  if [ -d "$OLD" ]; then
    rm -rf "$VENV"
    mv "$OLD" "$VENV"
    warn "The previous installation was kept"
  fi
}
if [ -d "$OLD" ]; then   # left over from an interrupted run
  if "$VENV/bin/essn" --version >/dev/null 2>&1; then rm -rf "$OLD"; else restore_previous; fi
fi
if [ -d "$VENV" ]; then mv "$VENV" "$OLD"; fi
trap restore_previous EXIT
"$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
step "Downloading essential, yt-dlp and gallery-dl"
# shellcheck disable=SC2086
"$VENV/bin/python" -m pip install --quiet --upgrade "$SOURCE" ${YTES_PIP_ARGS:-} \
  || die "Installation failed. Check your internet connection (and the repository name: $REPO)."

"$VENV/bin/essn" --version >/dev/null || die "The new installation does not start."
trap - EXIT
rm -rf "$OLD"

ln -sf "$VENV/bin/essn" "$BIN_DIR/essn"
install_uninstaller
rm -f "$BIN_DIR/yt-es" "$BIN_DIR/ytes"    # commands from earlier versions
ok "Installed"

# ── PATH ──────────────────────────────────────────────────────
# Look at the startup files, not at $PATH: this window may still have the folder in $PATH
# (for example right after essndelete) while new windows will not.
line="export PATH=\"$BIN_DIR:\$PATH\"  # yt-dlp essential"
for rc in "$HOME/.zshrc" "$HOME/.bash_profile"; do
  # always create .zshrc (macOS default shell); touch .bash_profile only if it exists
  if [ "$rc" = "$HOME/.zshrc" ] || [ -f "$rc" ]; then
    if ! grep -qxF "$line" "$rc" 2>/dev/null; then
      printf '\n%s\n' "$line" >> "$rc"
      ok "Added $BIN_DIR to PATH in $rc (open a new Terminal window)"
    fi
  fi
done

echo
echo "Done! Open a new Terminal window and run:"
echo "    essn              # menu"
echo "    essn <link>       # analyze and download a link right away"
echo "    essndelete        # remove yt-dlp essential"
}

main "$@" </dev/null
