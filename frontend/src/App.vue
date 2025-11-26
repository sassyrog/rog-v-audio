<script setup lang="ts">
  import { useAudioStore } from '@/stores/audio'
  import { onMounted } from 'vue'

  const audioStore = useAudioStore()

  onMounted(async () => {
    await audioStore.initialize()
    console.log('ROG Virtual Audio Manager initialized')
  })
</script>

<template>
  <div class="min-h-screen bg-base-100">
    <router-view />
  </div>
</template>

<style scoped></style>
