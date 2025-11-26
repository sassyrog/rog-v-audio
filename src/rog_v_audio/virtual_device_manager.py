"""
Virtual device management for ROG Virtual Audio.
Handles creation, routing, and lifecycle of virtual sinks and sources.
"""

import pulsectl
from typing import TypedDict
from .device_query import DeviceQuery


class VirtualDevice(TypedDict):
    key: str
    name: str
    sink_name: str
    module_id: int | None
    target_sink: str | None
    loopback_module_id: int | None


class VirtualInput(TypedDict):
    key: str
    name: str
    sink_name: str
    module_id: int | None
    target_source: str | None
    loopback_module_id: int | None


class VirtualDeviceManager:
    """Manages virtual audio devices (outputs and input)."""

    # Virtual output device profiles
    VIRTUAL_OUTPUTS = [
        {
            "key": "gaming",
            "name": "ROG V Audio - Gaming Output",
            "sink_name": "rog_v_gaming",
        },
        {
            "key": "chat",
            "name": "ROG V Audio - Chat Output",
            "sink_name": "rog_v_chat",
        },
        {
            "key": "media",
            "name": "ROG V Audio - Media Output",
            "sink_name": "rog_v_media",
        },
        {"key": "aux", "name": "ROG V Audio - Aux Output", "sink_name": "rog_v_aux"},
        {
            "key": "stream",
            "name": "ROG V Audio - Stream Output",
            "sink_name": "rog_v_stream",
        },
    ]

    # Virtual input device profile
    VIRTUAL_INPUT = {
        "key": "virtual_mic",
        "name": "ROG V Audio - Virtual Mic",
        "sink_name": "rog_v_virtual_mic",
    }

    def __init__(self):
        self.pulse = pulsectl.Pulse("virtual-audio-gui")
        self.created_devices: list[VirtualDevice] = []
        self.virtual_input: VirtualInput | None = None

    def cleanup_existing_devices(self):
        """Remove any existing virtual devices from previous runs."""
        print("Checking for existing virtual devices...")
        virtual_sink_names = {profile["sink_name"] for profile in self.VIRTUAL_OUTPUTS}
        virtual_sink_names.add(self.VIRTUAL_INPUT["sink_name"])

        modules = self.pulse.module_list()
        removed_count = 0

        for module in modules:
            if module.name == "module-null-sink" and module.argument:
                for sink_name in virtual_sink_names:
                    if f"sink_name={sink_name}" in module.argument:
                        try:
                            self.pulse.module_unload(module.index)
                            print(
                                f"  Removed existing: {sink_name} (module {module.index})"
                            )
                            removed_count += 1
                        except Exception as e:
                            print(f"  Failed to remove {sink_name}: {e}")
                        break

        if removed_count == 0:
            print("  No existing virtual devices found")

    def initialize_virtual_outputs(self):
        """Create all virtual output devices."""
        default_sink = DeviceQuery.get_default_sink()
        if not default_sink:
            print("No default sink found, skipping virtual device creation")
            return

        print(f"Creating virtual outputs based on: {default_sink.description}")

        for profile in self.VIRTUAL_OUTPUTS:
            try:
                sink_name = profile["sink_name"]
                description = profile["name"].replace(" ", ".")
                args = f"sink_name={sink_name} sink_properties=device.description={description}"
                module_id = self.pulse.module_load("module-null-sink", args)

                device: VirtualDevice = {
                    "key": profile["key"],
                    "name": profile["name"],
                    "sink_name": profile["sink_name"],
                    "module_id": module_id,
                    "target_sink": default_sink.name,
                    "loopback_module_id": None,
                }
                self.created_devices.append(device)
                print(f"  Created: {profile['name']} (module {module_id})")

                # Set initial volume to 80% and unmute
                try:
                    sinks = self.pulse.sink_list()
                    for sink in sinks:
                        if sink.name == sink_name:
                            self.pulse.volume_set_all_chans(sink, 0.8)
                            self.pulse.mute(sink, False)
                            print("    Set volume: 80% (unmuted)")
                            break
                except Exception as e:
                    print(f"    Failed to set initial volume: {e}")

                # Create loopback to default sink
                try:
                    monitor_source = f"{sink_name}.monitor"
                    loopback_args = f"source={monitor_source} sink={default_sink.name}"
                    loopback_id = self.pulse.module_load(
                        "module-loopback", loopback_args
                    )
                    device["loopback_module_id"] = loopback_id
                    print(f"    Routed to: {default_sink.description}")
                except Exception as e:
                    print(f"    Failed to create loopback: {e}")
            except Exception as e:
                print(f"  Failed to create {profile['name']}: {e}")

    def initialize_virtual_input(self):
        """Create the virtual input device."""
        print("Creating virtual input...")
        default_source = DeviceQuery.get_default_source()

        try:
            sink_name = self.VIRTUAL_INPUT["sink_name"]
            description = self.VIRTUAL_INPUT["name"].replace(" ", ".")
            args = f"sink_name={sink_name} sink_properties=device.description={description}"
            module_id = self.pulse.module_load("module-null-sink", args)

            self.virtual_input = {
                "key": self.VIRTUAL_INPUT["key"],
                "name": self.VIRTUAL_INPUT["name"],
                "sink_name": self.VIRTUAL_INPUT["sink_name"],
                "module_id": module_id,
                "target_source": default_source.name if default_source else None,
                "loopback_module_id": None,
            }
            print(f"  Created: {self.VIRTUAL_INPUT['name']} (module {module_id})")

            # Create loopback from default source
            if default_source:
                try:
                    loopback_args = f"source={default_source.name} sink={sink_name}"
                    loopback_id = self.pulse.module_load(
                        "module-loopback", loopback_args
                    )
                    self.virtual_input["loopback_module_id"] = loopback_id
                    print(f"    Routed from: {default_source.description}")
                except Exception as e:
                    print(f"    Failed to create loopback: {e}")
        except Exception as e:
            print(f"  Failed to create virtual input: {e}")
            self.virtual_input = None

    def cleanup(self):
        """Remove all created virtual devices."""
        print("Cleaning up virtual devices...")

        import time

        # Step 0: First disconnect loopbacks to stop audio feedback loops
        try:
            for device in self.created_devices:
                if device["loopback_module_id"] is not None:
                    try:
                        self.pulse.module_unload(device["loopback_module_id"])
                        device["loopback_module_id"] = None
                        print(f"  Disconnected loopback for {device['name']}")
                    except Exception as e:
                        print(f"  Failed to remove loopback for {device['name']}: {e}")

            if (
                self.virtual_input is not None
                and self.virtual_input["loopback_module_id"] is not None
            ):
                try:
                    self.pulse.module_unload(self.virtual_input["loopback_module_id"])
                    self.virtual_input["loopback_module_id"] = None
                    print("  Disconnected loopback for virtual input")
                except Exception as e:
                    print(f"  Failed to remove virtual input loopback: {e}")

            # Let disconnection settle
            time.sleep(0.1)
        except Exception as e:
            print(f"  Failed to disconnect loopbacks: {e}")

        # Step 1: Move all audio streams away from virtual devices to default sink
        try:
            # Get the actual default sink from server info
            server_info = self.pulse.server_info()
            default_sink_name = server_info.default_sink_name

            sinks = self.pulse.sink_list()
            default_sink = None
            virtual_sink_indices = set()
            virtual_sink_objects = []
            virtual_sink_names = [d["sink_name"] for d in self.created_devices]
            if self.virtual_input:
                virtual_sink_names.append(self.virtual_input["sink_name"])

            # Find default sink object and collect virtual sink indices
            for sink in sinks:
                if sink.name == default_sink_name:
                    default_sink = sink
                    print(f"  Default sink: {sink.description} ({sink.name})")
                elif sink.name in virtual_sink_names:
                    virtual_sink_indices.add(sink.index)
                    virtual_sink_objects.append(sink)

            # Mute all virtual sinks completely
            for sink in virtual_sink_objects:
                try:
                    self.pulse.volume_set_all_chans(sink, 0)
                    self.pulse.mute(sink, True)
                except Exception as e:
                    print(f"  Failed to mute {sink.name}: {e}")

            # Move all sink inputs away from virtual sinks to default
            if default_sink:
                moved_count = 0
                for sink_input in self.pulse.sink_input_list():
                    if sink_input.sink in virtual_sink_indices:
                        try:
                            # Mute the stream itself during transition
                            try:
                                self.pulse.mute(sink_input, True)
                            except Exception:
                                pass

                            print(
                                f"  Moving stream '{sink_input.name}' (#{sink_input.index}) to {default_sink.description}"
                            )
                            self.pulse.sink_input_move(
                                sink_input.index, default_sink.index
                            )

                            # Unmute after moving
                            try:
                                self.pulse.mute(sink_input, False)
                            except Exception:
                                pass

                            moved_count += 1
                        except Exception as e:
                            print(f"  Failed to move stream {sink_input.index}: {e}")
                if moved_count > 0:
                    print(f"  Moved {moved_count} audio stream(s) to default sink")
            else:
                print(f"  Warning: Could not find default sink '{default_sink_name}'")
        except Exception as e:
            print(f"  Failed to move audio streams: {e}")

        # Let everything settle before unloading devices
        time.sleep(0.3)

        # Step 2: Remove null-sink modules (loopbacks already removed in Step 0)
        for device in self.created_devices:
            if device["module_id"] is not None:
                try:
                    self.pulse.module_unload(device["module_id"])
                    print(f"  Removed: {device['name']}")
                except Exception as e:
                    print(f"  Failed to remove {device['name']}: {e}")

        self.created_devices.clear()

        if self.virtual_input is not None:
            if self.virtual_input["module_id"] is not None:
                try:
                    self.pulse.module_unload(self.virtual_input["module_id"])
                    print(f"  Removed: {self.virtual_input['name']}")
                except Exception as e:
                    print(f"  Failed to remove virtual input: {e}")

            self.virtual_input = None

    def get_virtual_outputs(self):
        """Get all created virtual output devices with their status."""
        return [
            {
                "key": dev["key"],
                "name": dev["name"],
                "sink_name": dev["sink_name"],
                "module_id": dev["module_id"],
                "target_sink": dev["target_sink"],
                "device": DeviceQuery.get_sink_details(dev["target_sink"]),
                "loopback_module_id": dev["loopback_module_id"],
                "category": "virtual_output",
            }
            for dev in self.created_devices
        ]

    def get_virtual_input(self):
        """Get the virtual input device."""
        if self.virtual_input is None:
            return None

        return {
            "key": self.virtual_input["key"],
            "name": self.virtual_input["name"],
            "sink_name": self.virtual_input["sink_name"],
            "monitor_source": f"{self.virtual_input['sink_name']}.monitor",
            "module_id": self.virtual_input["module_id"],
            "target_source": self.virtual_input["target_source"],
            "device": DeviceQuery.get_source_details(
                self.virtual_input["target_source"]
            ),
            "loopback_module_id": self.virtual_input["loopback_module_id"],
            "category": "virtual_input",
        }

    def __exit__(self):
        self.cleanup()
        return False
