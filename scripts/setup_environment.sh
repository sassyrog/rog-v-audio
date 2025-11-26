#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required but not found in PATH" >&2
  exit 1
fi

# Set development environment variables
export ROG_AUDIO_DEV=1
export ROG_AUDIO_DEV_AUTOSTART=1

# Unset GTK_PATH to avoid conflicts with system GTK libraries
unset GTK_PATH 2>/dev/null || true

APT_PACKAGES=(
  # Qt 6 Core libraries (for PyWebView Qt backend)
  qt6-base-dev
  libqt6core6
  libqt6gui6
  libqt6widgets6
  libqt6network6
  
  # Qt 6 WebEngine (required for PyWebView)
  qt6-webengine-dev
  libqt6webengine6
  libqt6webenginecore6
  libqt6webenginewidgets6
  
  # Additional Qt 6 dependencies
  libqt6opengl6
  libqt6dbus6
  libqt6sql6
  libqt6xml6
  
  # Graphics/multimedia support
  libgl1-mesa-dev
  libglu1-mesa-dev
  libegl1
  
  # GTK libraries (optional fallback backend for PyWebView)
  python3-gi
  python3-gi-cairo
  gir1.2-gtk-3.0
  gir1.2-webkit2-4.1
  libgirepository1.0-dev
  libwebkit2gtk-4.1-0
)

if command -v apt-get >/dev/null 2>&1; then
  echo "Installing GTK runtime dependencies via apt-get..."
  sudo apt-get update
  sudo apt-get install -y "${APT_PACKAGES[@]}"
else
  echo "apt-get not available; install ${APT_PACKAGES[*]} manually" >&2
fi

if [[ -d .venv ]]; then
  echo "Removing existing virtual environment"
  rm -rf .venv
fi

echo "Creating virtual environment with uv"
UV_LINK_MODE=copy uv venv --python 3.11

export UV_NO_HARDLINKS=1

echo "Syncing project dependencies"
UV_LINK_MODE=copy uv sync --reinstall

echo ""
echo "Setup complete!"
echo ""
echo "To activate the environment:"
echo "  source .venv/bin/activate"
echo ""
echo "Development environment variables are set:"
echo "  ROG_AUDIO_DEV=1"
echo "  ROG_AUDIO_DEV_AUTOSTART=1"
echo "  GTK_PATH unset"
echo ""
echo "For fish shell users, also run:"
echo "  set -gx ROG_AUDIO_DEV 1"
echo "  set -gx ROG_AUDIO_DEV_AUTOSTART 1"
echo "  set -e GTK_PATH"
