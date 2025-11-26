/**
 * Type definitions for ROG Virtual Audio Manager
 */

export interface AudioSink {
  index: number;
  name: string;
  description: string;
  monitor_source: number;
}

export interface AudioModule {
  index: number;
  name: string;
  argument: string;
}

export interface PhysicalDevice {
  name: string;
  description: string;
  index: number;
  category: "output" | "input";
}

export interface VirtualOutput {
  key: string;
  name: string;
  sink_name: string;
  module_id: number | null;
  target_sink: string | null;
  device: PhysicalDevice | null;
  loopback_module_id: number | null;
  category: "virtual_output";
  volume?: VolumeInfo;
}

export interface VirtualInput {
  key: string;
  name: string;
  sink_name: string;
  monitor_source: string;
  module_id: number | null;
  target_source: string | null;
  device: PhysicalDevice | null;
  loopback_module_id: number | null;
  category: "virtual_input";
  volume?: VolumeInfo;
}

export interface VolumeInfo {
  volume: number;
  muted: boolean;
  channels: number;
  channel_volumes: number[];
}

export interface Application {
  index: number;
  name: string;
  process: string;
  pid: string;
  icon_name: string;
  volume: number;
  muted: boolean;
  sink_index: number;
  sink_name: string;
  sink_description: string;
  virtual_output_key: string | null;
}

export interface ApiResponse<T = unknown> {
  success?: boolean;
  message?: string;
  error?: string;
  data?: T;
}

export interface PyWebViewAPI {
  list_sinks: () => Promise<AudioSink[]>;
  get_virtual_modules: () => Promise<AudioModule[]>;
  get_physical_outputs: () => Promise<PhysicalDevice[]>;
  get_physical_inputs: () => Promise<PhysicalDevice[]>;
  get_virtual_outputs: () => Promise<VirtualOutput[]>;
  get_virtual_input: () => Promise<VirtualInput | null>;
  create_virtual_setup: (
    physicalSink: string,
    virtual1: string,
    virtual2: string
  ) => Promise<ApiResponse>;
  remove_module: (moduleId: number) => Promise<ApiResponse>;
  change_virtual_output_sink: (virtualKey: string, targetSinkName: string) => Promise<ApiResponse>;
  change_all_virtual_outputs_sink: (targetSinkName: string) => Promise<ApiResponse>;
  change_virtual_input_source: (targetSourceName: string) => Promise<ApiResponse>;
  check_and_fix_disconnected_devices: () => Promise<ApiResponse>;

  // Volume Control
  set_virtual_output_volume: (virtualKey: string, volume: number) => Promise<ApiResponse>;
  mute_virtual_output: (virtualKey: string, mute: boolean) => Promise<ApiResponse>;
  get_virtual_output_volume: (virtualKey: string) => Promise<ApiResponse<VolumeInfo>>;
  get_active_applications: () => Promise<Application[]>;
  set_application_volume: (streamIndex: number, volume: number) => Promise<ApiResponse>;
  mute_application: (streamIndex: number, mute: boolean) => Promise<ApiResponse>;
  move_application_to_virtual_output: (
    streamIndex: number,
    virtualKey: string
  ) => Promise<ApiResponse>;
  set_virtual_input_volume: (volume: number) => Promise<ApiResponse>;
  mute_virtual_input: (mute: boolean) => Promise<ApiResponse>;
  get_virtual_input_volume: () => Promise<ApiResponse<VolumeInfo>>;
}

declare global {
  interface Window {
    pywebview?: {
      api: PyWebViewAPI;
    };
  }
}
