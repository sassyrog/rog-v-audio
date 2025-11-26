#!/usr/bin/env python3
"""
Test script for new virtual audio features:
1. Virtual mic input routing
2. Device details in virtual device info
3. Graceful handling of disconnected devices
"""

import sys

sys.path.insert(0, "src")

from rog_v_audio.audio_manager import AudioManager
import time


def print_separator():
    print("\n" + "=" * 70 + "\n")


def test_device_details():
    """Test feature 2: Device details in virtual device info"""
    print("TEST 1: Device Details in Virtual Device Info")
    print_separator()

    manager = AudioManager()

    # Test virtual outputs
    print("Virtual Outputs with Device Details:")
    outputs = manager.get_virtual_outputs()
    for output in outputs:
        print(f"\n  {output['name']}")
        print(f"    Key: {output['key']}")
        print(f"    Target Sink: {output['target_sink']}")
        if output["device"]:
            print(f"    Device:")
            print(f"      Name: {output['device']['name']}")
            print(f"      Description: {output['device']['description']}")
            print(f"      Index: {output['device']['index']}")
        else:
            print(f"    Device: Not routed")

    # Test virtual input
    print("\n\nVirtual Input with Device Details:")
    virtual_input = manager.get_virtual_input()
    if virtual_input:
        print(f"  {virtual_input['name']}")
        print(f"    Key: {virtual_input['key']}")
        print(f"    Target Source: {virtual_input['target_source']}")
        if virtual_input["device"]:
            print(f"    Device:")
            print(f"      Name: {virtual_input['device']['name']}")
            print(f"      Description: {virtual_input['device']['description']}")
            print(f"      Index: {virtual_input['device']['index']}")
        else:
            print(f"    Device: Not routed")

    manager.cleanup()
    print_separator()
    return True


def test_virtual_mic_routing():
    """Test feature 1: Virtual mic input routing"""
    print("TEST 2: Virtual Mic Input Routing")
    print_separator()

    manager = AudioManager()

    # Get available physical inputs
    physical_inputs = manager.get_physical_inputs()
    print(f"Available Physical Inputs ({len(physical_inputs)}):")
    for i, input_dev in enumerate(physical_inputs, 1):
        print(f"  {i}. {input_dev['description']}")
        print(f"     Name: {input_dev['name']}")

    if len(physical_inputs) < 2:
        print("\n⚠️  Need at least 2 physical inputs to test switching")
        manager.cleanup()
        return False

    # Get current virtual input
    virtual_input = manager.get_virtual_input()
    if not virtual_input:
        print("\n❌ Virtual input not created")
        manager.cleanup()
        return False

    print(f"\n\nCurrent Virtual Mic Routing:")
    print(
        f"  From: {virtual_input['device']['description'] if virtual_input['device'] else 'None'}"
    )

    # Try to switch to another input
    new_source = physical_inputs[1]["name"]
    print(f"\n\nChanging virtual mic to: {physical_inputs[1]['description']}")

    try:
        manager.change_virtual_input_source(new_source)
        print("✅ Successfully changed virtual mic source")

        # Verify the change
        virtual_input = manager.get_virtual_input()
        if virtual_input["target_source"] == new_source:
            print(f"✅ Verified: Now using {virtual_input['device']['description']}")
        else:
            print("❌ Verification failed: Target source didn't update")
            return False

    except Exception as e:
        print(f"❌ Failed to change virtual mic source: {e}")
        return False
    finally:
        manager.cleanup()

    print_separator()
    return True


def test_disconnection_handling():
    """Test feature 3: Graceful handling of disconnected devices"""
    print("TEST 3: Disconnected Device Handling")
    print_separator()

    manager = AudioManager()

    # Check current state
    print("Checking for disconnected devices...")
    result = manager.check_and_fix_disconnected_devices()

    print(f"\nFixed: {len(result['fixed'])} device(s)")
    for fix in result["fixed"]:
        print(f"  • {fix['device']}")
        print(f"    Old: {fix['old_target']}")
        print(f"    New: {fix['new_target']}")

    if result["errors"]:
        print(f"\nErrors: {len(result['errors'])}")
        for error in result["errors"]:
            print(f"  • {error}")
    else:
        print("\n✅ No errors")

    if not result["fixed"] and not result["errors"]:
        print("\n✅ All devices properly connected")

    manager.cleanup()
    print_separator()
    return True


def main():
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║       ROG Virtual Audio - New Features Test Suite                 ║")
    print("╚════════════════════════════════════════════════════════════════════╝")

    results = {}

    try:
        results["device_details"] = test_device_details()
        time.sleep(1)

        results["virtual_mic_routing"] = test_virtual_mic_routing()
        time.sleep(1)

        results["disconnection_handling"] = test_disconnection_handling()

    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback

        traceback.print_exc()
        return 1

    # Summary
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║                         Test Summary                               ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()

    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {status}: {test_name.replace('_', ' ').title()}")

    print()

    all_passed = all(results.values())
    if all_passed:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
