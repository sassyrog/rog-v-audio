"""
Main AudioManager - coordinates virtual device and routing management.
Simplified facade pattern for easier maintenance.
"""

import pulsectl
from .device_query import DeviceQuery
from .virtual_device_manager import VirtualDeviceManager
from .routing_manager import RoutingManager


class AudioManager:
    """Main audio management coordinator."""

    def __init__(self):
        self.pulse = pulsectl.Pulse("virtual-audio-gui")
        self.device_manager = VirtualDeviceManager()
        self.routing_manager = RoutingManager(self.pulse, self.device_manager)
        self._initialize_virtual_devices()

    def _initialize_virtual_devices(self):
        """Initialize all virtual devices on startup."""
        self.device_manager.cleanup_existing_devices()
        self.device_manager.initialize_virtual_outputs()
        self.device_manager.initialize_virtual_input()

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
