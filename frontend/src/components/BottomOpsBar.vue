<script setup>
import LaunchControl from './LaunchControl.vue'
import RecoveryPanel from './RecoveryPanel.vue'
import PipelinePanel from './PipelinePanel.vue'

defineProps({ store: { type: Object, required: true } })
</script>

<template>
  <div class="bottom">
    <LaunchControl :store="store" />
    <RecoveryPanel :store="store" />
    <PipelinePanel :store="store" />
  </div>
</template>
