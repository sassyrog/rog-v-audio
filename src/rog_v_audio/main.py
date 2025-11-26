"""
PyWebView desktop application launcher.
Loads the frontend in a native window and exposes the Python API.
"""

import os
import sys
import subprocess
import time
import atexit
import signal
from urllib.request import urlopen
from urllib.error import URLError
from pathlib import Path

# Suppress GTK and graphics warnings
os.environ.setdefault("GTK_MODULES", "")
os.environ.setdefault("PYWEBVIEW_LOG_LEVEL", "error")
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.xcb=false;*.debug=false")

import webview
from .api import AudioAPI

cache_dir = str(Path.home() / ".cache/rog-audio-webview")
os.environ.setdefault("QTWEBENGINE_DISK_CACHE_PATH", cache_dir)
os.makedirs(cache_dir, exist_ok=True)


def get_frontend_path() -> str:
    """
    Determine the frontend URL or path based on environment.

    Development: Uses http://localhost:5173 (or similar dev server)
    Production: Uses bundled frontend/dist/index.html
    """
    dev_mode = os.environ.get("ROG_AUDIO_DEV", "").lower() in ("1", "true", "yes")
    dev_url = os.environ.get("ROG_AUDIO_DEV_URL", "http://localhost:5173")

    if dev_mode:
        autostart = os.environ.get("ROG_AUDIO_DEV_AUTOSTART", "").lower() in (
            "1",
            "true",
            "yes",
        )
        if autostart:
            _ensure_vite_running(dev_url)
        print(f"Development mode: Loading from {dev_url}")
        return dev_url

    project_root = Path(__file__).parent.parent.parent
    frontend_dist = project_root / "frontend" / "dist" / "index.html"

    if frontend_dist.exists():
        print(f"Production mode: Loading from {frontend_dist}")
        return str(frontend_dist)

    fallback = project_root / "frontend" / "index.html"
    if fallback.exists():
        print("No production build found, using development frontend")
        return str(fallback)

    print(f"Frontend not found at {frontend_dist} or {fallback}")
    sys.exit(1)


def main():
    """Launch the PyWebView desktop application with Qt backend."""
    # Disable sandbox warning
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")

    # Performance optimizations for QtWebEngine
    chromium_flags = [
        "--enable-gpu-rasterization",  # Enable GPU acceleration
        "--enable-zero-copy",
        "--enable-native-gpu-memory-buffers",
        "--disable-gpu-driver-bug-workarounds",
        "--ignore-gpu-blocklist",
        "--disable-dev-shm-usage",  # Prevent /dev/shm issues
        "--disable-extensions",
        "--disable-logging",
        "--log-level=3",  # Suppress logs
        "--silent-debugger-extension-api",
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-features=Translate",
        "--enable-features=VaapiVideoDecoder,VaapiVideoEncoder",
        "--disable-renderer-backgrounding",
        "--num-raster-threads=4",
        "--enable-accelerated-2d-canvas",
        "--enable-smooth-scrolling",
    ]

    # Only use software rendering if explicitly requested (for troubleshooting)
    if os.environ.get("ROG_AUDIO_SOFTWARE_RENDER", "").lower() in ("1", "true", "yes"):
        chromium_flags = ["--disable-gpu", "--disable-software-rasterizer"]
        os.environ["LIBGL_ALWAYS_SOFTWARE"] = "1"
        print("Software rendering enabled (slow)")

    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", " ".join(chromium_flags))

    api = AudioAPI()
    frontend = get_frontend_path()

    # Register cleanup handler
    atexit.register(api.cleanup)

    # Also handle SIGTERM and SIGINT for proper cleanup
    def signal_handler(signum, frame):
        print(f"\nReceived signal {signum}, cleaning up...")
        api.cleanup()
        sys.exit(0)

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    # Debug mode controls whether devtools open (especially annoying on HMR reloads)
    debug_mode = os.environ.get("ROG_AUDIO_DEBUG", "").lower() in ("1", "true", "yes")

    webview.create_window(
        title="ROG Virtual Audio",
        url=frontend,
        js_api=api,
        width=1200,
        height=800,
        resizable=True,
        background_color="#1e1e1e",
        # Performance tweaks
        frameless=False,
        easy_drag=False,
        min_size=(800, 600),
    )

    webview.start(debug=debug_mode, gui="qt")

    # Explicit cleanup on normal exit (atexit handles abnormal)
    api.cleanup()


def _ensure_vite_running(dev_url: str) -> None:
    """Start Vite dev server if not already running.

    Attempts a quick connection; if it fails, spawns `pnpm dev` (or `npm run dev`).
    Waits until the server responds or times out.
    """
    try:
        urlopen(dev_url, timeout=0.5)  # type: ignore
        print("Vite already running")
        return
    except Exception:
        print("Starting Vite dev server...")

    project_root = Path(__file__).parent.parent.parent
    frontend_dir = project_root / "frontend"

    use_pnpm = (frontend_dir / "pnpm-lock.yaml").exists()
    if use_pnpm:
        cmd = ["pnpm", "dev"]
    else:
        cmd = ["npm", "run", "dev"]

    process = subprocess.Popen(
        cmd, cwd=str(frontend_dir), stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )

    start_time = time.time()
    timeout = 20.0
    last_log = time.time()
    while time.time() - start_time < timeout:
        try:
            urlopen(dev_url, timeout=0.5)  # type: ignore
            print("Vite dev server ready")
            return
        except URLError:
            pass
        # Periodically echo a single line of output to avoid silence
        if process.stdout and time.time() - last_log > 2:
            line = process.stdout.readline().decode(errors="ignore").strip()
            if line:
                print(f"[vite] {line}")
            last_log = time.time()
        time.sleep(0.25)

    print("Vite dev server did not become ready within timeout; continuing anyway.")


if __name__ == "__main__":
    main()
