<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'

const props = defineProps({ store: { type: Object, required: true } })
const clock = ref('--:--:--Z')
let timer = null

const connectionLabel = computed(() => ({
  online: 'API 在线',
  offline: 'API 离线',
  connecting: 'API 连接中',
  reconnecting: 'API 重连中',
}[props.store.connection] || 'API 连接中'))

const connectionTone = computed(() => ({
  online: 'good',
  offline: 'crit',
  connecting: 'muted',
  reconnecting: 'warn',
}[props.store.connection] || 'muted'))

function tick() {
  clock.value = `${new Date().toISOString().slice(11, 19)}Z`
}

onMounted(() => {
  tick()
  timer = setInterval(tick, 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <header class="cmdbar">
    <div class="brand">
      <span class="hull">CVN-73</span>
      <div>
        <h1>舰载机作业控制台</h1>
        <p>CASE I · 弹射 / 回收 · 多实体控制</p>
      </div>
    </div>
    <div class="chips">
      <span class="chip" :class="connectionTone">{{ connectionLabel }}</span>
      <span class="chip" :class="store.authority === 'control' ? 'good' : 'muted'">
        {{ store.authority === 'control' ? '操作权' : '观察员' }}
      </span>
      <span class="chip muted">甲板作业中</span>
      <span class="chip" :class="store.fake.running ? 'warn' : 'muted'">
        数据源 {{ store.fake.running ? '模拟' : 'API' }}
      </span>
    </div>
    <a class="dashboard-link" href="/">飞行仪表盘</a>
    <div class="clockbox">
      <span class="clock">{{ clock }}</span>
      <span class="live"><i></i>实时</span>
    </div>
  </header>
</template>
