<script setup>
import { computed } from 'vue'
import { RULE_ZH, SEVERITY_ZH, fmt } from '../utils/format'

const props = defineProps({ store: { type: Object, required: true } })
const db = computed(() => props.store.summary?.db || {})
const counts = computed(() => props.store.summary?.counts || {})
const severity = computed(() => counts.value.by_severity || {})
const dbPath = computed(() => db.value.path ? db.value.path.split(/[\\/]/).slice(-2).join('\\') : '—')
</script>

<template>
  <section class="panel pipeline">
    <header class="panel-head"><h2>数据总线</h2><span class="sub">接入 → 规则 → SQLite</span></header>
    <div class="pipeline-body">
      <div class="pipe-row"><span class="k">API</span><b class="mono">/api/ops</b><span class="k">数据库</span><b class="mono">{{ dbPath }}</b></div>
      <div class="pipe-row"><span class="k">事件</span><b>{{ db.events ?? 0 }}</b><span class="k">弹射</span><b>{{ db.catapult_runs ?? 0 }}</b><span class="k">SSE</span><b>{{ store.connection === 'online' ? '已连接' : '重连中' }}</b></div>
      <div class="pipe-generator">
        <button class="btn" @click="store.toggleFake">{{ store.fake.running ? '停止伪事件流' : '启动伪事件流' }}</button>
        <label>速率 <input v-model.number="store.fake.rate" type="number" min="0.2" max="10" step="0.2"></label>
        <span>{{ store.fake.running ? `运行中 · ${fmt(store.fake.rate, 1)} 条/秒` : '已停止' }}</span>
      </div>
      <div class="pipe-actions">
        <button class="btn" @click="store.ingestSample('BALL_CALL')">球叫</button>
        <button class="btn" @click="store.ingestSample('WAVEOFF')">复飞</button>
        <span>{{ counts.total || 0 }} 事件 · {{ Object.entries(severity).map(([key, value]) => `${SEVERITY_ZH[key] || key}:${value}`).join(' / ') }}</span>
      </div>
      <div class="rule-strip">
        <span v-for="rule in store.pipeline?.rules || []" :key="rule.name"><b>{{ RULE_ZH[rule.name] || rule.name }}</b> v{{ rule.version }} {{ rule.enabled ? '启用' : '停用' }}</span>
      </div>
    </div>
  </section>
</template>
