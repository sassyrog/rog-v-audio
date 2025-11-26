/**
 * Pinia store for audio device management
 * Manages state for sinks, modules, and status messages
 */

import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { usePyWebView } from "@/composables/usePyWebView";
import type {
  PhysicalDevice,
  VirtualOutput,
  VirtualInput,
  VolumeInfo,
  Application,
} from "@/types/audio";

export type StatusType = "info" | "success" | "error" | "";

export interface StatusMessage {
  text: string;
  type: StatusType;
}

export const useAudioStore = defineStore("audio", () => {
  // ============================================================================
  // State
  // ============================================================================

  const physicalOutputs = ref<PhysicalDevice[]>([]);
  const physicalInputs = ref<PhysicalDevice[]>([]);
  const virtualOutputs = ref<VirtualOutput[]>([]);
  const virtualInput = ref<VirtualInput | null>(null);
  const statusMessage = ref<StatusMessage>({ text: "", type: "" });
  const isLoadingOutputs = ref(false);
  const isLoadingInputs = ref(false);
  const isLoadingVirtual = ref(false);
  const isLoadingVirtualInput = ref(false);

  // Volume Control State
  const virtualOutputVolumes = ref<Record<string, VolumeInfo>>({});
  const activeApplications = ref<Application[]>([]);
  const isLoadingVolume = ref(false);
  const isLoadingApplications = ref(false);

  // Get PyWebView composable
  const pywebview = usePyWebView();

  // ============================================================================
  // Computed
  // ============================================================================

  const hasPhysicalOutputs = computed(() => physicalOutputs.value.length > 0);
  const hasPhysicalInputs = computed(() => physicalInputs.value.length > 0);
  const hasVirtualOutputs = computed(() => virtualOutputs.value.length > 0);
  const hasVirtualInput = computed(() => virtualInput.value !== null);
  const activeVirtualOutputs = computed(() =>
    virtualOutputs.value.filter((d) => d.module_id !== null)
  );
  const isLoading = computed(
    () =>
      isLoadingOutputs.value ||
      isLoadingInputs.value ||
      isLoadingVirtual.value ||
      isLoadingVirtualInput.value ||
      isLoadingVolume.value ||
      isLoadingApplications.value
  );

  function normalizeToPercent(value: number | undefined): number {
    if (typeof value !== "number" || Number.isNaN(value)) {
      return 0;
    }
    // Backend stores as 0.0-1.5, frontend displays as 0-150
    const normalized = value > 1.5 ? value / 100 : value;
    const clamped = Math.max(0, Math.min(1.5, normalized));
    return clamped * 100;
  }

  // Memoized loudest volume calculation to avoid recalculating on every access
  const _cachedLoudestVolume = ref(0);
  let _volumesCacheKey = "";

  function getLoudestVolumePercent(): number {
    const activeKeys = new Set(virtualOutputs.value.map((device) => device.key));
    // Create a cache key from current volumes
    const cacheKey = Array.from(activeKeys)
      .map((key) => `${key}:${virtualOutputVolumes.value[key]?.volume ?? 0}`)
      .join("|");

    // Return cached value if nothing changed
    if (cacheKey === _volumesCacheKey) {
      return _cachedLoudestVolume.value;
    }

    let maxPct = 0;
    for (const key of activeKeys) {
      const info = virtualOutputVolumes.value[key];
      if (!info) continue;
      // Use the flat volume field, which is the true device volume
      const pct = normalizeToPercent(info.volume);
      maxPct = Math.max(maxPct, pct);
    }

    const result = Math.round(Math.max(0, Math.min(150, maxPct)));
    _volumesCacheKey = cacheKey;
    _cachedLoudestVolume.value = result;
    return result;
  }

  // Master volume mirrors the loudest virtual output
  const masterVolume = computed(() => getLoudestVolumePercent());

  const allMuted = computed(() => {
    const keys = virtualOutputs.value.map((d) => d.key);
    if (keys.length === 0) return false;
    return keys.every((k) => virtualOutputVolumes.value[k]?.muted === true);
  });

  // ============================================================================
  // Actions
  // ============================================================================

  /**
   * Show a status message that auto-clears after 5 seconds
   */
  function showStatus(message: string, type: StatusType = "info") {
    statusMessage.value = { text: message, type };

    // Auto-clear after 5 seconds
    setTimeout(() => {
      if (statusMessage.value.text === message) {
        statusMessage.value = { text: "", type: "" };
      }
    }, 5000);
  }

  /**
   * Clear the status message immediately
   */
  function clearStatus() {
    statusMessage.value = { text: "", type: "" };
  }

  /**
   * Load all physical output devices
   */
  async function loadPhysicalOutputs() {
    try {
      isLoadingOutputs.value = true;
      const result = await pywebview.getPhysicalOutputs();

      if ("error" in result) {
        showStatus(`Error: ${(result as any).error}`, "error");
        physicalOutputs.value = [];
        return;
      }

      physicalOutputs.value = result;
    } catch (error) {
      console.error("Failed to load physical outputs:", error);
      showStatus("Failed to load physical outputs", "error");
      physicalOutputs.value = [];
    } finally {
      isLoadingOutputs.value = false;
    }
  }

  /**
   * Load all physical input devices (mics)
   */
  async function loadPhysicalInputs() {
    try {
      isLoadingInputs.value = true;
      const result = await pywebview.getPhysicalInputs();

      if ("error" in result) {
        showStatus(`Error: ${(result as any).error}`, "error");
        physicalInputs.value = [];
        return;
      }

      physicalInputs.value = result;
    } catch (error) {
      console.error("Failed to load physical inputs:", error);
      showStatus("Failed to load physical inputs", "error");
      physicalInputs.value = [];
    } finally {
      isLoadingInputs.value = false;
    }
  }

  /**
   * Load all virtual output devices with volume information
   */
  async function loadVirtualOutputs() {
    try {
      isLoadingVirtual.value = true;
      const result = await pywebview.getVirtualOutputs();

      if ("error" in result) {
        showStatus(`Error: ${(result as any).error}`, "error");
        virtualOutputs.value = [];
        virtualOutputVolumes.value = {};
        return;
      }

      // Batch volume updates to avoid multiple reactive updates
      const volumeUpdates: Record<string, VolumeInfo> = {};

      // Load volume information for each virtual output and reconcile
      const outputsWithVolumes = await Promise.all(
        result.map(async (output) => {
          try {
            const volumeInfo = await pywebview.getVirtualOutputVolume(output.key);
            if (!("error" in volumeInfo)) {
              volumeUpdates[output.key] = volumeInfo;
              return { ...output, volume: volumeInfo };
            }
          } catch (error) {
            console.error(`Failed to load volume for ${output.key}:`, error);
          }
          return output;
        })
      );

      // Single reactive update for all volumes
      virtualOutputVolumes.value = { ...virtualOutputVolumes.value, ...volumeUpdates };
      virtualOutputs.value = outputsWithVolumes;
    } catch (error) {
      console.error("Failed to load virtual outputs:", error);
      showStatus("Failed to load virtual outputs", "error");
      virtualOutputs.value = [];
    } finally {
      isLoadingVirtual.value = false;
    }
  }

  /**
   * Load virtual input device (virtual microphone)
   */
  async function loadVirtualInput() {
    try {
      isLoadingVirtualInput.value = true;
      const result = await pywebview.getVirtualInput();

      // Load volume info if virtual input exists
      if (result && !("error" in result)) {
        try {
          const volumeInfo = await pywebview.getVirtualInputVolume();
          if (!("error" in volumeInfo)) {
            virtualInput.value = { ...result, volume: volumeInfo };
          } else {
            virtualInput.value = result;
          }
        } catch (volError) {
          console.error("Failed to load virtual input volume:", volError);
          virtualInput.value = result;
        }
      } else {
        virtualInput.value = result;
      }
    } catch (error) {
      console.error("Failed to load virtual input:", error);
      showStatus("Failed to load virtual input", "error");
      virtualInput.value = null;
    } finally {
      isLoadingVirtualInput.value = false;
    }
  }

  /**
   * Refresh all device lists
   */
  async function refreshDevices() {
    await Promise.all([
      loadPhysicalOutputs(),
      loadPhysicalInputs(),
      loadVirtualOutputs(),
      loadVirtualInput(),
    ]);
    showStatus("Devices refreshed", "success");
  }

  /**
   * Remove a virtual output device by module ID
   */
  async function removeVirtualOutput(moduleId: number): Promise<boolean> {
    try {
      showStatus("Removing virtual device...", "info");
      const result = await pywebview.removeModule(moduleId);

      if (result.success) {
        showStatus(result.message || "Virtual device removed", "success");
        // Refresh device lists
        await refreshDevices();
        return true;
      } else {
        showStatus(`Failed: ${result.error}`, "error");
        return false;
      }
    } catch (error) {
      console.error("Failed to remove virtual output:", error);
      showStatus("Failed to remove virtual device", "error");
      return false;
    }
  }

  /**
   * Change the target physical sink for a specific virtual output
   */
  async function changeVirtualOutputSink(
    virtualKey: string,
    targetSinkName: string
  ): Promise<boolean> {
    try {
      showStatus("Changing output routing...", "info");
      const result = await pywebview.changeVirtualOutputSink(virtualKey, targetSinkName);

      if (result.success) {
        showStatus(result.message || "Routing changed", "success");
        // Refresh to update UI with new routing
        await loadVirtualOutputs();
        return true;
      } else {
        showStatus(`Failed: ${result.error}`, "error");
        return false;
      }
    } catch (error) {
      console.error("Failed to change virtual output sink:", error);
      showStatus("Failed to change routing", "error");
      return false;
    }
  }

  /**
   * Change the target physical sink for all virtual outputs
   */
  async function changeAllVirtualOutputsSink(targetSinkName: string): Promise<boolean> {
    try {
      showStatus("Changing routing for all outputs...", "info");
      const result = await pywebview.changeAllVirtualOutputsSink(targetSinkName);

      if (result.success) {
        showStatus(result.message || "All outputs routed successfully", "success");
        // Refresh to update UI with new routing
        await loadVirtualOutputs();
        return true;
      } else {
        showStatus(`Failed: ${result.error}`, "error");
        return false;
      }
    } catch (error) {
      console.error("Failed to change all virtual outputs sink:", error);
      showStatus("Failed to change routing for all outputs", "error");
      return false;
    }
  }

  /**
   * Change the target physical source for the virtual input
   */
  async function changeVirtualInputSource(targetSourceName: string): Promise<boolean> {
    try {
      showStatus("Changing virtual input routing...", "info");
      const result = await pywebview.changeVirtualInputSource(targetSourceName);

      if (result.success) {
        showStatus(result.message || "Virtual input routing changed", "success");
        // Refresh to update UI with new routing
        await loadVirtualInput();
        return true;
      } else {
        showStatus(`Failed: ${result.error}`, "error");
        return false;
      }
    } catch (error) {
      console.error("Failed to change virtual input source:", error);
      showStatus("Failed to change virtual input routing", "error");
      return false;
    }
  }

  /**
   * Check for disconnected devices and automatically reroute to available devices
   */
  async function checkAndFixDisconnectedDevices(): Promise<boolean> {
    try {
      showStatus("Checking for disconnected devices...", "info");
      const result = await pywebview.checkAndFixDisconnectedDevices();

      if (result.success) {
        const fixed = (result as any).fixed || [];
        if (fixed.length > 0) {
          showStatus(`Fixed ${fixed.length} disconnected device(s)`, "success");
          await refreshDevices();
        } else {
          showStatus("All devices connected properly", "success");
        }
        return true;
      } else {
        const errors = (result as any).errors || [];
        showStatus(`Failed to fix some devices: ${errors.join(", ")}`, "error");
        return false;
      }
    } catch (error) {
      console.error("Failed to check disconnected devices:", error);
      showStatus("Failed to check device connections", "error");
      return false;
    }
  }

  // ============================================================================
  // Volume Control Actions
  // ============================================================================

  // Suppress duplicate rapid sets per key
  const _lastSetVolume: Record<string, { v: number; t: number }> = {};

  /**
   * Set volume for a virtual output device
   */
  async function setVirtualOutputVolume(
    virtualKey: string,
    volume: number,
    options?: { silent?: boolean }
  ): Promise<boolean> {
    try {
      isLoadingVolume.value = true;
      // Accepts 0-150 percentage or 0.0-1.5 float; normalize to 0.0-1.5
      const normalized = Math.max(0, Math.min(1.5, volume > 1.5 ? volume / 100 : volume));

      // Suppress duplicate calls of the same value within 150ms
      const now = Date.now();
      const last = _lastSetVolume[virtualKey];
      if (last && last.v === normalized && now - last.t < 150) {
        return true;
      }
      _lastSetVolume[virtualKey] = { v: normalized, t: now };

      // Optimistic update UI immediately
      const existing = virtualOutputVolumes.value[virtualKey];
      virtualOutputVolumes.value[virtualKey] = {
        volume: normalized,
        muted: existing ? (normalized > 0 ? false : existing.muted) : false,
        channels: existing?.channels ?? 2,
        channel_volumes: existing?.channel_volumes
          ? existing.channel_volumes.map(() => normalized)
          : [normalized, normalized],
      } as VolumeInfo;

      const result = await pywebview.setVirtualOutputVolume(virtualKey, normalized);

      if (result.success) {
        if (!options?.silent) {
          showStatus(`Volume set for ${virtualKey}`, "success");
        }
        return true;
      } else {
        showStatus(`Failed to set volume: ${(result as any).error || "Unknown error"}`, "error");
        return false;
      }
    } catch (error) {
      console.error("Failed to set volume:", error);
      showStatus("Failed to set volume", "error");
      return false;
    } finally {
      isLoadingVolume.value = false;
    }
  }

  /**
   * Mute/unmute a virtual output device
   */
  async function muteVirtualOutput(
    virtualKey: string,
    mute: boolean,
    options?: { silent?: boolean }
  ): Promise<boolean> {
    try {
      isLoadingVolume.value = true;
      const result = await pywebview.muteVirtualOutput(virtualKey, mute);

      if (result.success) {
        // Optimistic update
        const existing = virtualOutputVolumes.value[virtualKey];
        if (existing) {
          virtualOutputVolumes.value[virtualKey] = { ...existing, muted: mute };
        }
        if (!options?.silent) {
          showStatus(`${virtualKey} ${mute ? "muted" : "unmuted"}`, "success");
        }
        return true;
      } else {
        showStatus(
          `Failed to ${mute ? "mute" : "unmute"}: ${(result as any).error || "Unknown error"}`,
          "error"
        );
        return false;
      }
    } catch (error) {
      console.error("Failed to mute/unmute:", error);
      showStatus(`Failed to ${mute ? "mute" : "unmute"}`, "error");
      return false;
    } finally {
      isLoadingVolume.value = false;
    }
  }

  /**
   * Load volume information for a virtual output device and update both state and object
   */
  async function loadVirtualOutputVolume(virtualKey: string): Promise<void> {
    try {
      isLoadingVolume.value = true;
      const volumeInfo = await pywebview.getVirtualOutputVolume(virtualKey);

      if ("error" in volumeInfo) {
        showStatus(`Error loading volume: ${(volumeInfo as any).error}`, "error");
        return;
      }

      // Update the volumes map
      virtualOutputVolumes.value[virtualKey] = volumeInfo;

      // Also update the volume in the virtualOutputs array
      const output = virtualOutputs.value.find((o) => o.key === virtualKey);
      if (output) {
        output.volume = volumeInfo;
      }
    } catch (error) {
      console.error("Failed to load volume info:", error);
      showStatus("Failed to load volume information", "error");
    } finally {
      isLoadingVolume.value = false;
    }
  }

  /**
   * Load all active audio applications
   */
  async function loadActiveApplications(): Promise<void> {
    try {
      isLoadingApplications.value = true;
      const apps = await pywebview.getActiveApplications();

      if ("error" in apps) {
        showStatus(`Error loading applications: ${(apps as any).error}`, "error");
        activeApplications.value = [];
        return;
      }

      activeApplications.value = apps;
    } catch (error) {
      console.error("Failed to load applications:", error);
      showStatus("Failed to load applications", "error");
      activeApplications.value = [];
    } finally {
      isLoadingApplications.value = false;
    }
  }

  /**
   * Set volume for a specific application stream
   */
  async function setApplicationVolume(streamIndex: number, volume: number): Promise<boolean> {
    try {
      const result = await pywebview.setApplicationVolume(streamIndex, volume);

      if (result.success) {
        showStatus("Application volume updated", "success");
        // Reload applications to reflect changes
        await loadActiveApplications();
        return true;
      } else {
        showStatus(
          `Failed to set application volume: ${(result as any).error || "Unknown error"}`,
          "error"
        );
        return false;
      }
    } catch (error) {
      console.error("Failed to set application volume:", error);
      showStatus("Failed to set application volume", "error");
      return false;
    }
  }

  /**
   * Mute/unmute a specific application stream
   */
  async function muteApplication(streamIndex: number, mute: boolean): Promise<boolean> {
    try {
      const result = await pywebview.muteApplication(streamIndex, mute);

      if (result.success) {
        showStatus(`Application ${mute ? "muted" : "unmuted"}`, "success");
        // Reload applications to reflect changes
        await loadActiveApplications();
        return true;
      } else {
        showStatus(
          `Failed to ${mute ? "mute" : "unmute"} application: ${
            (result as any).error || "Unknown error"
          }`,
          "error"
        );
        return false;
      }
    } catch (error) {
      console.error("Failed to mute/unmute application:", error);
      showStatus(`Failed to ${mute ? "mute" : "unmute"} application`, "error");
      return false;
    }
  }

  /**
   * Move an application stream to a different virtual output
   */
  async function moveApplicationToVirtualOutput(
    streamIndex: number,
    virtualKey: string
  ): Promise<boolean> {
    try {
      const result = await pywebview.moveApplicationToVirtualOutput(streamIndex, virtualKey);

      if (result.success) {
        showStatus(`Application moved to ${virtualKey}`, "success");
        // Reload applications to reflect changes
        await loadActiveApplications();
        return true;
      } else {
        showStatus(
          `Failed to move application: ${(result as any).error || "Unknown error"}`,
          "error"
        );
        return false;
      }
    } catch (error) {
      console.error("Failed to move application:", error);
      showStatus("Failed to move application", "error");
      return false;
    }
  }

  // ============================================================================
  // Master Volume Actions (apply to all virtual outputs)
  // ============================================================================

  async function loadAllVirtualOutputVolumes(): Promise<void> {
    const keys = virtualOutputs.value.map((d) => d.key);
    if (keys.length === 0) return;
    for (const key of keys) {
      await loadVirtualOutputVolume(key);
    }
  }

  async function setMasterVolume(volume: number): Promise<boolean> {
    const keys = virtualOutputs.value.map((d) => d.key);
    if (keys.length === 0) return true;

    const targetPct = Math.max(0, Math.min(100, volume));
    const targetNorm = targetPct / 100;
    const currentMasterPct = getLoudestVolumePercent();
    const currentMasterNorm = currentMasterPct / 100;

    const snapshots = keys.map((key) => {
      const info = virtualOutputVolumes.value[key];
      return {
        key,
        muted: info?.muted ?? false,
        volume: typeof info?.volume === "number" ? info.volume : 0,
      };
    });

    // Avoid division by zero when everything is muted/zeroed.
    const scale = currentMasterNorm > 0 ? targetNorm / currentMasterNorm : 0;

    let ok = true;
    for (const entry of snapshots) {
      let desired = 0;

      if (targetNorm === 0) {
        desired = 0;
      } else if (currentMasterNorm === 0) {
        desired = targetNorm;
      } else {
        desired = Math.min(1, Math.max(0, entry.volume * scale));
      }

      // Ensure raising volume unmutes individual outputs.
      if (desired > 0 && entry.muted) {
        await muteVirtualOutput(entry.key, false, { silent: true });
      }

      const res = await setVirtualOutputVolume(entry.key, desired * 100, { silent: true });
      ok = ok && res;
    }

    await loadAllVirtualOutputVolumes();
    return ok;
  }

  async function muteAllVirtualOutputs(mute: boolean): Promise<boolean> {
    const keys = virtualOutputs.value.map((d) => d.key);
    let ok = true;
    for (const key of keys) {
      const res = await muteVirtualOutput(key, mute, { silent: true });
      ok = ok && res;
    }
    await loadAllVirtualOutputVolumes();
    return ok;
  }

  /**
   * Set volume for virtual input
   */
  async function setVirtualInputVolume(volume: number): Promise<boolean> {
    try {
      isLoadingVolume.value = true;
      // Accepts 0-150 percentage or 0.0-1.5 float; normalize to 0.0-1.5
      const normalized = Math.max(0, Math.min(1.5, volume > 1.5 ? volume / 100 : volume));

      const result = await pywebview.setVirtualInputVolume(normalized);

      if (result.success) {
        showStatus("Virtual input volume updated", "success");
        await loadVirtualInput();
        return true;
      } else {
        showStatus(
          `Failed to set input volume: ${(result as any).error || "Unknown error"}`,
          "error"
        );
        return false;
      }
    } catch (error) {
      console.error("Failed to set virtual input volume:", error);
      showStatus("Failed to set input volume", "error");
      return false;
    } finally {
      isLoadingVolume.value = false;
    }
  }

  /**
   * Mute/unmute virtual input
   */
  async function muteVirtualInput(mute: boolean): Promise<boolean> {
    try {
      isLoadingVolume.value = true;
      const result = await pywebview.muteVirtualInput(mute);

      if (result.success) {
        showStatus(`Virtual input ${mute ? "muted" : "unmuted"}`, "success");
        await loadVirtualInput();
        return true;
      } else {
        showStatus(
          `Failed to ${mute ? "mute" : "unmute"} input: ${
            (result as any).error || "Unknown error"
          }`,
          "error"
        );
        return false;
      }
    } catch (error) {
      console.error("Failed to mute/unmute virtual input:", error);
      showStatus(`Failed to ${mute ? "mute" : "unmute"} input`, "error");
      return false;
    } finally {
      isLoadingVolume.value = false;
    }
  }

  /**
   * Initialize the store by loading initial data
   */
  async function initialize() {
    await pywebview.initializeBridge();
    await refreshDevices();
  }

  return {
    // State
    physicalOutputs,
    physicalInputs,
    virtualOutputs,
    virtualInput,
    statusMessage,
    isLoadingOutputs,
    isLoadingInputs,
    isLoadingVirtual,
    isLoadingVirtualInput,
    isLoadingVolume,
    isLoadingApplications,

    // Volume Control State
    virtualOutputVolumes,
    activeApplications,

    // Computed
    hasPhysicalOutputs,
    hasPhysicalInputs,
    hasVirtualOutputs,
    hasVirtualInput,
    activeVirtualOutputs,
    isLoading,
    masterVolume,
    allMuted,
    isBridgeAvailable: pywebview.isBridgeAvailable,

    // Actions
    showStatus,
    clearStatus,
    loadPhysicalOutputs,
    loadPhysicalInputs,
    loadVirtualOutputs,
    loadVirtualInput,
    refreshDevices,
    removeVirtualOutput,
    changeVirtualOutputSink,
    changeAllVirtualOutputsSink,
    changeVirtualInputSource,
    checkAndFixDisconnectedDevices,
    initialize,

    // Volume Control Actions
    setVirtualOutputVolume,
    muteVirtualOutput,
    loadVirtualOutputVolume,
    loadAllVirtualOutputVolumes,
    setMasterVolume,
    muteAllVirtualOutputs,
    setVirtualInputVolume,
    muteVirtualInput,
    loadActiveApplications,
    setApplicationVolume,
    muteApplication,
    moveApplicationToVirtualOutput,
  };
});
