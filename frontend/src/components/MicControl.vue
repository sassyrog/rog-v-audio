<script setup lang="ts">
	import { ref, computed, watch } from 'vue';
	import { Mic, MicOff, Settings } from 'lucide-vue-next';
	import VerticalSlider from './VerticalSlider.vue';
	import { useAudioStore } from '@/stores/audio';

	const audioStore = useAudioStore();

	// Local state for immediate UI updates
	const localVolume = ref(0);
	const isDragging = ref(false);

	// Sync with virtual input volume
	watch(
		() => audioStore.virtualInput?.volume,
		(volumeInfo) => {
			if (volumeInfo && !isDragging.value) {
				localVolume.value = Math.round((volumeInfo.volume ?? 0) * 100);
			}
		},
		{ immediate: true }
	);

	// Check if virtual input exists
	const hasVirtualInput = computed(() => audioStore.virtualInput !== null);
	const isMuted = computed(() => audioStore.virtualInput?.volume?.muted ?? false);

	const selectedSource = computed({
		get: () => audioStore.virtualInput?.target_source ?? '',
		set: async (value: string) => {
			await audioStore.changeVirtualInputSource(value)
		}
	})

	// Debounce timer
	let debounceTimer: ReturnType<typeof setTimeout> | null = null;

	function handleVolumeChange(value: number) {
		if (!audioStore.virtualInput) return;

		isDragging.value = true;
		localVolume.value = value;

		if (debounceTimer) {
			clearTimeout(debounceTimer);
		}

		debounceTimer = setTimeout(async () => {
			await audioStore.setVirtualInputVolume(value);
			isDragging.value = false;
		}, 200);
	}

	async function toggleMute() {
		if (!audioStore.virtualInput) return;
		await audioStore.muteVirtualInput(!isMuted.value);
	}
</script>

<template>
	<div class="p-2 flex flex-col gap-2 h-full">
		<!-- Icon and Name -->
		<div class="flex px-1 gap-2 items-center mb-2">
			<div class="w-8 h-8 bg-secondary/20 items-center justify-center rounded p-2">
				<Mic
					v-if="!isMuted"
					:size="18"
					class="text-secondary stroke-3"
				/>
				<MicOff
					v-else
					:size="18"
					class="text-secondary stroke-3"
				/>
			</div>
			<span class="font-semibold">Mic</span>
			<div class="flex gap-1.5 ml-auto">
				<div
					class="tooltip tooltip-bottom"
					:data-tip="isMuted ? 'Unmute' : 'Mute'"
				>
					<button
						class="btn btn-sm btn-square btn-neutral"
						@click="toggleMute"
						:disabled="!hasVirtualInput"
					>
						<MicOff
							v-if="isMuted"
							:size="16"
							class="text-red-500"
						/>
						<Mic
							v-else
							:size="16"
							class="text-green-500"
						/>
					</button>
				</div>
				<button class="btn btn-sm btn-square btn-neutral">
					<Settings :size="16" />
				</button>
			</div>
		</div>

		<!-- Physical Input Select -->
		<div class="dropdown w-full">
			<div
				tabindex="0"
				role="button"
				class="btn btn-sm w-full text-xs truncate rounded-none"
				:class="{ 'btn-disabled': !hasVirtualInput }"
			>
				{{
					selectedSource ?
						audioStore.physicalInputs.find(d => d.name === selectedSource)?.description :
						'Select input...'
				}}
			</div>
			<ul
				tabindex="-1"
				class="dropdown-content menu bg-base-100 rounded-box z-1 w-80 p-2 shadow"
			>
				<li>
					<a @click="selectedSource = ''">Select input...</a>
				</li>
				<li
					v-for="device in audioStore.physicalInputs"
					:key="device.name"
				>
					<a @click="selectedSource = device.name">{{ device.description }}</a>
				</li>
			</ul>
		</div>

		<!-- Volume Slider -->
		<VerticalSlider
			:modelValue="localVolume"
			@update:modelValue="handleVolumeChange"
			variant="secondary"
		/>

		<!-- Volume Percentage -->
		<div class="text-center text-secondary font-semibold">
			{{ localVolume }}%
		</div>
	</div>
</template>