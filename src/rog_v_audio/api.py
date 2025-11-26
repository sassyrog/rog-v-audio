"""
Python API bridge for frontend communication.
Exposes AudioManager methods via PyWebView's JS API bridge.
"""

from typing import List, Dict, Any
from .audio_manager import AudioManager


class AudioAPI:
    """API layer that exposes audio management functions to the frontend."""

    def __init__(self):
        # Use private attribute to prevent PyWebView from serializing it
        self._manager = AudioManager()

    def cleanup(self):
        """Clean up audio manager resources."""
        self._manager.cleanup()

    def list_sinks(self) -> List[Dict[str, Any]]:
        """Get all audio sinks with their properties."""
        try:
            sinks = self._manager.list_sinks()
            return [
                {
                    "index": s.index,
                    "name": s.name,
                    "description": s.description,
                    "monitor_source": getattr(s, "monitor_source", None),
                }
                for s in sinks
            ]
        except Exception as e:
            return {"error": str(e)}

    def list_sources(self) -> List[Dict[str, Any]]:
        """Get all audio sources."""
        try:
            sources = self._manager.list_sources()
            return [
                {
                    "index": s.index,
                    "name": s.name,
                    "description": s.description,
                }
                for s in sources
            ]
        except Exception as e:
            return {"error": str(e)}

    def create_null_sink(self, sink_name: str, description: str) -> Dict[str, Any]:
        """Create a new null sink."""
        try:
            self._manager.create_null_sink(sink_name, description)
            return {"success": True, "message": f"Created sink '{sink_name}'"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_loopback(self, source_name: str, sink_name: str) -> Dict[str, Any]:
        """Create a loopback from source to sink."""
        try:
            self._manager.create_loopback(source_name, sink_name)
            return {
                "success": True,
                "message": f"Created loopback {source_name} -> {sink_name}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_virtual_modules(self) -> List[Dict[str, Any]]:
        """Get all virtual sink modules (null-sink and loopback)."""
        try:
            modules = self._manager.get_virtual_sink_modules()
            return [
                {
                    "index": m.index,
                    "name": m.name,
                    "argument": m.argument or "",
                }
                for m in modules
            ]
        except Exception as e:
            return {"error": str(e)}

    def remove_module(self, module_id: int) -> Dict[str, Any]:
        """Remove a module by its ID."""
        try:
            self._manager.unload_module(module_id)
            return {"success": True, "message": f"Removed module {module_id}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_virtual_setup(
        self, physical_sink: str, virtual1_name: str, virtual2_name: str
    ) -> Dict[str, Any]:
        """
        Create a complete virtual sink setup:
        - Two null sinks
        - Loopbacks from physical sink monitor to both virtual sinks
        """
        try:
            monitor_name = f"{physical_sink}.monitor"

            self._manager.create_null_sink(virtual1_name, virtual1_name)
            self._manager.create_null_sink(virtual2_name, virtual2_name)
            self._manager.create_loopback(monitor_name, virtual1_name)
            self._manager.create_loopback(monitor_name, virtual2_name)

            return {
                "success": True,
                "message": f"Created virtual sinks {virtual1_name} and {virtual2_name}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_physical_outputs(self) -> List[Dict[str, Any]]:
        """Get all physical output devices."""
        try:
            return self._manager.get_physical_outputs()
        except Exception as e:
            print(f"Error getting physical outputs: {e}")
            return []

    def get_physical_inputs(self) -> List[Dict[str, Any]]:
        """Get all physical input devices (mics)."""
        try:
            return self._manager.get_physical_inputs()
        except Exception as e:
            print(f"Error getting physical inputs: {e}")
            return []

    def get_virtual_outputs(self) -> List[Dict[str, Any]]:
        """Get all created virtual output devices."""
        try:
            return self._manager.get_virtual_outputs()
        except Exception as e:
            print(f"Error getting virtual outputs: {e}")
            return []

    def get_virtual_input(self) -> Dict[str, Any] | None:
        """Get the virtual input device (virtual microphone)."""
        try:
            return self._manager.get_virtual_input()
        except Exception as e:
            print(f"Error getting virtual input: {e}")
            return None

    def change_virtual_output_sink(
        self, virtual_key: str, target_sink_name: str
    ) -> Dict[str, Any]:
        """Change the physical sink that a virtual output routes to.

        Args:
            virtual_key: The key identifier of the virtual output (e.g., 'gaming', 'chat')
            target_sink_name: The name of the physical sink to route to
        """
        try:
            self._manager.change_virtual_output_sink(virtual_key, target_sink_name)
            return {
                "success": True,
                "message": f"Changed routing for {virtual_key}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def change_all_virtual_outputs_sink(self, target_sink_name: str) -> Dict[str, Any]:
        """Change the physical sink for all virtual outputs at once.

        Args:
            target_sink_name: The name of the physical sink to route all outputs to
        """
        try:
            successes = self._manager.change_all_virtual_outputs_sink(target_sink_name)
            return {
                "success": True,
                "message": f"Changed routing for all outputs to {target_sink_name}",
                "updated": successes,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def change_virtual_input_source(self, target_source_name: str) -> Dict[str, Any]:
        """Change the physical source that the virtual input routes from.

        Args:
            target_source_name: The name of the physical source to route from
        """
        try:
            self._manager.change_virtual_input_source(target_source_name)
            return {
                "success": True,
                "message": f"Changed virtual input routing from {target_source_name}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def check_and_fix_disconnected_devices(self) -> Dict[str, Any]:
        """Check for disconnected physical devices and reroute to available devices.

        Returns:
            dict with 'fixed' list of devices that were rerouted, and 'errors' list
        """
        try:
            result = self._manager.check_and_fix_disconnected_devices()
            if result["errors"]:
                return {
                    "success": False,
                    "fixed": result["fixed"],
                    "errors": result["errors"],
                }
            return {
                "success": True,
                "fixed": result["fixed"],
                "message": f"Fixed {len(result['fixed'])} disconnected devices",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========================================================================
    # Volume Control Methods
    # ========================================================================

    def set_virtual_output_volume(
        self, virtual_key: str, volume: float
    ) -> Dict[str, Any]:
        """Set volume for a virtual output.

        Args:
            virtual_key: Virtual output key (gaming, chat, etc.)
            volume: Volume level 0.0-1.0 (or higher for amplification)
        """
        try:
            self._manager.set_virtual_output_volume(virtual_key, volume)
            return {
                "success": True,
                "message": f"Set {virtual_key} volume to {volume:.0%}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def mute_virtual_output(self, virtual_key: str, mute: bool) -> Dict[str, Any]:
        """Mute or unmute a virtual output.

        Args:
            virtual_key: Virtual output key
            mute: True to mute, False to unmute
        """
        try:
            self._manager.mute_virtual_output(virtual_key, mute)
            return {
                "success": True,
                "message": f"{virtual_key} {'muted' if mute else 'unmuted'}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_virtual_output_volume(self, virtual_key: str) -> Dict[str, Any]:
        """Get volume info for a virtual output."""
        try:
            info = self._manager.get_virtual_output_volume(virtual_key)
            return {"success": True, **info}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_virtual_input_volume(self, volume: float) -> Dict[str, Any]:
        """Set volume for virtual input.

        Args:
            volume: Volume level 0.0-1.0 (or higher for amplification)
        """
        try:
            self._manager.set_virtual_input_volume(volume)
            return {
                "success": True,
                "message": f"Set virtual input volume to {volume:.0%}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def mute_virtual_input(self, mute: bool) -> Dict[str, Any]:
        """Mute or unmute virtual input.

        Args:
            mute: True to mute, False to unmute
        """
        try:
            self._manager.mute_virtual_input(mute)
            return {
                "success": True,
                "message": f"Virtual input {'muted' if mute else 'unmuted'}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_virtual_input_volume(self) -> Dict[str, Any]:
        """Get volume info for virtual input."""
        try:
            info = self._manager.get_virtual_input_volume()
            return {"success": True, **info}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_active_applications(self) -> List[Dict[str, Any]]:
        """Get all applications currently playing audio."""
        try:
            return self._manager.get_active_applications()
        except Exception as e:
            return {"error": str(e)}

    def set_application_volume(
        self, stream_index: int, volume: float
    ) -> Dict[str, Any]:
        """Set volume for a specific application.

        Args:
            stream_index: Application stream index
            volume: Volume level 0.0-1.0+
        """
        try:
            self._manager.set_application_volume(stream_index, volume)
            return {
                "success": True,
                "message": f"Set application volume to {volume:.0%}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def mute_application(self, stream_index: int, mute: bool) -> Dict[str, Any]:
        """Mute or unmute an application.

        Args:
            stream_index: Application stream index
            mute: True to mute, False to unmute
        """
        try:
            self._manager.mute_application(stream_index, mute)
            return {
                "success": True,
                "message": f"Application {'muted' if mute else 'unmuted'}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def move_application_to_virtual_output(
        self, stream_index: int, virtual_key: str
    ) -> Dict[str, Any]:
        """Move an application to a specific virtual output.

        Args:
            stream_index: Application stream index
            virtual_key: Target virtual output key
        """
        try:
            self._manager.move_application_to_virtual_output(stream_index, virtual_key)
            return {
                "success": True,
                "message": f"Moved application to {virtual_key}",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
