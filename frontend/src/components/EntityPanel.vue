<script setup>
import { computed } from 'vue'
import { fmt, phaseGroup, PHASE_ZH } from '../utils/format'

const props = defineProps({ store: { type: Object, required: true } })
const filters = [
  ['all', '全部'], ['approach', '进近'], ['airborne', '空中'],
  ['deck', '甲板'], ['maint', '维修'],
]

const count = computed(() => props.store.entities.length)
</script>

<template>
  <section class="panel entities">
    <header class="panel-head">
      <div><h2>飞行实体</h2><span class="count">{{ count }}</span></div>
      <span class="hint">点击选择，HUD/数据随之切换</span>
    </header>

    <div class="authority" :class="{ control: store.authority === 'control' }">
      <span class="k">控制权</span>
      <div class="seg">
        <button :class="{ active: store.authority === 'observe' }" @click="store.setAuthority('observe')">观察</button>
        <button :class="{ active: store.authority === 'control' }" @click="store.setAuthority('control')">接管</button>
      </div>
      <span class="led"></span>
    </div>

    <div class="filter">
      <button
        v-for="[value, label] in filters"
        :key="value"
        :class="{ active: store.filter === value }"
        @click="store.filter = value"
      >{{ label }}</button>
    </div>

    <div class="entity-list">
      <div v-if="!store.filteredEntities.length" class="empty">该筛选下暂无实体</div>
      <button
        v-for="entity in store.filteredEntities"
        :key="entity.aircraft_id"
        class="entity-card"
        :class="{ selected: entity.aircraft_id === store.selectedId }"
        :data-tone="phaseGroup(entity.phase)"
        @click="store.selectEntity(entity.aircraft_id)"
      >
        <span class="dot"></span>
        <div class="who">
          <div class="cs"><b>{{ entity.callsign && entity.callsign !== '—' ? entity.callsign : entity.aircraft_id }}</b><span>{{ entity.type || '—' }}</span></div>
          <div class="meta">
            <span>{{ entity.aircraft_id }}</span>
            <span>{{ fmt(entity.state?.speed_kt) }} kt</span>
            <span>{{ fmt(entity.state?.alt_ft) }} ft</span>
          </div>
        </div>
        <span class="phase">{{ PHASE_ZH[entity.phase] || entity.phase }}</span>
        <span class="fuel"><i :style="{ width: `${Math.max(0, Math.min(100, Number(entity.state?.fuel_pct) || 0))}%` }"></i></span>
      </button>
    </div>

    <footer class="entity-foot">
      <span>橙色：进近/复飞</span><span>青色：选中实体</span>
    </footer>
  </section>
</template>
