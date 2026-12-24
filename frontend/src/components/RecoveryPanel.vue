<script setup>
import { computed } from 'vue'
import { AC_STATUS_ZH, MISSION_STATUS_ZH, MISSION_TYPE_ZH, fmt } from '../utils/format'

const props = defineProps({ store: { type: Object, required: true } })
const recovery = computed(() => props.store.summary?.recovery || {})
const mc = computed(() => props.store.entities.filter((item) => item.status === 'MC').length)
const down = computed(() => props.store.entities.filter((item) => item.status && item.status !== 'MC'))
const activeMissions = computed(() => props.store.missions.filter((item) => ['LAUNCHED', 'RECOVERING'].includes(item.status)))
</script>

<template>
  <section class="panel recovery">
    <header class="panel-head"><h2>回收 / 战备</h2><span class="sub">SQLite 聚合</span></header>
    <div class="recovery-body">
      <div class="big-stat">
        <span>着舰成功率</span>
        <b>{{ recovery.passes ? `${fmt(recovery.boarding_rate, 1)}%` : '—' }}</b>
        <em>{{ recovery.passes ? `${recovery.passes} 次进近 · 拦阻${recovery.arrest} 复飞${recovery.waveoff} 逃逸${recovery.bolter}` : '暂无进近' }}</em>
      </div>
      <div class="recovery-grid">
        <div><span>战备</span><b>{{ store.entities.length ? `${mc}/${store.entities.length}` : '—' }}</b><em>{{ down.length ? down.map((item) => `${item.callsign} ${AC_STATUS_ZH[item.status] || item.status}`).join(' · ') : '全部可用' }}</em></div>
        <div><span>活动任务</span><b>{{ activeMissions.length }}</b><em>{{ activeMissions.length ? activeMissions.map((item) => `${item.mission_id} ${MISSION_TYPE_ZH[item.type] || item.type} ${MISSION_STATUS_ZH[item.status] || item.status}`).join(' · ') : '—' }}</em></div>
      </div>
    </div>
  </section>
</template>
