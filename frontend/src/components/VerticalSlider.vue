<script setup lang="ts">
	import { ref, onMounted, onUnmounted, computed } from 'vue'

	const props = withDefaults(defineProps<{
		modelValue?: number
		min?: number
		max?: number
		step?: number
		variant?: string
	}>(), {
		modelValue: 0,
		min: 0,
		max: 150,
		step: 1,
		variant: 'primary'
	})

	const emit = defineEmits<{
		'update:modelValue': [value: number]
	}>()

	const sliderHeight = ref(0)
	const containerRef = ref<HTMLElement | null>(null)
	let resizeObserver: ResizeObserver | null = null


	const updateSliderHeight = () => {
		if (containerRef.value) {
			sliderHeight.value = Math.floor(containerRef.value.offsetHeight * 0.9)
		}
	}

	const handleInput = (event: Event) => {
		const target = event.target as HTMLInputElement

		emit('update:modelValue', Number(target.value))
	}

	// Use ResizeObserver instead of window resize listener (more efficient)
	onMounted(() => {
		if (containerRef.value) {
			updateSliderHeight()
			resizeObserver = new ResizeObserver(updateSliderHeight)
			resizeObserver.observe(containerRef.value)
		}
	})

	onUnmounted(() => {
		if (resizeObserver && containerRef.value) {
			resizeObserver.unobserve(containerRef.value)
			resizeObserver.disconnect()
		}
	})

	const rangeClass = computed(() => {
		const variants: Record<string, string> = {
			'primary': 'range-primary',
			'secondary': 'range-secondary',
			'success': 'range-success',
			'warning': 'range-warning',
			'danger': 'range-danger',
			'accent': 'range-accent',
			'orange': '[--range-bg:orange] [--range-fill:0]',
			'red': '[--range-bg:red] [--range-fill:0]',
			'blue': '[--range-bg:blue] [--range-fill:0]',
		}
		return variants[props.variant] || 'range-primary'
	})
</script>

<template>
	<div
		ref="containerRef"
		class="relative flex flex-1 items-center justify-center bg-base-100 w-full mx-auto rounded-lg"
	>
		<input
			type="range"
			:min="min"
			:max="max"
			:step="step"
			:value="modelValue"
			@input="handleInput"
			class="range range-xs -rotate-90 h-2.5 outline"
			:class="rangeClass"
			:style="{ minWidth: `${sliderHeight}px` }"
		/>
	</div>
</template>
<style lang="css" scoped>


	/* Chrome / Edge / Safari */
	.range::-webkit-slider-thumb {
		-webkit-appearance: none;
		appearance: none;
		width: 20px !important;
		height: 20px !important;
		cursor: pointer;
		border: none;
	}

	/* Firefox */
	.range::-moz-range-thumb {
		width: 20px;
		height: 20px;
		cursor: pointer;
		border: none;
	}


</style>