<script setup lang="ts">
	import { ref, watch } from 'vue'
	import { Volume2, VolumeX, Settings } from 'lucide-vue-next'
	import VerticalSlider from './VerticalSlider.vue'
	import { useAudioStore } from '@/stores/audio'

	const audioStore = useAudioStore()

	const isDragging = ref(false)

	// Local slider state reflects store.masterVolume (0-100)
	const localVolume = ref<number>(audioStore.masterVolume)

	// Keep local in sync when store updates externally
	watch(
		() => audioStore.masterVolume,
		(v) => {
			if (!isDragging.value && v !== localVolume.value) {
				localVolume.value = v
			}
		}
	)

	// Debounce updates to avoid flooding backend
	let t: ReturnType<typeof setTimeout> | null = null
	function handleVolumeChange(v: number) {
		isDragging.value = true
		localVolume.value = v
		if (t) clearTimeout(t)
		t = setTimeout(async () => {
			await audioStore.setMasterVolume(v) // store normalizes to 0.0-1.0
			isDragging.value = false
		}, 300)
	}

	async function toggleMute() {
		await audioStore.muteAllVirtualOutputs(!audioStore.allMuted)
	}
</script>

<template>
	<div class="p-2 flex flex-col gap-2 h-full">
		<!-- Icon and Name -->
		<div class="flex px-1 gap-2 items-center mb-2">
			<div class="w-8 h-8 bg-primary/20 items-center justify-center rounded p-2">
				<Volume2
					:size="18"
					class="text-primary stroke-3"
				/>
			</div>
			<span class="font-semibold">Master</span>
			<div class="flex gap-1.5 ml-auto">
				<div
					class="tooltip tooltip-bottom"
					:data-tip="audioStore.allMuted ? 'Unmute All' : 'Mute All'"
				>
					<button
						class="btn btn-sm btn-square btn-neutral"
						@click="toggleMute"
					>
						<VolumeX
							v-if="audioStore.allMuted"
							:size="16"
							class="text-red-500"
						/>
						<Volume2
							v-else
							:size="16"
							class="text-green-500"
						/>
					</button>
				</div>
				<!-- <button class="btn btn-sm btn-square btn-neutral">
					<Settings :size="16" />
				</button> -->
			</div>
		</div>

		<!-- All Outputs Label (same size as dropdown) -->
		<div class="btn btn-sm w-full text-xs rounded-none pointer-events-none">
			All Outputs
		</div>

		<!-- Volume Slider -->
		<VerticalSlider
			:modelValue="localVolume"
			@update:modelValue="handleVolumeChange"
			variant="primary"
		/>

		<!-- Volume Percentage -->
		<div class="text-center text-primary font-semibold">
			{{ localVolume }}%
		</div>
	</div>
</template>