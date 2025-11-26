__version__ = "0.1.0"


def __getattr__(name: str):
    """Lazy imports for heavy submodules.

    Accessing `AudioManager` or `VirtualAudioGUI` will import the underlying modules
    only when needed, avoiding side-effects at package import time (like importing
    `pulsectl`).
    """
    if name == "AudioManager":
        from .audio_manager import AudioManager

        return AudioManager
    if name == "VirtualAudioGUI":
        from .gui import VirtualAudioGUI

        return VirtualAudioGUI
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["__version__", "AudioManager", "VirtualAudioGUI"]
