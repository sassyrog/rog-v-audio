import importlib


def test_package_metadata():
    pkg = importlib.import_module("rog_v_audio")
    assert hasattr(pkg, "__version__")
    assert pkg.__version__ == "0.1.0"


def test_public_symbols_listed():
    pkg = importlib.import_module("rog_v_audio")
    assert "AudioManager" in getattr(pkg, "__all__", [])
    assert "VirtualAudioGUI" in getattr(pkg, "__all__", [])
