"""
Main AudioManager - coordinates virtual device and routing management.
Simplified facade pattern for easier maintenance.
"""

import pulsectl
from .device_query import DeviceQuery
from .virtual_device_manager import VirtualDeviceManager
from .routing_manager import RoutingManager
from .volume_control import VolumeControl
from .state_manager import StateManager


class AudioManager:
    """Main audio management coordinator."""

    def __init__(self):
        self.pulse = pulsectl.Pulse("virtual-audio-gui")
        self.device_manager = VirtualDeviceManager()
        self.routing_manager = RoutingManager(self.pulse, self.device_manager)
        self.state_manager = StateManager()
        self._initialize_virtual_devices()

    def _initialize_virtual_devices(self):
        """Initialize all virtual devices on startup."""
        self.device_manager.cleanup_existing_devices()
        self.device_manager.initialize_virtual_outputs()
        self.device_manager.initialize_virtual_input()

        # Restore saved states
        self._restore_device_states()

    def _restore_device_states(self):
        """Restore volume and mute states from saved preferences."""
        # Restore virtual output states
        for device in self.device_manager.get_virtual_outputs():
            saved_state = self.state_manager.get_virtual_output_state(device["key"])
            if saved_state:
                try:
                    VolumeControl.set_sink_volume(
                        device["sink_name"], saved_state["volume"]
                    )
                    VolumeControl.mute_sink(device["sink_name"], saved_state["muted"])
                    print(
                        f"Restored {device['name']}: volume={saved_state['volume']:.0%}, muted={saved_state['muted']}"
                    )
                except Exception as e:
                    print(f"Failed to restore state for {device['name']}: {e}")

        # Restore virtual input state
        virtual_input = self.device_manager.get_virtual_input()
        if virtual_input:
            saved_state = self.state_manager.get_virtual_input_state()
            if saved_state:
                try:
                    VolumeControl.set_sink_volume(
                        virtual_input["sink_name"], saved_state["volume"]
                    )
                    VolumeControl.mute_sink(
                        virtual_input["sink_name"], saved_state["muted"]
                    )
                    print(
                        f"Restored virtual input: volume={saved_state['volume']:.0%}, muted={saved_state['muted']}"
                    )
                except Exception as e:
                    print(f"Failed to restore virtual input state: {e}")

    def cleanup(self):
        """Clean up all virtual devices."""
        self.device_manager.cleanup()

    # ========================================================================
    # Query Methods - Delegate to DeviceQuery
    # ========================================================================

    def list_sinks(self):
        """List all sinks."""
        return DeviceQuery.list_sinks()

    def list_sources(self):
        """List all sources."""
        return DeviceQuery.list_sources()

    def list_modules(self):
        """List all modules."""
        return DeviceQuery.list_modules()

    def get_virtual_sink_modules(self):
        """Get virtual sink modules."""
        return DeviceQuery.get_virtual_sink_modules()

    # ========================================================================
    # Physical Device Queries
    # ========================================================================

    def get_physical_outputs(self):
        """Get all physical output devices (excluding virtual ones)."""
        with pulsectl.Pulse("virtual-audio-query") as pulse:
            sinks = pulse.sink_list()

        physical = []
        virtual_sink_names = {
            dev["sink_name"] for dev in self.device_manager.created_devices
        }
        if self.device_manager.virtual_input:
            virtual_sink_names.add(self.device_manager.virtual_input["sink_name"])

        for sink in sinks:
            if sink.name in virtual_sink_names:
                continue
            physical.append(
                {
                    "name": sink.name,
                    "description": sink.description,
                    "index": sink.index,
                    "category": "output",
                }
            )
        return physical

    def get_physical_inputs(self):
        """Get all physical input devices (mics, excluding monitors)."""
        with pulsectl.Pulse("virtual-audio-query") as pulse:
            sources = pulse.source_list()

        physical = []
        virtual_sink_names = {
            dev["sink_name"] for dev in self.device_manager.created_devices
        }
        if self.device_manager.virtual_input:
            virtual_sink_names.add(self.device_manager.virtual_input["sink_name"])

        for source in sources:
            if ".monitor" in source.name:
                continue
            if any(
                source.name.startswith(sink_name) for sink_name in virtual_sink_names
            ):
                continue
            physical.append(
                {
                    "name": source.name,
                    "description": source.description,
                    "index": source.index,
                    "category": "input",
                }
            )
        return physical

    # ========================================================================
    # Virtual Device Info - Delegate to VirtualDeviceManager
    # ========================================================================

    def get_virtual_outputs(self):
        """Get all virtual outputs with device details."""
        return self.device_manager.get_virtual_outputs()

    def get_virtual_input(self):
        """Get virtual input with device details."""
        return self.device_manager.get_virtual_input()

    # ========================================================================
    # Routing Operations - Delegate to RoutingManager
    # ========================================================================

    def change_virtual_output_sink(self, virtual_key: str, target_sink_name: str):
        """Change routing for a virtual output."""
        return self.routing_manager.change_virtual_output_sink(
            virtual_key, target_sink_name
        )

    def change_all_virtual_outputs_sink(self, target_sink_name: str):
        """Change routing for all virtual outputs."""
        return self.routing_manager.change_all_virtual_outputs_sink(target_sink_name)

    def change_virtual_input_source(self, target_source_name: str):
        """Change routing for virtual input."""
        return self.routing_manager.change_virtual_input_source(target_source_name)

    def check_and_fix_disconnected_devices(self):
        """Check and fix disconnected devices."""
        return self.routing_manager.check_and_fix_disconnected_devices()

    # ========================================================================
    # Volume Control - Delegate to VolumeControl
    # ========================================================================

    def set_virtual_output_volume(self, virtual_key: str, volume: float):
        """Set volume for a virtual output."""
        device = next(
            (d for d in self.device_manager.created_devices if d["key"] == virtual_key),
            None,
        )
        if not device:
            raise ValueError(f"Virtual output '{virtual_key}' not found")

        result = VolumeControl.set_sink_volume(device["sink_name"], volume)

        # Save state
        volume_info = VolumeControl.get_sink_volume(device["sink_name"])
        self.state_manager.set_virtual_output_state(
            virtual_key, volume, volume_info["muted"], device["target_sink"]
        )
        return result

    def set_virtual_input_volume(self, volume: float):
        """Set volume for virtual input."""
        if not self.device_manager.virtual_input:
            raise ValueError("Virtual input not active")

        monitor_name = f"{self.device_manager.virtual_input['sink_name']}.monitor"
        result = VolumeControl.set_source_volume(monitor_name, volume)

        # Save state
        volume_info = VolumeControl.get_source_volume(monitor_name)
        self.state_manager.set_virtual_input_state(
            volume,
            volume_info["muted"],
            self.device_manager.virtual_input["target_source"],
        )
        return result

    def mute_virtual_output(self, virtual_key: str, mute: bool):
        """Mute/unmute a virtual output."""
        device = next(
            (d for d in self.device_manager.created_devices if d["key"] == virtual_key),
            None,
        )
        if not device:
            raise ValueError(f"Virtual output '{virtual_key}' not found")

        result = VolumeControl.mute_sink(device["sink_name"], mute)

        # Save state
        volume_info = VolumeControl.get_sink_volume(device["sink_name"])
        self.state_manager.set_virtual_output_state(
            virtual_key, volume_info["volume"], mute, device["target_sink"]
        )
        return result

    def mute_virtual_input(self, mute: bool):
        """Mute/unmute virtual input."""
        if not self.device_manager.virtual_input:
            raise ValueError("Virtual input not active")

        monitor_name = f"{self.device_manager.virtual_input['sink_name']}.monitor"
        result = VolumeControl.mute_source(monitor_name, mute)

        # Save state
        volume_info = VolumeControl.get_source_volume(monitor_name)
        self.state_manager.set_virtual_input_state(
            volume_info["volume"],
            mute,
            self.device_manager.virtual_input["target_source"],
        )
        return result

    def get_virtual_output_volume(self, virtual_key: str):
        """Get volume info for a virtual output."""
        device = next(
            (d for d in self.device_manager.created_devices if d["key"] == virtual_key),
            None,
        )
        if not device:
            raise ValueError(f"Virtual output '{virtual_key}' not found")
        return VolumeControl.get_sink_volume(device["sink_name"])

    def get_virtual_input_volume(self):
        """Get volume info for virtual input."""
        if not self.device_manager.virtual_input:
            raise ValueError("Virtual input not active")
        return VolumeControl.get_source_volume(
            f"{self.device_manager.virtual_input['sink_name']}.monitor"
        )

    def get_active_applications(self):
        """Get all applications currently playing audio."""
        return VolumeControl.get_active_applications()

    def set_application_volume(self, stream_index: int, volume: float):
        """Set volume for a specific application."""
        return VolumeControl.set_application_volume_by_index(stream_index, volume)

    def mute_application(self, stream_index: int, mute: bool):
        """Mute/unmute a specific application."""
        return VolumeControl.mute_application_by_index(stream_index, mute)

    def move_application_to_virtual_output(self, stream_index: int, virtual_key: str):
        """Move an application to a specific virtual output."""
        device = next(
            (d for d in self.device_manager.created_devices if d["key"] == virtual_key),
            None,
        )
        if not device:
            raise ValueError(f"Virtual output '{virtual_key}' not found")
        return VolumeControl.move_application_to_sink(stream_index, device["sink_name"])

    # ========================================================================
    # Legacy/Utility Methods (kept for API compatibility)
    # ========================================================================

    def create_null_sink(self, sink_name: str, description: str):
        """Create a null sink (legacy method)."""
        args = (
            f'sink_name={sink_name} sink_properties=device.description="{description}"'
        )
        with pulsectl.Pulse("virtual-audio-modify") as pulse:
            pulse.module_load("module-null-sink", args)

    def create_loopback(self, source_name: str, sink_name: str):
        """Create a loopback (legacy method)."""
        args = f"source={source_name} sink={sink_name}"
        with pulsectl.Pulse("virtual-audio-modify") as pulse:
            pulse.module_load("module-loopback", args)

    def unload_module(self, module_id: int):
        """Unload a module (legacy method)."""
        with pulsectl.Pulse("virtual-audio-modify") as pulse:
            pulse.module_unload(module_id)

    def __del__(self):
        """Cleanup on destruction."""
        self.cleanup()
