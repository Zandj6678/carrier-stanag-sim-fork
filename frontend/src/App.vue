<script setup>
import { onMounted, onUnmounted, reactive } from 'vue'
import CommandBar from './components/CommandBar.vue'
import EntityPanel from './components/EntityPanel.vue'
import ScenePanel from './components/ScenePanel.vue'
import EntityDataPanel from './components/EntityDataPanel.vue'
import EventPanel from './components/EventPanel.vue'
import BottomOpsBar from './components/BottomOpsBar.vue'
import { useOpsStore } from './composables/useOpsStore'

const store = reactive(useOpsStore())

onMounted(async () => {
  await store.initialize()
  store.simulateLaunch()
})
onUnmounted(() => store.dispose())
</script>

<template>
  <CommandBar :store="store" />
  <main class="console">
    <EntityPanel :store="store" />
    <ScenePanel :store="store" />
    <div class="right">
      <EntityDataPanel :store="store" />
      <EventPanel :store="store" />
    </div>
    <BottomOpsBar :store="store" />
  </main>
  <div class="toast" :class="{ show: store.toast }" role="status">{{ store.toast }}</div>
</template>
