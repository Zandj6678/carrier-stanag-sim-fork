<script setup>
import { computed } from 'vue'
import { DECISION_ZH, WARNING_ZH, fmt } from '../utils/format'

const props = defineProps({ store: { type: Object, required: true } })
const driveLabel = computed(() => props.store.launchMode === 'steam' ? '压力' : '能量')
const driveValue = computed(() => props.store.launchMode === 'steam'
  ? `${Number(props.store.launchInput.drive).toLocaleString()} PSI`
  : `${props.store.launchInput.drive} MJ`)
const driveRange = computed(() => props.store.launchMode === 'steam'
  ? { min: 3000, max: 5000, step: 100 }
  : { min: 50, max: 120, step: 1 })
</script>

<template>
  <section class="panel launch">
    <header class="panel-head"><h2>弹射控制</h2><span class="sub">蒸汽 / 电磁</span></header>
    <div class="launch-body">
      <div class="launch-top">
        <div class="seg">
          <button :class="{ active: store.launchMode === 'steam' }" @click="store.setLaunchMode('steam')">蒸汽</button>
          <button :class="{ active: store.launchMode === 'emals' }" @click="store.setLaunchMode('emals')">电磁</button>
        </div>
        <div class="launch-readouts">
          <div><span>末端</span><b>{{ store.launchResult ? `${fmt(store.launchResult.end_speed_kt, 1)} 节` : '—' }}</b></div>
          <div><span>峰值</span><b>{{ store.launchResult ? `${fmt(store.launchResult.peak_g, 2)} G` : '—' }}</b></div>
          <div><span>判定</span><b :class="store.launchResult?.decision === 'GO' ? 'go' : 'no-go'">{{ store.launchResult ? DECISION_ZH[store.launchResult.decision] : '—' }}</b></div>
        </div>
      </div>
      <div class="launch-sliders">
        <label>重量 <output>{{ Number(store.launchInput.weight).toLocaleString() }} 磅</output>
          <input v-model.number="store.launchInput.weight" type="range" min="40000" max="56000" step="500" @input="store.scheduleSimulate">
        </label>
        <label>甲板风 <output>{{ store.launchInput.wod }} 节</output>
          <input v-model.number="store.launchInput.wod" type="range" min="10" max="40" step="1" @input="store.scheduleSimulate">
        </label>
        <label>{{ driveLabel }} <output>{{ driveValue }}</output>
          <input v-model.number="store.launchInput.drive" type="range" v-bind="driveRange" @input="store.scheduleSimulate">
        </label>
      </div>
      <div class="launch-action">
        <button class="btn primary" @click="store.commitLaunch">提交弹射事件</button>
        <span class="warn">{{ store.launchResult?.warnings.length ? store.launchResult.warnings.map((item) => WARNING_ZH[item] || item).join('；') : '模型未运行' }}</span>
      </div>
    </div>
  </section>
</template>
