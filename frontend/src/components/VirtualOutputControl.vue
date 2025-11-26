<script setup lang="ts">
	import { computed, ref, watch } from 'vue'
	import { Settings, Volume2, VolumeX } from 'lucide-vue-next'
	import VerticalSlider from './VerticalSlider.vue'
	import { getVirtualOutputIcon } from '@/utils/virtualOutputIcons'
	import type { VirtualOutput, PhysicalDevice, AudioSink } from '@/types/audio'
	import { useAudioStore } from '@/stores/audio'

	interface Props {
		output: VirtualOutput
		physicalOutputs: PhysicalDevice[]
		volume?: number
		muted?: boolean
	}

	const props = defineProps<Props>()

	const emit = defineEmits<{
		'update:volume': [value: number]
		'update:muted': [value: boolean]
		'change-sink': [sinkName: string]
		'edit': []
	}>()

	const OutputIcon = computed(() => getVirtualOutputIcon(props.output.key))

	const audioStore = useAudioStore()

	const volumeInfo = computed(() => audioStore.virtualOutputVolumes[props.output.key])

	const volumePercent = computed(() => Math.round((volumeInfo.value?.volume ?? 0) * 100))

	const localVolume = ref(volumePercent.value)

	const isDragging = ref(false)

	// Only update localVolume when not dragging and value actually changed
	watch(volumePercent, (value) => {
		if (!isDragging.value && value !== localVolume.value) {
			localVolume.value = value
		}
	})

	const isMuted = computed(() => volumeInfo.value?.muted ?? false)

	const selectedSink = computed({

		get: () => props.output.target_sink ?? '',
		set: (value: string) => emit('change-sink', value)
	})

	// Find the sink index for this virtual output
	const virtualOutputSinkIndex = computed(() => {
		// Look up the sink by name to get its index
		const sink = audioStore.physicalOutputs.find(device => device.name === props.output.sink_name)
		return sink?.index
	})

	// Get applications routed to this virtual output
	const routedApplications = computed(() => {
		return audioStore.activeApplications.filter(app => app.sink_name === props.output.sink_name)
	})

	// Debounce timer
	let debounceTimer: ReturnType<typeof setTimeout> | null = null

	function handleVolumeChange(value: number) {
		isDragging.value = true
		localVolume.value = value
		if (debounceTimer) clearTimeout(debounceTimer)
		debounceTimer = setTimeout(async () => {
			emit('update:volume', value)
			await audioStore.setVirtualOutputVolume(props.output.key, value)
			isDragging.value = false
		}, 300)
	}

	function toggleMute() {
		const nextMuted = !isMuted.value
		emit('update:muted', nextMuted)
		// Just toggle mute flag; volume stays unchanged
		audioStore.muteVirtualOutput(props.output.key, nextMuted)
	}

	function handleEdit() {
		emit('edit')
	}
</script>

<template>
	<div class="p-2 flex flex-col gap-2 h-full">
		<!-- Icon and Name -->
		<div class="flex px-1 gap-2 items-center mb-2">
			<div class="w-8 h-8 bg-accent/20 items-center justify-center rounded p-2">
				<component
					:is="OutputIcon"
					:size="18"
					class="text-accent stroke-3"
				/>
			</div>
			<span class="font-semibold capitalize">{{ output.key }}</span>
			<div class="flex gap-1.5 ml-auto">
				<div
					class="tooltip tooltip-bottom"
					:data-tip="isMuted ? 'Unmute' : 'Mute'"
				>
					<button
						class="btn btn-sm btn-square btn-neutral"
						@click="toggleMute"
					>
						<VolumeX
							v-if="isMuted"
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
				<button class="btn btn-sm btn-square btn-neutral">
					<Settings :size="16" />
				</button>
			</div>
		</div>
		<!-- <div class="flex flex-col items-center gap-2 mb-2">
			<button
				class="btn btn-lg btn-square btn-accent btn-soft"
				@mouseover.prevent=""
			>
				<component
					:is="OutputIcon"
					:size="26"
				/>
			</button>
			<div class="text-center">
				<h3 class="font-semibold">{{ output.key }}</h3>
			</div>
		</div> -->

		<!-- Physical Output Select -->
		<div class="dropdown w-full">
			<div
				tabindex="0"
				role="button"
				class="btn btn-sm w-full text-xs truncate rounded-none"
			>
				{{
					selectedSink ?
						physicalOutputs.find(d => d.name === selectedSink)?.description :
						'Select output...'
				}}
			</div>
			<ul
				tabindex="-1"
				class="dropdown-content menu bg-base-100 rounded-box z-1 w-80 p-2 shadow"
			>
				<li>
					Select output...
					<!-- <a @click="selectedSink = ''">Select output...</a> -->
				</li>
				<li
					v-for="device in physicalOutputs"
					:key="device.name"
				>
					<a @click="selectedSink = device.name">{{ device.description }}</a>
				</li>
			</ul>
		</div>

		<!-- Volume Slider -->
		<VerticalSlider
			:modelValue="localVolume"
			@update:modelValue="handleVolumeChange"
			variant="accent"
		/>

		<!-- Volume Percentage -->
		<div class="text-center text-accent font-semibold">
			{{ localVolume }}%
		</div>
		<div class="w-full min-h-28 bg-base-100 [@media(max-height:800px)]:hidden p-2 overflow-y-auto">
			<div
				v-if="routedApplications.length === 0"
				class="text-xs text-base-content/50 text-center py-2"
			>
				No applications
			</div>
			<div
				v-else
				class="flex flex-wrap gap-1.5 p-1"
			>
				<div
					v-for="app in routedApplications"
					:key="app.index"
					class="badge badge-sm badge-neutral gap-1 rounded-sm"
					:class="{ 'opacity-50': app.muted }"
				>
					<span class="truncate max-w-[120px]">{{ app.name }}</span>
				</div>
			</div>
		</div>
	</div>
</template>
