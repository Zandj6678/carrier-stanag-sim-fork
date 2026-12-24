import { computed, reactive, ref } from 'vue'
import { opsApi } from '../services/opsApi'
import {
  CLEARANCE_ZH,
  LSO_ZH,
  decisionFor,
  isKeyEvent,
  phaseGroup,
  timeOf,
  toneOf,
} from '../utils/format'

const priority = ['FINAL', 'APPROACH', 'GROOVE', 'GO_AROUND', 'AIRBORNE', 'MARSHAL', 'DECK', 'MAINT']

export function useOpsStore() {
  const entities = ref([])
  const selectedId = ref(null)
  const filter = ref('all')
  const authority = ref('observe')
  const events = ref([])
  const summary = ref(null)
  const pipeline = ref(null)
  const missions = ref([])
  const fake = reactive({ running: false, rate: 2 })
  const lso = reactive({})
  const connection = ref('connecting')
  const alert = ref({ text: '等待关键事件', tone: '' })
  const toast = ref('')
  const launchMode = ref('steam')
  const launchResult = ref(null)
  const launchInput = reactive({ weight: 46000, wod: 27, drive: 3800 })
  const commandPending = ref(false)

  let source = null
  let entityTimer = null
  let statsTimer = null
  let statsScheduleTimer = null
  let toastTimer = null
  let refreshing = false

  const selectedEntity = computed(() => (
    entities.value.find((entity) => entity.aircraft_id === selectedId.value) || null
  ))
  const selectedState = computed(() => selectedEntity.value?.state || {})
  const decision = computed(() => decisionFor(selectedEntity.value))
  const filteredEntities = computed(() => entities.value.filter((entity) => (
    filter.value === 'all' || phaseGroup(entity.phase) === filter.value
  )))

  const canClear = computed(() => (
    authority.value === 'control'
    && ['FINAL', 'APPROACH', 'GROOVE'].includes(selectedEntity.value?.phase)
  ))
  const canWaveoff = computed(() => canClear.value)
  const canLaunch = computed(() => (
    authority.value === 'control' && phaseGroup(selectedEntity.value?.phase) === 'deck'
  ))

  function notify(message) {
    toast.value = message
    clearTimeout(toastTimer)
    toastTimer = setTimeout(() => { toast.value = '' }, 2400)
  }

  function chooseDefaultEntity() {
    if (selectedId.value && entities.value.some((entity) => entity.aircraft_id === selectedId.value)) return
    const sorted = [...entities.value].sort((a, b) => (
      priority.indexOf(a.phase) - priority.indexOf(b.phase)
    ))
    selectedId.value = sorted[0]?.aircraft_id || null
  }

  function selectEntity(aircraftId) {
    if (aircraftId) selectedId.value = aircraftId
  }

  function applyEntities(data) {
    entities.value = data.entities || []
    fake.running = Boolean(data.running)
    chooseDefaultEntity()
  }

  async function refreshEntities() {
    if (refreshing) return
    refreshing = true
    try {
      applyEntities(await opsApi.entities())
      connection.value = 'online'
    } catch (error) {
      connection.value = 'offline'
    } finally {
      refreshing = false
    }
  }

  async function refreshStats() {
    try {
      const [nextSummary, nextPipeline, nextMissions] = await Promise.all([
        opsApi.summary(),
        opsApi.pipeline(),
        opsApi.missions(),
      ])
      summary.value = nextSummary
      pipeline.value = nextPipeline
      missions.value = nextMissions.missions || []
    } catch {
      // Connectivity is represented by the header chip.
    }
  }

  function scheduleRefreshStats() {
    clearTimeout(statsScheduleTimer)
    statsScheduleTimer = setTimeout(refreshStats, 350)
  }

  function setAlertFromEvent(event) {
    const tone = toneOf(event)
    alert.value = {
      text: `${timeOf(event.event_time)}Z · ${event.aircraft_id || '—'} · ${event.type} · ${event.payload?.reason || ''}`,
      tone: tone === 'critical' ? 'crit' : (tone === 'warning' ? 'warn' : ''),
    }
  }

  function addEvent(event) {
    if (!event) return
    if (event.type === 'LSO_CALL' && event.aircraft_id) {
      lso[event.aircraft_id] = event.payload?.call || ''
    }
    const entity = entities.value.find((item) => item.aircraft_id === event.aircraft_id)
    if (entity && event.payload?.state) {
      entity.state = { ...event.payload.state }
      entity.phase = event.payload.state.phase
        || (event.type === 'WAVEOFF' || event.type === 'BOLTER' ? 'GO_AROUND' : event.phase)
        || entity.phase
    }
    if (!isKeyEvent(event)) return
    events.value = [event, ...events.value.filter((item) => item.event_id !== event.event_id)].slice(0, 40)
    setAlertFromEvent(event)
  }

  function connectStream() {
    source?.close()
    source = opsApi.stream()
    source.onopen = () => { connection.value = 'online' }
    source.onerror = () => { connection.value = 'reconnecting' }
    source.onmessage = (message) => {
      try {
        const frame = JSON.parse(message.data)
        if (frame.type === 'ops_meta') {
          summary.value = frame.summary
          pipeline.value = frame.pipeline
          if (frame.fake) {
            fake.running = Boolean(frame.fake.running)
            if (frame.fake.running || fake.rate <= 0) fake.rate = Number(frame.fake.rate) || 2
          }
        } else if (frame.type === 'ops_event') {
          addEvent(frame.event)
          scheduleRefreshStats()
        }
      } catch {
        // Ignore malformed frames and let EventSource reconnect.
      }
    }
  }

  async function initialize() {
    const results = await Promise.allSettled([
      opsApi.entities(),
      opsApi.summary(),
      opsApi.pipeline(),
      opsApi.missions(),
      opsApi.events(),
    ])
    const [entityResult, summaryResult, pipelineResult, missionsResult, eventsResult] = results
    if (entityResult.status === 'fulfilled') applyEntities(entityResult.value)
    if (summaryResult.status === 'fulfilled') summary.value = summaryResult.value
    if (pipelineResult.status === 'fulfilled') pipeline.value = pipelineResult.value
    if (missionsResult.status === 'fulfilled') missions.value = missionsResult.value.missions || []
    if (eventsResult.status === 'fulfilled') {
      events.value = (eventsResult.value.events || []).filter(isKeyEvent).slice(0, 40)
      if (events.value[0]) setAlertFromEvent(events.value[0])
    }
    connection.value = entityResult.status === 'fulfilled' ? 'online' : 'offline'
    connectStream()
    entityTimer = setInterval(refreshEntities, 1000)
    statsTimer = setInterval(refreshStats, 2500)
  }

  function setAuthority(mode) {
    authority.value = mode === 'control' ? 'control' : 'observe'
  }

  async function sendCommand(action) {
    const entity = selectedEntity.value
    if (!entity) return notify('请先选择实体')
    if (authority.value !== 'control') return notify('请先接管控制权')
    commandPending.value = true
    try {
      await opsApi.command(entity.aircraft_id, action)
      notify(`${entity.callsign} · 指令已下发`)
      await refreshEntities()
      setTimeout(refreshEntities, 500)
    } catch (error) {
      notify(`指令失败：${error.message}`)
    } finally {
      commandPending.value = false
    }
  }

  function setLaunchMode(mode) {
    launchMode.value = mode
    launchInput.drive = mode === 'steam' ? 3800 : 80
    scheduleSimulate()
  }

  let simulateTimer = null
  function scheduleSimulate() {
    clearTimeout(simulateTimer)
    simulateTimer = setTimeout(simulateLaunch, 140)
  }

  function launchPayload() {
    return {
      mode: launchMode.value,
      weight_lb: Number(launchInput.weight),
      wod_kt: Number(launchInput.wod),
      stroke_m: 95,
      ...(launchMode.value === 'steam'
        ? { pressure_psi: Number(launchInput.drive) }
        : { energy_mj: Number(launchInput.drive) }),
    }
  }

  async function simulateLaunch() {
    try {
      const data = await opsApi.simulateCatapult(launchPayload())
      launchResult.value = data.result
    } catch (error) {
      notify(`弹射仿真失败：${error.message}`)
    }
  }

  async function commitLaunch() {
    const entity = selectedEntity.value
    if (!entity) return notify('请先选择实体')
    try {
      await opsApi.ingest({
        type: 'CATAPULT_LAUNCH',
        source: 'SIM',
        severity: 'info',
        mission_id: entity.mission_id || 'M-2041',
        aircraft_id: entity.aircraft_id,
        pilot_id: entity.pilot_id || 'P-019',
        phase: 'LAUNCH',
        payload: launchPayload(),
      })
      notify(`${entity.callsign} · 弹射事件已提交`)
      await refreshStats()
    } catch (error) {
      notify(`接入失败：${error.message}`)
    }
  }

  async function toggleFake() {
    try {
      const data = await opsApi.fake(fake.running ? 'stop' : 'start', fake.rate || 2)
      Object.assign(fake, data.fake)
      await refreshEntities()
      await refreshStats()
      notify(fake.running ? '伪事件流已启动' : '伪事件流已停止')
    } catch (error) {
      notify(`伪事件流：${error.message}`)
    }
  }

  async function ingestSample(type) {
    const entity = selectedEntity.value
    if (!entity) return notify('请先选择实体')
    const state = selectedState.value
    const event = type === 'WAVEOFF'
      ? {
        type: 'WAVEOFF', source: 'LSO', severity: 'warning', phase: 'FINAL',
        aircraft_id: entity.aircraft_id, mission_id: entity.mission_id,
        pilot_id: entity.pilot_id || 'P-019', payload: { reason: 'LINEUP' },
      }
      : {
        type: 'BALL_CALL', source: 'SIM', severity: 'info', phase: 'GROOVE',
        aircraft_id: entity.aircraft_id, mission_id: entity.mission_id,
        pilot_id: entity.pilot_id || 'P-019',
        payload: {
          glideslope_error_deg: state.glideslope_error_deg || 0,
          lineup_m: state.lineup_m || 0,
          sink_fpm: Math.abs(state.vsi_fpm || 700),
          state: { ...state },
        },
      }
    try {
      await opsApi.ingest(event)
    } catch (error) {
      notify(`接入失败：${error.message}`)
    }
  }

  function dispose() {
    source?.close()
    clearInterval(entityTimer)
    clearInterval(statsTimer)
    clearTimeout(toastTimer)
    clearTimeout(simulateTimer)
    clearTimeout(statsScheduleTimer)
  }

  return {
    entities, selectedId, filter, authority, events, summary, pipeline, missions,
    fake, lso, connection, alert, toast, launchMode, launchInput, launchResult,
    commandPending, selectedEntity, selectedState, decision, filteredEntities,
    canClear, canWaveoff, canLaunch, initialize, dispose, selectEntity,
    setAuthority, sendCommand, setLaunchMode, scheduleSimulate, simulateLaunch,
    commitLaunch, toggleFake, ingestSample, notify,
    clearanceText: computed(() => CLEARANCE_ZH[selectedState.value.clearance] || selectedState.value.clearance || '—'),
    lsoText: computed(() => LSO_ZH[lso[selectedId.value]] || lso[selectedId.value] || '—'),
  }
}
