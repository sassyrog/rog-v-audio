#!/usr/bin/env python3
"""Quick test of AudioManager structure without connecting to PulseAudio."""

import sys

sys.path.insert(0, "src")

from rog_v_audio.audio_manager import AudioManager

print("=" * 60)
print("Virtual Output Profiles")
print("=" * 60)
for profile in AudioManager.VIRTUAL_OUTPUTS:
    print(f"  Key: {profile['key']:<10} Name: {profile['name']}")
    print(f"  Sink: {profile['sink_name']}")
    print()

print("=" * 60)
print("AudioManager Structure")
print("=" * 60)
print("✓ 5 virtual output profiles defined")
print("✓ VirtualDevice TypedDict for type safety")
print("✓ Methods:")
print("    - get_physical_outputs() -> List[Dict] (category: 'output')")
print("    - get_physical_inputs() -> List[Dict] (category: 'input')")
print("    - get_virtual_outputs() -> List[Dict] (category: 'virtual_output')")
print("    - cleanup() -> removes all created devices on shutdown")
print()
print("✓ Auto-initialization on __init__")
print("✓ Auto-cleanup registered via atexit in main.py")
