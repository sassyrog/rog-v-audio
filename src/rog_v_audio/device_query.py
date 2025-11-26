"""
Device query and information utilities for PulseAudio/PipeWire.
Handles reading device states and properties.
"""

import pulsectl


class DeviceQuery:
    """Handles querying physical and virtual audio devices."""

    @staticmethod
    def get_sink_details(sink_name: str | None) -> dict | None:
        """Get details of a physical sink by name."""
        if not sink_name:
            return None
        try:
            with pulsectl.Pulse("virtual-audio-query") as pulse:
                sinks = pulse.sink_list()
                for sink in sinks:
                    if sink.name == sink_name:
                        return {
                            "name": sink.name,
                            "description": sink.description,
                            "index": sink.index,
                        }
        except Exception as e:
            print(f"Error getting sink details: {e}")
        return None

    @staticmethod
    def get_source_details(source_name: str | None) -> dict | None:
        """Get details of a physical source by name."""
        if not source_name:
            return None
        try:
            with pulsectl.Pulse("virtual-audio-query") as pulse:
                sources = pulse.source_list()
                for source in sources:
                    if source.name == source_name:
                        return {
                            "name": source.name,
                            "description": source.description,
                            "index": source.index,
                        }
        except Exception as e:
            print(f"Error getting source details: {e}")
        return None

    @staticmethod
    def get_default_sink():
        """Get the default output device."""
        try:
            with pulsectl.Pulse("virtual-audio-query") as pulse:
                server_info = pulse.server_info()
                default_sink_name = server_info.default_sink_name
                print(f"Default sink name: {default_sink_name}")
                sinks = pulse.sink_list()
                for sink in sinks:
                    if sink.name == default_sink_name:
                        return sink
        except Exception as e:
            print(f"Error getting default sink: {e}")
        return None

    @staticmethod
    def get_default_source():
        """Get the default input device."""
        try:
            with pulsectl.Pulse("virtual-audio-query") as pulse:
                server_info = pulse.server_info()
                default_source_name = server_info.default_source_name
                print(f"Default source name: {default_source_name}")
                sources = pulse.source_list()
                for source in sources:
                    if source.name == default_source_name:
                        # Skip monitor sources
                        if ".monitor" not in source.name:
                            return source
        except Exception as e:
            print(f"Error getting default source: {e}")
        return None

    @staticmethod
    def list_sinks():
        """List all sinks."""
        with pulsectl.Pulse("virtual-audio-query") as pulse:
            return pulse.sink_list()

    @staticmethod
    def list_sources():
        """List all sources."""
        with pulsectl.Pulse("virtual-audio-query") as pulse:
            return pulse.source_list()

    @staticmethod
    def list_modules():
        """List all loaded modules."""
        with pulsectl.Pulse("virtual-audio-query") as pulse:
            return pulse.module_list()

    @staticmethod
    def get_virtual_sink_modules():
        """Get all null-sink and loopback modules."""
        modules = DeviceQuery.list_modules()
        virtual_modules = []
        for mod in modules:
            if mod.name in ("module-null-sink", "module-loopback"):
                virtual_modules.append(mod)
        return virtual_modules
