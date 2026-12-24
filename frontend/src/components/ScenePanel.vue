<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { createOpsScene } from '../scene/OpsScene'
import { fmt } from '../utils/format'

const props = defineProps({ store: { type: Object, required: true } })
const canvas = ref(null)
let scene = null

const snapshot = computed(() => ({
  entities: props.store.entities,
  selectedEntity: props.store.selectedEntity,
  lso: props.store.lso,
}))
const trackText = computed(() => {
  const entity = props.store.selectedEntity
  if (!entity) return '未选择实体'
  const callsign = entity.callsign && entity.callsign !== '—' ? entity.callsign : entity.aircraft_id
  return `跟踪 ${callsign} · ${entity.type}`
})
const ariaLabel = computed(() => {
  const entity = props.store.selectedEntity
  if (!entity) return '三维舰载机态势，尚未选择实体'
  const state = entity.state || {}
  return `${entity.type} ${entity.callsign}，空速 ${fmt(state.speed_kt)} 节，高度 ${fmt(state.alt_ft)} 英尺，迎角 ${fmt(state.aoa_deg, 1)} 度，过载 ${fmt(state.g, 1)} G，判定 ${props.store.decision.label}`
})

onMounted(() => {
  scene = createOpsScene(canvas.value, () => snapshot.value, (id) => props.store.selectEntity(id))
})
onUnmounted(() => scene?.destroy())
</script>

<template>
  <section class="panel scene">
    <header class="panel-head">
      <div><h2>三维态势</h2><span class="sub">{{ trackText }}</span></div>
      <span class="hint">拖拽旋转 · 滚轮缩放 · 点击空中目标切换</span>
    </header>
    <div class="alert-strip" :class="store.alert.tone">{{ store.alert.text }}</div>
    <div class="viewport">
      <canvas ref="canvas" :aria-label="ariaLabel"></canvas>
      <div class="camera-hint">LMB 拖拽旋转 · 滚轮缩放</div>
    </div>
    <div class="scene-foot">
      <div><span>判定</span><b class="decision" :class="store.decision.wave ? 'wave' : 'go'">{{ store.decision.label }}</b></div>
      <div><span>跟踪</span><b>{{ store.selectedEntity ? (store.selectedEntity.callsign && store.selectedEntity.callsign !== '—' ? store.selectedEntity.callsign : store.selectedEntity.aircraft_id) : '—' }}</b></div>
      <div><span>LSO</span><b>{{ store.lsoText }}</b></div>
      <div><span>许可</span><b>{{ store.clearanceText }}</b></div>
    </div>
  </section>
</template>
