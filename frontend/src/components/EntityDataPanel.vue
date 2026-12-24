<script setup>
import { computed } from 'vue'
import {
  CLEARANCE_ZH, FLAPS_ZH, GEAR_ZH, MISSION_TYPE_ZH, PHASE_ZH, fmt,
} from '../utils/format'

const props = defineProps({ store: { type: Object, required: true } })
const entity = computed(() => props.store.selectedEntity)
const state = computed(() => props.store.selectedState)

const fields = computed(() => [
  ['空速', `${fmt(state.value.speed_kt)} 节`],
  ['高度', `${fmt(state.value.alt_ft)} 英尺`],
  ['升降率', `${fmt(state.value.vsi_fpm)} 英尺/分`],
  ['迎角', `${fmt(state.value.aoa_deg, 1)}°`],
  ['过载', `${fmt(state.value.g, 1)} G`],
  ['油门', `${fmt(state.value.throttle_pct)}%`],
  ['燃油', `${fmt(state.value.fuel_pct)}%`],
  ['航向', `${fmt(state.value.heading_deg)}°`],
  ['坡度', `${fmt(state.value.bank_deg, 1)}°`],
  ['俯仰', `${fmt(state.value.pitch_deg, 1)}°`],
  ['起落架', GEAR_ZH[state.value.gear] || state.value.gear || '—'],
  ['襟翼', FLAPS_ZH[state.value.flaps] || state.value.flaps || '—'],
  ['挂载', state.value.loadout || '—', 'wide'],
  ['损伤', state.value.damage && state.value.damage !== 'NONE' ? state.value.damage : '无'],
  ['许可', CLEARANCE_ZH[state.value.clearance] || state.value.clearance || '—'],
  ['拦阻索', state.value.wire ? `${state.value.wire} 索` : '—'],
])
</script>

<template>
  <section class="panel data">
    <header class="panel-head">
      <div><h2>实体数据</h2><span class="sub">{{ entity ? `${entity.callsign && entity.callsign !== '—' ? entity.callsign : entity.aircraft_id} · ${entity.aircraft_id}` : '未选择' }}</span></div>
      <span class="hint">{{ store.authority === 'control' ? '操作权' : '只读' }}</span>
    </header>
    <div class="data-ident">
      <div>
        <b>{{ entity?.type || '—' }}</b>
        <span>{{ entity ? `${entity.mission_id || '—'} ${MISSION_TYPE_ZH[entity.mission_type] || ''}` : '—' }}</span>
      </div>
      <span class="phase">{{ entity ? (PHASE_ZH[entity.phase] || entity.phase) : '—' }}</span>
    </div>
    <div class="data-grid">
      <div v-for="[label, value, wide] in fields" :key="label" :class="{ wide }">
        <span>{{ label }}</span><b>{{ value }}</b>
      </div>
    </div>
    <div class="command-row">
      <button class="btn" :disabled="!store.canClear || store.commandPending" @click="store.sendCommand('clear')">许可着舰</button>
      <button class="btn danger" :disabled="!store.canWaveoff || store.commandPending" @click="store.sendCommand('waveoff')">下令复飞</button>
      <button class="btn" :disabled="!store.canLaunch || store.commandPending" @click="store.sendCommand('launch')">立即弹射</button>
    </div>
    <div class="command-note">
      {{ store.authority === 'control' ? '已接管：可对选中实体下发作业指令' : '观察模式：只监视，不下发指令' }}
    </div>
  </section>
</template>
