<script setup lang="ts">
	import { onMounted, onUnmounted } from 'vue';
	import MasterVolume from '@/components/MasterVolume.vue';
	import MicControl from '@/components/MicControl.vue';
	import VirtualOutputControl from '@/components/VirtualOutputControl.vue';
	import { useAudioStore } from '@/stores/audio';

	const audioStore = useAudioStore();

	let pollInterval: ReturnType<typeof setInterval> | null = null;

	onMounted(async () => {
		await audioStore.initialize();
		await audioStore.loadActiveApplications();

		// Poll for application updates every 2 seconds
		pollInterval = setInterval(async () => {
			await audioStore.loadActiveApplications();
		}, 2000);
	});

	onUnmounted(() => {
		if (pollInterval) {
			clearInterval(pollInterval);
		}
	});

	function handleSinkChange(key: string, sinkName: string) {
		audioStore.changeVirtualOutputSink(key, sinkName);
	}

	function handleEdit(key: string) {
		console.log('Edit virtual output:', key);
		// TODO: Open edit modal or navigate to edit page
	}
</script>

<template>
	<div class="flex flex-col h-screen overflow-hidden px-8 ">
		<div class="shrink-0 text-center p-8 pb-4">
			<h1 class="text-3xl font-bold text-foreground">
				Audio Profiles
			</h1>
			<p class="text-sm mt-2 text-foreground">
				Manage your audio outputs and controls
			</p>
		</div>

		<div class="flex-1 overflow-x-auto overflow-y-hidden mb-12 flex justify-center">
			<div
				class="grid grid-flow-col auto-cols-max gap-5.5 py-8 px-0 pt-4 h-full min-w-max "
				style="will-change: scroll-position; transform: translateZ(0);"
			>
				<!-- Mic Control - Sticky Left -->
				<div class="w-50 xl:w-56 rounded-lg bg-base-100  sticky left-0 z-10">
					<div class="w-full h-full bg-primary/5">
						<MicControl />
					</div>
				</div>

				<!-- Master Volume -->
				<div class="w-50 xl:w-56 rounded-lg bg-primary/5">
					<MasterVolume />
				</div>

				<div class="divider divider-horizontal m-0"></div>

				<!-- Virtual Output Controls -->
				<VirtualOutputControl
					v-for="output in audioStore.virtualOutputs"
					:key="output.key"
					:output="output"
					:physicalOutputs="audioStore.physicalOutputs"
					@change-sink="(sink) => handleSinkChange(output.key, sink)"
					@edit="() => handleEdit(output.key)"
					class="w-50 xl:w-56 rounded-lg bg-primary/5"
				/>
			</div>
		</div>
	</div>
</template>