export const clamp = (value, min, max) => Math.max(min, Math.min(max, value))

export const fmt = (value, digits = 0) => {
  const number = Number(value)
  return Number.isFinite(number) ? number.toFixed(digits) : '—'
}

export const timeOf = (iso) => {
  if (!iso) return '--:--:--'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return String(iso).slice(11, 19)
  return date.toISOString().slice(11, 19)
}

export const phaseGroup = (phase) => {
  if (['FINAL', 'APPROACH', 'GROOVE', 'GO_AROUND'].includes(phase)) return 'approach'
  if (['AIRBORNE', 'MARSHAL'].includes(phase)) return 'airborne'
  if (phase === 'MAINT') return 'maint'
  return 'deck'
}

export const decisionFor = (entity) => {
  if (!entity) return { label: '—', wave: false, approach: false }
  const state = entity.state || {}
  const approach = phaseGroup(entity.phase) === 'approach'
  const wave = entity.phase === 'GO_AROUND'
    || state.clearance === 'WAVEOFF'
    || (approach && (
      Math.abs(Number(state.glideslope_error_deg) || 0) > 0.45
      || Math.abs(Number(state.lineup_m) || 0) > 4
    ))
  return {
    label: wave ? '复飞' : (approach ? '可着舰' : (PHASE_ZH[entity.phase] || entity.phase || '—')),
    wave,
    approach,
  }
}

export const toneOf = (event) => {
  if (!event) return 'info'
  if (event.severity === 'critical' || event.type === 'CRASH') return 'critical'
  if (event.type === 'ARREST') return 'good'
  if (event.type === 'CATAPULT_LAUNCH') {
    return event.payload?.decision === 'GO' ? 'good' : 'warning'
  }
  if (event.type === 'CAS_BRIEF') {
    return event.payload?.danger_close ? 'warning' : 'info'
  }
  if (event.severity === 'warning' || event.severity === 'caution') return 'warning'
  return 'info'
}

export const isKeyEvent = (event) => {
  if (!event || !KEY_TYPES.has(event.type)) return false
  if (event.type === 'CAS_BRIEF') return Boolean(event.payload?.danger_close)
  return true
}

export const detailOf = (event) => {
  const payload = event.payload || {}
  switch (event.type) {
    case 'ARREST':
      return `第 ${payload.wire || '?'} 索 · ${GRADE_ZH[payload.grade || 'OK'] || payload.grade} · ${fmt(payload.sink_fpm)} 英尺/分`
    case 'WAVEOFF':
    case 'BOLTER':
      return `原因：${REASON_ZH[payload.reason] || payload.reason || '—'}`
    case 'CATAPULT_LAUNCH':
      return `${MODE_ZH[payload.mode] || payload.mode} ${payload.drive || ''} · ${fmt(payload.end_speed_kt, 1)} 节 · ${DECISION_ZH[payload.decision] || payload.decision}`
    case 'DECK_FOUL':
      return REASON_ZH[payload.reason] || payload.reason || '甲板受阻'
    case 'MAINT_DISCREPANCY':
      return REASON_ZH[payload.description] || payload.description || '维修异常'
    case 'CAS_BRIEF':
      return `友军 ${fmt(payload.friendlies?.distance_m)} 米 · ${payload.danger_close ? '危险距离' : '安全'}`
    default:
      return (payload.rule_flags || []).map((flag) => FLAG_ZH[flag] || flag).join(' / ')
  }
}

export const EVENT_ZH = {
  ARREST: '拦阻着舰', WAVEOFF: '复飞', BOLTER: '逃逸复飞',
  CATAPULT_LAUNCH: '弹射起飞', DECK_FOUL: '甲板冲突',
  MAINT_DISCREPANCY: '维修异常', CAS_BRIEF: 'CAS 简报', CRASH: '坠毁',
  CHECK_IN: '报到', BALL_CALL: '球叫', LSO_CALL: 'LSO 呼叫', TELEMETRY: '遥测',
}

export const KEY_TYPES = new Set([
  'ARREST', 'WAVEOFF', 'BOLTER', 'CATAPULT_LAUNCH', 'DECK_FOUL',
  'MAINT_DISCREPANCY', 'CAS_BRIEF', 'CRASH',
])

export const SEVERITY_ZH = { info: '信息', caution: '注意', warning: '告警', critical: '严重' }
export const PHASE_ZH = {
  LAUNCH: '起飞', AIRBORNE: '任务中', MARSHAL: '待机', APPROACH: '进近',
  GROOVE: '五边', FINAL: '五边末端', GO_AROUND: '复飞',
  TOUCHDOWN: '着舰', DECK: '甲板', MAINT: '维修', CAS: 'CAS',
}
export const MODE_ZH = { steam: '蒸汽', emals: '电磁' }
export const DECISION_ZH = { GO: '放行', 'NO-GO': '禁止' }
export const GRADE_ZH = { OK: '合格', 'OK CUT': '合格（切断）' }
export const GEAR_ZH = { DOWN: '放下', UP: '收起' }
export const FLAPS_ZH = { FULL: '全放', HALF: '半放', UP: '收起' }
export const CLEARANCE_ZH = { CLEARED: '已许可', WAVEOFF: '复飞', '—': '—' }
export const LSO_ZH = { POWER: '加油门', LINEUP: '对正', 'ON & ON': '保持', 'ROGER BALL': '收到球' }
export const AC_STATUS_ZH = { MC: '完好', PMC: '部分完好', NMC: '不可用' }
export const MISSION_TYPE_ZH = { STRIKE: '打击', CAP: '战斗巡逻', TANKER: '加油', EW: '电子战', SAR: '搜救' }
export const MISSION_STATUS_ZH = { LAUNCHED: '已起飞', RECOVERING: '回收中', PLANNED: '计划', STANDBY: '待命', MAINT: '维修' }
export const REASON_ZH = {
  GLIDESLOPE: '下滑道', LINEUP: '横向对正', 'DECK FOUL': '甲板冲突',
  'MISSED WIRES': '未挂索', 'HOOK SKIP': '尾钩跳飞', CONTROL: '控制员指令',
  'ELEVATOR MOVING': '升降机运行', FOD: '甲板异物', PERSONNEL: '人员闯入',
  'HYDRAULIC LEAK': '液压泄漏', 'RADAR BIT': '雷达自检', ECS: '环控系统',
}
export const WARNING_ZH = {
  'END SPEED BELOW MINIMUM': '末端速度低于最小值',
  'PEAK G ABOVE LIMIT': '峰值 G 超限',
  'LOW WOD': '甲板风偏低',
}
export const RULE_ZH = {
  waveoff_detection: '复飞检测', touchdown_dispersion: '着舰散布',
  autograde_lso: 'LSO 自动评分', readiness_score: '战备评分',
  danger_close_cas: 'CAS 危险距离',
}
export const FLAG_ZH = {
  CATAPULT_GO: '弹射放行', CATAPULT_NO_GO: '弹射禁止', DANGER_CLOSE: '危险距离',
}
