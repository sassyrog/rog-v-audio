/**
 * Composable for PyWebView API communication
 * Handles bridge detection, API calls, and mock data for development
 */

import { ref, type Ref } from "vue";
import type {
  AudioSink,
  AudioModule,
  PhysicalDevice,
  VirtualOutput,
  VirtualInput,
  ApiResponse,
  VolumeInfo,
  Application
} from "@/types/audio";

const PYWEBVIEW_BRIDGE_TIMEOUT_MS = 5000;

export function usePyWebView() {
  const isBridgeAvailable: Ref<boolean | null> = ref(null);
  const isLoading = ref(false);

  /**
   * Wait for PyWebView bridge to be ready
   */
  async function waitForBridgeReady(timeoutMs = PYWEBVIEW_BRIDGE_TIMEOUT_MS): Promise<boolean> {
    // Check if API is already available and has methods
    if (typeof window.pywebview !== "undefined" &&
      window.pywebview.api &&
      typeof (window.pywebview.api as any).get_physical_outputs === "function") {
      return true;
    }

    return new Promise((resolve) => {
      let attempts = 0;
      const maxAttempts = Math.floor(timeoutMs / 100);

      const checkReady = () => {
        if (typeof window.pywebview !== "undefined" &&
          window.pywebview.api &&
          typeof (window.pywebview.api as any).get_physical_outputs === "function") {
          clearInterval(checkInterval);
          resolve(true);
          return;
        }

        attempts++;
        if (attempts >= maxAttempts) {
          clearInterval(checkInterval);
          resolve(false);
        }
      };

      const checkInterval = setInterval(checkReady, 100);

      // Also listen for the pywebviewready event as a fallback
      const onReady = () => {
        clearInterval(checkInterval);
        // Give it a moment for methods to be available
        setTimeout(() => resolve(true), 100);
      };

      window.addEventListener("pywebviewready", onReady, { once: true });
    });
  }

  /**
   * Initialize the PyWebView bridge connection
   */
  async function initializeBridge() {
    if (isBridgeAvailable.value !== null) {
      return isBridgeAvailable.value;
    }

    const available = await waitForBridgeReady();
    isBridgeAvailable.value = available;

    if (!available) {
      console.warn("PyWebView bridge not detected. Using mock data.");
    }

    return available;
  }

  /**
   * Generic API call handler
   */
  async function callAPI<T = unknown>(method: string, ...args: unknown[]): Promise<T> {
    try {
      isLoading.value = true;

      // Ensure bridge is initialized
      if (isBridgeAvailable.value === null) {
        await initializeBridge();
      }

      // Throw error if bridge is unavailable
      if (!isBridgeAvailable.value) {
        throw new Error("PyWebView bridge not available. Ensure app is running in desktop mode.");
      }

      const api = window.pywebview?.api;
      if (!api || typeof (api as any)[method] !== "function") {
        throw new Error(`API method not available: ${method}`);
      }

      return await (api as any)[method](...args);
    } catch (error) {
      console.error(`API call failed: ${method}`, error);
      throw error;
    } finally {
      isLoading.value = false;
    }
  }

  // ============================================================================
  // Specific API Methods
  // ============================================================================

  async function listSinks(): Promise<AudioSink[]> {
    return callAPI<AudioSink[]>("list_sinks");
  }

  async function getVirtualModules(): Promise<AudioModule[]> {
    return callAPI<AudioModule[]>("get_virtual_modules");
  }

  async function createVirtualSetup(
    physicalSink: string,
    virtual1: string,
    virtual2: string
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("create_virtual_setup", physicalSink, virtual1, virtual2);
  }

  async function removeModule(moduleId: number): Promise<ApiResponse> {
    return callAPI<ApiResponse>("remove_module", moduleId);
  }

  async function getPhysicalOutputs(): Promise<PhysicalDevice[]> {
    return callAPI<PhysicalDevice[]>("get_physical_outputs");
  }

  async function getPhysicalInputs(): Promise<PhysicalDevice[]> {
    return callAPI<PhysicalDevice[]>("get_physical_inputs");
  }

  async function getVirtualOutputs(): Promise<VirtualOutput[]> {
    return callAPI<VirtualOutput[]>("get_virtual_outputs");
  }

  async function getVirtualInput(): Promise<VirtualInput | null> {
    return callAPI<VirtualInput | null>("get_virtual_input");
  }

  async function changeVirtualOutputSink(
    virtualKey: string,
    targetSinkName: string
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("change_virtual_output_sink", virtualKey, targetSinkName);
  }

  async function changeAllVirtualOutputsSink(targetSinkName: string): Promise<ApiResponse> {
    return callAPI<ApiResponse>("change_all_virtual_outputs_sink", targetSinkName);
  }

  async function changeVirtualInputSource(targetSourceName: string): Promise<ApiResponse> {
    return callAPI<ApiResponse>("change_virtual_input_source", targetSourceName);
  }

  async function checkAndFixDisconnectedDevices(): Promise<ApiResponse> {
    return callAPI<ApiResponse>("check_and_fix_disconnected_devices");
  }

  // Volume Control Methods
  async function setVirtualOutputVolume(
    virtualKey: string,
    volume: number
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("set_virtual_output_volume", virtualKey, volume);
  }

  async function muteVirtualOutput(
    virtualKey: string,
    mute: boolean
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("mute_virtual_output", virtualKey, mute);
  }

  async function getVirtualOutputVolume(virtualKey: string): Promise<VolumeInfo> {
    return callAPI<VolumeInfo>("get_virtual_output_volume", virtualKey);
  }

  async function getActiveApplications(): Promise<Application[]> {
    return callAPI<Application[]>("get_active_applications");
  }

  async function setApplicationVolume(
    streamIndex: number,
    volume: number
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("set_application_volume", streamIndex, volume);
  }

  async function muteApplication(
    streamIndex: number,
    mute: boolean
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("mute_application", streamIndex, mute);
  }

  async function moveApplicationToVirtualOutput(
    streamIndex: number,
    virtualKey: string
  ): Promise<ApiResponse> {
    return callAPI<ApiResponse>("move_application_to_virtual_output", streamIndex, virtualKey);
  }

  async function setVirtualInputVolume(volume: number): Promise<ApiResponse> {
    return callAPI<ApiResponse>("set_virtual_input_volume", volume);
  }

  async function muteVirtualInput(mute: boolean): Promise<ApiResponse> {
    return callAPI<ApiResponse>("mute_virtual_input", mute);
  }

  async function getVirtualInputVolume(): Promise<VolumeInfo> {
    return callAPI<VolumeInfo>("get_virtual_input_volume");
  }

  return {
    // State
    isBridgeAvailable,
    isLoading,

    // Methods
    initializeBridge,
    listSinks,
    getVirtualModules,
    getPhysicalOutputs,
    getPhysicalInputs,
    getVirtualOutputs,
    getVirtualInput,
    createVirtualSetup,
    removeModule,
    changeVirtualOutputSink,
    changeAllVirtualOutputsSink,
    changeVirtualInputSource,
    checkAndFixDisconnectedDevices,
    // Volume Control
    setVirtualOutputVolume,
    muteVirtualOutput,
    getVirtualOutputVolume,
    getActiveApplications,
    setApplicationVolume,
    muteApplication,
    moveApplicationToVirtualOutput,
    setVirtualInputVolume,
    muteVirtualInput,
    getVirtualInputVolume,
  };
}
