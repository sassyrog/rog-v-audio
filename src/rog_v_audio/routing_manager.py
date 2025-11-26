"""
Routing management - handles changing virtual device routing.
Manages loopback connections between virtual and physical devices.
"""

import pulsectl
from .virtual_device_manager import VirtualDeviceManager


class RoutingManager:
    """Manages routing of virtual devices to physical devices."""

    def __init__(self, pulse_connection, virtual_device_manager):
        self.pulse = pulse_connection
        self.device_manager = virtual_device_manager

    def change_virtual_output_sink(self, virtual_key: str, target_sink_name: str):
        """Change the physical sink that a virtual output routes to."""
        device = None
        for dev in self.device_manager.created_devices:
            if dev["key"] == virtual_key:
                device = dev
                break

        if device is None:
            raise ValueError(f"Virtual output '{virtual_key}' not found")

        if device["module_id"] is None:
            raise ValueError(f"Virtual output '{virtual_key}' is not active")

        # Remove existing loopback
        if device["loopback_module_id"] is not None:
            try:
                self.pulse.module_unload(device["loopback_module_id"])
                print(
                    f"  🔌 Disconnected {device['name']} from {device['target_sink']}"
                )
            except Exception as e:
                print(f"  ⚠️ Failed to unload old loopback: {e}")

        # Create new loopback
        monitor_source = f"{device['sink_name']}.monitor"
        loopback_args = f"source={monitor_source} sink={target_sink_name}"
        try:
            loopback_id = self.pulse.module_load("module-loopback", loopback_args)
            device["loopback_module_id"] = loopback_id
            device["target_sink"] = target_sink_name

            # Get sink description for logging
            sink_desc = target_sink_name
            try:
                with pulsectl.Pulse("virtual-audio-query") as pulse:
                    sinks = pulse.sink_list()
                    for sink in sinks:
                        if sink.name == target_sink_name:
                            sink_desc = sink.description
                            break
            except Exception:
                pass

            print(f"  ✅ Connected {device['name']} to {sink_desc}")
        except Exception as e:
            device["loopback_module_id"] = None
            device["target_sink"] = None
            raise Exception(f"Failed to create loopback: {e}")

    def change_all_virtual_outputs_sink(self, target_sink_name: str):
        """Change the physical sink for all virtual outputs."""
        errors = []
        successes = []

        for device in self.device_manager.created_devices:
            try:
                self.change_virtual_output_sink(device["key"], target_sink_name)
                successes.append(device["name"])
            except Exception as e:
                errors.append(f"{device['name']}: {e}")

        if errors:
            error_msg = "; ".join(errors)
            raise Exception(f"Some outputs failed: {error_msg}")

        return successes

    def change_virtual_input_source(self, target_source_name: str):
        """Change the physical source that the virtual input routes from."""
        virtual_input = self.device_manager.virtual_input

        if virtual_input is None:
            raise ValueError("Virtual input is not active")

        if virtual_input["module_id"] is None:
            raise ValueError("Virtual input module is not active")

        # Remove existing loopback
        if virtual_input["loopback_module_id"] is not None:
            try:
                self.pulse.module_unload(virtual_input["loopback_module_id"])
                print(
                    f"  🔌 Disconnected {virtual_input['name']} from {virtual_input['target_source']}"
                )
            except Exception as e:
                print(f"  ⚠️ Failed to unload old loopback: {e}")

        # Create new loopback
        loopback_args = f"source={target_source_name} sink={virtual_input['sink_name']}"
        try:
            loopback_id = self.pulse.module_load("module-loopback", loopback_args)
            virtual_input["loopback_module_id"] = loopback_id
            virtual_input["target_source"] = target_source_name

            # Get source description for logging
            source_desc = target_source_name
            try:
                with pulsectl.Pulse("virtual-audio-query") as pulse:
                    sources = pulse.source_list()
                    for source in sources:
                        if source.name == target_source_name:
                            source_desc = source.description
                            break
            except Exception:
                pass

            print(f"  ✅ Connected {virtual_input['name']} from {source_desc}")
        except Exception as e:
            virtual_input["loopback_module_id"] = None
            virtual_input["target_source"] = None
            raise Exception(f"Failed to create loopback: {e}")

    def check_and_fix_disconnected_devices(self):
        """Check for disconnected physical devices and reroute."""
        fixed = []
        errors = []

        # Get current available devices
        try:
            with pulsectl.Pulse("virtual-audio-query") as pulse:
                sinks = pulse.sink_list()
                sources = pulse.source_list()
                available_sink_names = {s.name for s in sinks}
                available_source_names = {s.name for s in sources}
        except Exception as e:
            return {"fixed": [], "errors": [f"Failed to query devices: {e}"]}

        # Check virtual outputs
        for device in self.device_manager.created_devices:
            target_sink = device["target_sink"]
            if target_sink and target_sink not in available_sink_names:
                print(
                    f"⚠️ Device {device['name']} target sink '{target_sink}' is disconnected"
                )

                physical_sinks = self._get_physical_outputs()
                if physical_sinks:
                    new_sink = physical_sinks[0]["name"]
                    try:
                        self.change_virtual_output_sink(device["key"], new_sink)
                        fixed.append(
                            {
                                "device": device["name"],
                                "old_target": target_sink,
                                "new_target": new_sink,
                            }
                        )
                        print(f"  ✅ Rerouted to {physical_sinks[0]['description']}")
                    except Exception as e:
                        errors.append(f"{device['name']}: {e}")
                else:
                    errors.append(f"{device['name']}: No available physical sinks")

        # Check virtual input
        virtual_input = self.device_manager.virtual_input
        if virtual_input:
            target_source = virtual_input["target_source"]
            if target_source and target_source not in available_source_names:
                print(
                    f"⚠️ Virtual input target source '{target_source}' is disconnected"
                )

                physical_sources = self._get_physical_inputs()
                if physical_sources:
                    new_source = physical_sources[0]["name"]
                    try:
                        self.change_virtual_input_source(new_source)
                        fixed.append(
                            {
                                "device": virtual_input["name"],
                                "old_target": target_source,
                                "new_target": new_source,
                            }
                        )
                        print(
                            f"  ✅ Rerouted from {physical_sources[0]['description']}"
                        )
                    except Exception as e:
                        errors.append(f"{virtual_input['name']}: {e}")
                else:
                    errors.append(
                        f"{virtual_input['name']}: No available physical sources"
                    )

        return {"fixed": fixed, "errors": errors}

    def _get_physical_outputs(self):
        """Get physical outputs (helper for disconnection checking)."""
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

    def _get_physical_inputs(self):
        """Get physical inputs (helper for disconnection checking)."""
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
