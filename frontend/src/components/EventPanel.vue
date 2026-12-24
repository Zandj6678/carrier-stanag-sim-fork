<script setup>
import { EVENT_ZH, SEVERITY_ZH, detailOf, timeOf, toneOf } from '../utils/format'

defineProps({ store: { type: Object, required: true } })
</script>

<template>
  <section class="panel events">
    <header class="panel-head">
      <div><h2>关键事件</h2><span class="count">{{ store.events.length }}</span></div>
      <span class="hint">仅可执行事件</span>
    </header>
    <div class="event-list" aria-live="polite">
      <div v-if="!store.events.length" class="empty">暂无关键事件</div>
      <button
        v-for="event in store.events"
        :key="event.event_id"
        class="event-row"
        :data-tone="toneOf(event)"
        @click="store.selectEntity(event.aircraft_id)"
      >
        <span class="t">{{ timeOf(event.event_time) }}</span>
        <span class="type">{{ EVENT_ZH[event.type] || event.type }}</span>
        <span class="detail">{{ event.aircraft_id || '—' }} · {{ detailOf(event) }}</span>
        <span class="sev" :class="`sev-${toneOf(event)}`">{{ SEVERITY_ZH[event.severity] || event.severity }}</span>
      </button>
    </div>
  </section>
</template>
