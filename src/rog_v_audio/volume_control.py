"""
Volume and audio control operations.
Handles volume, mute, and per-application controls.
"""

import pulsectl
from typing import List, Dict, Any


class VolumeControl:
    """Handles all volume and mute operations."""

    @staticmethod
    def set_sink_volume(sink_name: str, volume: float):
        """
        Set volume for a sink.

        Args:
            sink_name: Name of the sink
            volume: Volume level (0.0 to 1.0 for normal, >1.0 for amplification)
        """
        with pulsectl.Pulse("audio-control") as pulse:
            sinks = pulse.sink_list()
            for sink in sinks:
                if sink.name == sink_name:
                    pulse.volume_set_all_chans(sink, volume)
                    return
            raise ValueError(f"Sink '{sink_name}' not found")

    @staticmethod
    def set_source_volume(source_name: str, volume: float):
        """
        Set volume for a source.

        Args:
            source_name: Name of the source
            volume: Volume level (0.0 to 1.0 for normal, >1.0 for amplification)
        """
        with pulsectl.Pulse("audio-control") as pulse:
            sources = pulse.source_list()
            for source in sources:
                if source.name == source_name:
                    pulse.volume_set_all_chans(source, volume)
                    return
            raise ValueError(f"Source '{source_name}' not found")

    @staticmethod
    def mute_sink(sink_name: str, mute: bool):
        """
        Mute or unmute a sink.

        Args:
            sink_name: Name of the sink
            mute: True to mute, False to unmute
        """
        with pulsectl.Pulse("audio-control") as pulse:
            sinks = pulse.sink_list()
            for sink in sinks:
                if sink.name == sink_name:
                    pulse.mute(sink, mute=mute)
                    return
            raise ValueError(f"Sink '{sink_name}' not found")

    @staticmethod
    def mute_source(source_name: str, mute: bool):
        """
        Mute or unmute a source.

        Args:
            source_name: Name of the source
            mute: True to mute, False to unmute
        """
        with pulsectl.Pulse("audio-control") as pulse:
            sources = pulse.source_list()
            for source in sources:
                if source.name == source_name:
                    pulse.mute(source, mute=mute)
                    return
            raise ValueError(f"Source '{source_name}' not found")

    @staticmethod
    def get_sink_volume(sink_name: str) -> Dict[str, Any]:
        """
        Get volume and mute state for a sink.

        Returns:
            dict with 'volume', 'muted', 'channels', 'channel_volumes'
        """
        with pulsectl.Pulse("audio-control") as pulse:
            sinks = pulse.sink_list()
            for sink in sinks:
                if sink.name == sink_name:
                    return {
                        "volume": sink.volume.value_flat,
                        "muted": bool(sink.mute),
                        "channels": len(sink.volume.values),
                        "channel_volumes": list(sink.volume.values),
                    }
            raise ValueError(f"Sink '{sink_name}' not found")

    @staticmethod
    def get_source_volume(source_name: str) -> Dict[str, Any]:
        """
        Get volume and mute state for a source.

        Returns:
            dict with 'volume', 'muted', 'channels', 'channel_volumes'
        """
        with pulsectl.Pulse("audio-control") as pulse:
            sources = pulse.source_list()
            for source in sources:
                if source.name == source_name:
                    return {
                        "volume": source.volume.value_flat,
                        "muted": bool(source.mute),
                        "channels": len(source.volume.values),
                        "channel_volumes": list(source.volume.values),
                    }
            raise ValueError(f"Source '{source_name}' not found")

    @staticmethod
    def get_active_applications() -> List[Dict[str, Any]]:
        """
        Get all applications currently playing audio.
        Filters out system streams (loopbacks, monitors, etc.) to show only real applications.

        Returns:
            List of dicts with application info and volume state
        """
        with pulsectl.Pulse("audio-control") as pulse:
            # Build a map of sink index to sink info
            sink_map = {}
            for sink in pulse.sink_list():
                sink_map[sink.index] = {
                    "name": sink.name,
                    "description": sink.description,
                }

            apps = []
            for stream in pulse.sink_input_list():
                app_name = stream.proplist.get("application.name", "Unknown")
                app_process = stream.proplist.get("application.process.binary", "")

                # Filter out system streams - skip loopback modules
                module_stream_id = stream.proplist.get("module-stream-restore.id")
                if module_stream_id and "loopback" in module_stream_id.lower():
                    continue

                # Skip streams that are clearly not applications (no name AND no process)
                if app_name == "Unknown" and not app_process:
                    continue

                sink_info = sink_map.get(stream.sink, {})
                sink_name = sink_info.get("name", "")

                # Try to identify which virtual output this is
                virtual_key = None
                if sink_name.startswith("rog_v_"):
                    # Extract key from sink name (e.g., "rog_v_gaming" -> "gaming")
                    virtual_key = sink_name[6:]  # Remove "rog_v_" prefix

                apps.append(
                    {
                        "index": stream.index,
                        "name": app_name,
                        "process": app_process,
                        "pid": stream.proplist.get("application.process.id", ""),
                        "icon_name": stream.proplist.get("application.icon_name", ""),
                        "volume": stream.volume.value_flat,
                        "muted": bool(stream.mute),
                        "sink_index": stream.sink,  # Sink index (numeric)
                        "sink_name": sink_name,  # Sink name (e.g., "rog_v_gaming")
                        "sink_description": sink_info.get("description", ""),
                        "virtual_output_key": virtual_key,  # e.g., "gaming", "chat", or None
                    }
                )
            return apps

    @staticmethod
    def set_application_volume_by_index(stream_index: int, volume: float):
        """
        Set volume for a specific application by its stream index.

        Args:
            stream_index: Index of the sink input
            volume: Volume level (0.0 to 1.0+)
        """
        with pulsectl.Pulse("audio-control") as pulse:
            for stream in pulse.sink_input_list():
                if stream.index == stream_index:
                    pulse.volume_set_all_chans(stream, volume)
                    return
            raise ValueError(f"Stream index {stream_index} not found")

    @staticmethod
    def set_application_volume_by_name(app_name: str, volume: float) -> int:
        """
        Set volume for applications matching a name.

        Args:
            app_name: Application name to search for (case-insensitive, partial match)
            volume: Volume level (0.0 to 1.0+)

        Returns:
            Number of applications affected
        """
        count = 0
        with pulsectl.Pulse("audio-control") as pulse:
            for stream in pulse.sink_input_list():
                app = stream.proplist.get("application.name", "").lower()
                if app_name.lower() in app:
                    pulse.volume_set_all_chans(stream, volume)
                    count += 1
        return count

    @staticmethod
    def mute_application_by_index(stream_index: int, mute: bool):
        """
        Mute or unmute a specific application by its stream index.

        Args:
            stream_index: Index of the sink input
            mute: True to mute, False to unmute
        """
        with pulsectl.Pulse("audio-control") as pulse:
            for stream in pulse.sink_input_list():
                if stream.index == stream_index:
                    pulse.mute(stream, mute=mute)
                    return
            raise ValueError(f"Stream index {stream_index} not found")

    @staticmethod
    def move_application_to_sink(stream_index: int, sink_name: str):
        """
        Move an application to a different sink.

        Args:
            stream_index: Index of the sink input
            sink_name: Target sink name
        """
        with pulsectl.Pulse("audio-control") as pulse:
            pulse.sink_input_move(stream_index, sink_name)
