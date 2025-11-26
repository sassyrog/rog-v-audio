"""
Persistent state management for ROG Virtual Audio.
Saves and restores user preferences like volume levels, mute states, and device configurations.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional


class StateManager:
    """Manages persistent application state."""

    def __init__(self):
        self.config_dir = Path.home() / ".config" / "rog-v-audio"
        self.state_file = self.config_dir / "state.json"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self._state: Dict[str, Any] = self._load_state()

    def _load_state(self) -> Dict[str, Any]:
        """Load state from disk."""
        if not self.state_file.exists():
            return self._get_default_state()

        try:
            with open(self.state_file, "r") as f:
                state = json.load(f)
                print(f"Loaded state from {self.state_file}")
                return state
        except Exception as e:
            print(f"Failed to load state: {e}")
            return self._get_default_state()

    def _get_default_state(self) -> Dict[str, Any]:
        """Return default state structure."""
        return {
            "version": 1,
            "virtual_outputs": {},  # key -> {volume, muted, target_sink}
            "virtual_input": None,  # {volume, muted, target_source}
            "master_volume": 0.8,
        }

    def save_state(self) -> bool:
        """Save current state to disk."""
        try:
            with open(self.state_file, "w") as f:
                json.dump(self._state, f, indent=2)
            return True
        except Exception as e:
            print(f"Failed to save state: {e}")
            return False

    def get_virtual_output_state(self, key: str) -> Optional[Dict[str, Any]]:
        """Get saved state for a virtual output device."""
        return self._state["virtual_outputs"].get(key)

    def set_virtual_output_state(
        self, key: str, volume: float, muted: bool, target_sink: str
    ):
        """Save state for a virtual output device."""
        self._state["virtual_outputs"][key] = {
            "volume": volume,
            "muted": muted,
            "target_sink": target_sink,
        }
        self.save_state()

    def get_virtual_input_state(self) -> Optional[Dict[str, Any]]:
        """Get saved state for the virtual input device."""
        return self._state.get("virtual_input")

    def set_virtual_input_state(self, volume: float, muted: bool, target_source: str):
        """Save state for the virtual input device."""
        self._state["virtual_input"] = {
            "volume": volume,
            "muted": muted,
            "target_source": target_source,
        }
        self.save_state()

    def get_master_volume(self) -> float:
        """Get saved master volume."""
        return self._state.get("master_volume", 0.8)

    def set_master_volume(self, volume: float):
        """Save master volume."""
        self._state["master_volume"] = volume
        self.save_state()

    def clear_virtual_output(self, key: str):
        """Remove a virtual output from saved state."""
        if key in self._state["virtual_outputs"]:
            del self._state["virtual_outputs"][key]
            self.save_state()

    def clear_virtual_input(self):
        """Remove virtual input from saved state."""
        self._state["virtual_input"] = None
        self.save_state()
