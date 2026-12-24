/* Pure JavaScript canvas renderer. Vue only passes snapshots into this module. */

const clamp = (value, min, max) => Math.max(min, Math.min(max, value))
const fmt = (value, digits = 0) => Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : '—'
const vec = (x, y, z) => ({ x, y, z })
const vsub = (a, b) => vec(a.x - b.x, a.y - b.y, a.z - b.z)
const vcross = (a, b) => vec(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)
const vdot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z
const vnorm = (a) => {
  const length = Math.hypot(a.x, a.y, a.z) || 1
  return vec(a.x / length, a.y / length, a.z / length)
}
const vlerp = (a, b, t) => vec(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t)

const PHASE_ZH = {
  LAUNCH: '起飞', AIRBORNE: '任务中', MARSHAL: '待机', APPROACH: '进近',
  GROOVE: '五边', FINAL: '五边末端', GO_AROUND: '复飞', TOUCHDOWN: '着舰',
  DECK: '甲板', MAINT: '维修', CAS: 'CAS',
}
const LSO_ZH = { POWER: '加油门', LINEUP: '对正', 'ON & ON': '保持', 'ROGER BALL': '收到球' }
const LIGHT = vnorm(vec(0.35, 0.86, 0.36))

function phaseGroup(phase) {
  if (['FINAL', 'APPROACH', 'GROOVE', 'GO_AROUND'].includes(phase)) return 'approach'
  if (['AIRBORNE', 'MARSHAL'].includes(phase)) return 'airborne'
  if (phase === 'MAINT') return 'maint'
  return 'deck'
}

function decisionFor(entity) {
  if (!entity) return { label: '—', wave: false, approach: false }
  const state = entity.state || {}
  const approach = phaseGroup(entity.phase) === 'approach'
  const wave = entity.phase === 'GO_AROUND' || state.clearance === 'WAVEOFF'
    || (approach && (Math.abs(Number(state.glideslope_error_deg) || 0) > 0.45
      || Math.abs(Number(state.lineup_m) || 0) > 4))
  return { label: wave ? '复飞' : (approach ? '可着舰' : PHASE_ZH[entity.phase] || entity.phase), wave, approach }
}

function rotateY(point, angle, center) {
  const cos = Math.cos(angle)
  const sin = Math.sin(angle)
  const dx = point.x - center.x
  const dz = point.z - center.z
  return vec(center.x + dx * cos + dz * sin, point.y, center.z - dx * sin + dz * cos)
}

function cameraBasis(position, target) {
  const forward = vnorm(vsub(target, position))
  const right = vnorm(vcross(forward, vec(0, 1, 0)))
  const up = vcross(right, forward)
  return { pos: position, forward, right, up }
}

function projectPoint(point, basis, width, height, fov, warp = 0.08) {
  const delta = vsub(point, basis.pos)
  const cx = vdot(delta, basis.right)
  const cy = vdot(delta, basis.up)
  const cz = vdot(delta, basis.forward)
  if (cz < 1.2) return null
  const focal = (height / 2) / Math.tan(fov / 2)
  let x = width / 2 + (cx * focal) / cz
  let y = height / 2 - (cy * focal) / cz
  if (warp) {
    const nx = (x - width / 2) / (width / 2)
    const ny = (y - height / 2) / (height / 2)
    const k = 1 + warp * (nx * nx + ny * ny)
    x = width / 2 + nx * (width / 2) * k
    y = height / 2 + ny * (height / 2) * k
  }
  return { x, y, z: cz }
}

function jetSegments(type, loadout) {
  const name = String(type || '').toUpperCase()
  const isF35 = name.includes('F-35') || name.includes('F35')
  const isEA = name.includes('EA-18') || name.includes('EA18')
  const segments = []
  const add = (a, b, kind = 'air') => segments.push({ a: vec(...a), b: vec(...b), kind })
  const ring = (cx, cy, cz, rx, ry, kind = 'engine') => {
    const points = Array.from({ length: 10 }, (_, index) => {
      const angle = index / 10 * Math.PI * 2
      return [cx + Math.cos(angle) * rx, cy + Math.sin(angle) * ry, cz]
    })
    points.forEach((point, index) => add(point, points[(index + 1) % points.length], kind))
  }
  const missile = (x, y, z, length) => {
    add([x, y, z], [x, y, z + length], 'store')
    add([x - 0.18, y, z], [x + 0.18, y, z], 'store')
    add([x - 0.18, y, z + length], [x, y, z + length + 0.45], 'store')
    add([x + 0.18, y, z + length], [x, y, z + length + 0.45], 'store')
  }
  const bomb = (x, y, z) => {
    add([x - 0.22, y, z - 0.5], [x + 0.22, y, z - 0.5], 'store')
    add([x - 0.22, y, z - 0.5], [x - 0.28, y, z + 1.1], 'store')
    add([x + 0.22, y, z - 0.5], [x + 0.28, y, z + 1.1], 'store')
    add([x - 0.28, y, z + 1.1], [x + 0.28, y, z + 1.1], 'store')
  }
  const pod = (x, y, z0, z1, radius) => {
    ring(x, y, z0, radius, radius, 'store')
    ring(x, y, z1, radius, radius, 'store')
    add([x - radius, y, z0], [x - radius, y, z1], 'store')
    add([x + radius, y, z0], [x + radius, y, z1], 'store')
    add([x, y - radius, z0], [x, y - radius, z1], 'store')
    add([x, y + radius, z0], [x, y + radius, z1], 'store')
  }

  if (isF35) {
    add([0, -0.15, -8.6], [0, 0.2, -8.0])
    add([0, 0.2, -8.0], [0, 0.55, -5.0])
    add([0, 0.55, -5.0], [0, 0.85, -2.2])
    add([0, 0.85, -2.2], [0, 0.65, 4.2])
    add([0, 0.65, 4.2], [0, 0.3, 7.4])
    add([0, 0.3, 7.4], [0, 0.1, 8.2], 'engine')
    for (const side of [-1, 1]) {
      add([0, 0.2, -8.0], [side * 0.9, 0.05, -5.6], 'panel')
      add([side * 0.9, 0.05, -5.6], [side * 1.5, 0, -1.8])
      add([side * 1.5, 0, -1.8], [side * 1.15, 0, 4.6])
      add([side * 1.15, 0, 4.6], [side * 0.75, 0.15, 7.6])
      add([side * 1.5, 0, -1.8], [side * 6.5, 0, 3.3])
      add([side * 6.5, 0, 3.3], [side * 6.5, 0, 4.2])
      add([side * 6.5, 0, 4.2], [side * 1.6, 0, 4.9])
      add([side * 1.6, 0, 4.9], [side * 1.5, 0, -1.8])
      add([side * 0.8, 0.4, 5], [side * 1.7, 0.45, 5.3], 'panel')
      add([side * 1.7, 0.45, 5.3], [side * 2.15, 2.1, 7.4])
      add([side * 2.15, 2.1, 7.4], [side * 1.5, 2.1, 7.5])
      add([side * 1.5, 2.1, 7.5], [side * 0.85, 0.45, 6.2])
      add([side * 0.9, 0.2, 6.2], [side * 3.1, 0.2, 8])
      add([side * 3.1, 0.2, 8], [side * 3.2, 0.2, 8.5])
      add([side * 3.2, 0.2, 8.5], [side * 0.9, 0.2, 7])
      add([side * 0.34, 0.9, -4.4], [side * 0.34, 1.05, -2.4], 'canopy')
      add([side * 0.34, 1.05, -2.4], [0, 0.9, -1.6], 'canopy')
    }
    ring(0, 0, 8.3, 0.62, 0.5)
    if (loadout && !['—', '-'].includes(loadout)) bomb(0, -0.55, 0.5)
  } else {
    add([0, -0.12, -9.7], [0, 0.3, -8.2])
    add([0, 0.3, -8.2], [0, 0.7, -5.4])
    add([0, 0.7, -5.4], [0, 0.95, -3])
    add([0, 0.95, -3], [0, 0.82, 5.2])
    add([0, 0.82, 5.2], [0, 0.55, 8.2])
    for (const side of [-1, 1]) {
      add([0, 0.3, -8.2], [side * 0.62, 0.1, -7], 'panel')
      add([side * 0.62, 0.1, -7], [side * 0.98, 0.02, -3.2])
      add([side * 0.98, 0.02, -3.2], [side * 0.92, 0.12, 4.8])
      add([side * 0.92, 0.12, 4.8], [side * 0.66, 0.25, 8])
      add([side * 0.98, 0.02, -3.2], [side * 0.9, -0.42, 4])
      add([side * 0.9, -0.42, 4], [side * 0.66, -0.3, 7.9])
      add([side * 0.5, 0.3, -5.6], [side * 2, 0.12, -1.4])
      add([side * 2, 0.12, -1.4], [side * 3.05, 0.06, 0.2])
      add([side * 2, 0.08, -0.8], [side * 6.9, 0.08, 3.2])
      add([side * 6.9, 0.08, 3.2], [side * 6.9, 0.08, 4.2])
      add([side * 6.9, 0.08, 4.2], [side * 2.2, 0.05, 4.6])
      add([side * 2.2, 0.05, 4.6], [side * 2, 0.08, -0.8])
      add([side * 1.4, 0.45, 5.8], [side * 2, 0.45, 6])
      add([side * 2, 0.45, 6], [side * 2.65, 2.8, 8.2])
      add([side * 2.65, 2.8, 8.2], [side * 3.1, 2.8, 8.3])
      add([side * 3.1, 2.8, 8.3], [side * 2.45, 0.45, 6.3])
      add([side * 2.45, 0.45, 6.3], [side * 1.4, 0.45, 5.8])
      add([side * 1.1, 0.2, 6.8], [side * 3.8, 0.22, 9])
      add([side * 3.8, 0.22, 9], [side * 3.9, 0.22, 9.6])
      add([side * 3.9, 0.22, 9.6], [side * 1.2, 0.2, 8])
      add([side * 0.38, 0.9, -4.4], [side * 0.36, 1, -2.4], 'canopy')
      add([side * 0.36, 1, -2.4], [0, 0.95, -2.1], 'canopy')
    }
    ring(0.8, 0, 8.4, 0.5, 0.45)
    ring(-0.8, 0, 8.4, 0.5, 0.45)
    if (loadout && !['—', '-'].includes(loadout)) {
      if (String(loadout).includes('A2A')) {
        missile(2.8, -0.15, 0.2, 1.6); missile(-2.8, -0.15, 0.2, 1.6)
        missile(4.2, -0.15, 0.6, 1.6); missile(-4.2, -0.15, 0.6, 1.6)
      }
      if (String(loadout).includes('A2G')) { bomb(2.7, -0.45, 0.8); bomb(-2.7, -0.45, 0.8) }
      pod(0, -0.62, 0.2, 4.2, 0.38)
    }
    if (isEA || String(loadout).toUpperCase().includes('EW')) {
      pod(7, 0.05, 2.4, 4.6, 0.32); pod(-7, 0.05, 2.4, 4.6, 0.32)
      pod(2.35, -0.5, 0.8, 3.2, 0.3); pod(-2.35, -0.5, 0.8, 3.2, 0.3)
    }
  }
  return segments
}

function transformSegments(segments, origin, roll, pitch, yaw, scale = 1) {
  const rr = roll * Math.PI / 180
  const rp = pitch * Math.PI / 180
  const ry = yaw * Math.PI / 180
  const cr = Math.cos(rr); const sr = Math.sin(rr)
  const cp = Math.cos(rp); const sp = Math.sin(rp)
  const cy = Math.cos(ry); const sy = Math.sin(ry)
  return segments.map((segment) => {
    const convert = (point) => {
      let x = point.x * scale * cr - point.y * scale * sr
      let y = point.x * scale * sr + point.y * scale * cr
      let z = point.z * scale
      const y2 = y * cp - z * sp
      const z2 = y * sp + z * cp
      y = y2; z = z2
      const x2 = x * cy + z * sy
      const z3 = -x * sy + z * cy
      return vec(origin.x + x2, origin.y + y, origin.z + z3)
    }
    return { a: convert(segment.a), b: convert(segment.b), kind: segment.kind }
  })
}

const SENSOR_STYLE = {
  air: { color: 'rgba(125,255,176,.95)', width: 1.25, glow: 9 },
  panel: { color: 'rgba(80,215,145,.42)', width: 1, glow: 0 },
  canopy: { color: 'rgba(120,235,255,.85)', width: 1, glow: 5 },
  store: { color: 'rgba(255,209,102,.9)', width: 1, glow: 4 },
  engine: { color: 'rgba(255,175,80,.9)', width: 1.2, glow: 6 },
}

export function createOpsScene(canvas, getSnapshot, onSelect) {
  const context = canvas.getContext('2d')
  const scene = {
    yaw: 0, pitch: 0.08, distance: 1, dragging: false, moved: 0,
    lastX: 0, lastY: 0, hits: [], labelRects: [], trail: [], trailId: null,
    scopeHistory: [], width: 1, height: 1, frame: 0, lastDraw: 0,
  }
  let snapshot = getSnapshot()
  let destroyed = false

  function line(a, b, basis, fov, style, warp = 0.08) {
    const pa = projectPoint(a, basis, scene.width, scene.height, fov, warp)
    const pb = projectPoint(b, basis, scene.width, scene.height, fov, warp)
    if (!pa || !pb) return
    context.save()
    context.globalAlpha = style.alpha ?? 1
    context.strokeStyle = style.color
    context.lineWidth = style.width || 1
    if (style.glow) { context.shadowColor = style.color; context.shadowBlur = style.glow }
    context.beginPath(); context.moveTo(pa.x, pa.y); context.lineTo(pb.x, pb.y); context.stroke()
    context.restore()
  }

  function fill(points, basis, fov, color) {
    const projected = points.map((point) => projectPoint(point, basis, scene.width, scene.height, fov))
    if (projected.some((point) => !point)) return
    context.save(); context.fillStyle = color; context.beginPath()
    projected.forEach((point, index) => index ? context.lineTo(point.x, point.y) : context.moveTo(point.x, point.y))
    context.closePath(); context.fill(); context.restore()
  }

  function cameraFor(entity) {
    const state = entity?.state || {}
    const group = phaseGroup(entity?.phase)
    const altitude = clamp(Number(state.alt_ft) || 0, 0, 26000)
    const lineup = clamp(Number(state.lineup_m) || 0, -10, 10)
    if (group === 'airborne') {
      const aircraft = vec(lineup * 2.2, 18 + Math.min(altitude * 0.0025, 42), -18)
      const distance = 86 * scene.distance
      const position = vec(
        aircraft.x + Math.sin(scene.yaw) * distance,
        aircraft.y + 34 + scene.pitch * 30,
        aircraft.z + Math.cos(scene.yaw) * distance,
      )
      return { aircraft, position, target: vec(aircraft.x * 0.25, 16, -150) }
    }
    const aircraft = vec(lineup * 1.4, 8.5 + Math.min(altitude * 0.008, 32), -8)
    const distance = 37 * scene.distance
    const position = vec(
      aircraft.x + Math.sin(scene.yaw) * distance,
      aircraft.y + 10.5 + scene.pitch * 30,
      aircraft.z + Math.cos(scene.yaw) * distance,
    )
    return { aircraft, position, target: vec(aircraft.x, aircraft.y + 2, aircraft.z - 56) }
  }

  function carrierGeometry() {
    const deckY = 6
    const deck = [vec(-30, deckY, -60), vec(30, deckY, -60), vec(24, deckY, -300), vec(0, deckY, -332), vec(-24, deckY, -300)]
    const center = vec(0, deckY + 0.05, -190)
    const corner = (x, z) => rotateY(vec(x, deckY + 0.06, z), 0.15, center)
    return { deckY, deck, corner }
  }

  function drawCarrier(basis, fov) {
    const { deckY, deck, corner } = carrierGeometry()
    fill([vec(-2200, 0, -12), vec(2200, 0, -12), vec(2200, 0, -2400), vec(-2200, 0, -2400)], basis, fov, 'rgba(2,9,12,.96)')
    const faces = []
    const addFace = (points, color) => faces.push({ points, color })
    addFace(deck, [62, 80, 88])
    addFace([corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)], [38, 54, 60])
    addFace([corner(-9, -120), corner(9, -120), corner(9, -162), corner(-9, -162)], [44, 60, 66])
    const hull = deck.map((point) => vec(point.x * 0.84, 0.4, point.z))
    for (let index = 0; index < deck.length; index += 1) {
      const next = (index + 1) % deck.length
      addFace([deck[index], deck[next], hull[next], hull[index]], [38, 52, 58])
    }
    const box = (x0, x1, y0, y1, z0, z1, color) => {
      const p = [vec(x0, y0, z0), vec(x1, y0, z0), vec(x1, y0, z1), vec(x0, y0, z1), vec(x0, y1, z0), vec(x1, y1, z0), vec(x1, y1, z1), vec(x0, y1, z1)]
      addFace([p[4], p[5], p[6], p[7]], color)
      addFace([p[0], p[1], p[5], p[4]], color.map((value) => value * 0.8))
      addFace([p[1], p[2], p[6], p[5]], color.map((value) => value * 0.65))
      addFace([p[2], p[3], p[7], p[6]], color.map((value) => value * 0.75))
    }
    box(20, 32, deckY, 25, -204, -158, [82, 98, 104])
    box(21, 31, 25, 31, -196, -165, [98, 114, 120])
    box(25.5, 26.5, 31, 40, -182.5, -181.5, [135, 150, 155])
    const projected = []
    for (const face of faces) {
      const points = face.points.map((point) => projectPoint(point, basis, scene.width, scene.height, fov))
      if (points.some((point) => !point)) continue
      const depth = points.reduce((sum, point) => sum + point.z, 0) / points.length
      const normal = vnorm(vcross(vsub(face.points[1], face.points[0]), vsub(face.points[2], face.points[0])))
      const lum = 0.52 + 0.48 * Math.abs(vdot(normal, LIGHT))
      const fog = clamp((depth - 160) / 650, 0, 0.55)
      const rgb = face.color.map((value, index) => Math.round(clamp(value * lum * (1 - fog) + [3, 9, 13][index] * fog, 0, 255)))
      projected.push({ points, depth, fill: `rgb(${rgb.join(',')})` })
    }
    projected.sort((a, b) => b.depth - a.depth)
    for (const face of projected) {
      context.save(); context.fillStyle = face.fill; context.strokeStyle = 'rgba(120,220,255,.08)'; context.beginPath()
      face.points.forEach((point, index) => index ? context.lineTo(point.x, point.y) : context.moveTo(point.x, point.y))
      context.closePath(); context.fill(); context.stroke(); context.restore()
    }

    const deckStyle = { color: 'rgba(110,230,255,.58)', width: 1.1 }
    const faint = { color: 'rgba(94,215,255,.28)', width: 1 }
    const bright = { color: 'rgba(150,255,215,.95)', width: 1.3, glow: 5 }
    deck.forEach((point, index) => line(point, deck[(index + 1) % deck.length], basis, fov, deckStyle))
    const landing = [corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)]
    landing.forEach((point, index) => line(point, landing[(index + 1) % 4], basis, fov, bright))
    for (let z = -86; z >= -292; z -= 16) {
      line(corner(-0.5, z), corner(-0.5, z - 8), basis, fov, bright)
      line(corner(0.5, z), corner(0.5, z - 8), basis, fov, bright)
    }
    const touchdown = [corner(-9, -120), corner(9, -120), corner(9, -162), corner(-9, -162)]
    touchdown.forEach((point, index) => line(point, touchdown[(index + 1) % 4], basis, fov, { color: 'rgba(255,209,102,.9)', width: 1.3, glow: 4 }))
    for (let index = 0; index < 3; index += 1) {
      const z = -128 - index * 10
      line(corner(-11, z), corner(11, z), basis, fov, { color: 'rgba(210,255,235,.95)', width: 1.5, glow: 4 })
    }
    for (const offset of [-4, 4]) {
      const a = corner(offset - 7, -304); const b = corner(offset + 5, -176)
      line(a, b, basis, fov, { color: 'rgba(255,209,102,.34)', width: 1 })
    }
    for (let z = -70; z >= -300; z -= 22) {
      for (const side of [-1, 1]) {
        const point = vec(side * 29, deckY + 0.08, z)
        line(point, vec(point.x, point.y, point.z - 1), basis, fov, { color: 'rgba(140,255,210,.8)', width: 1.4, glow: 5 })
      }
    }
    const island = [vec(20, deckY, -158), vec(32, deckY, -158), vec(32, 25, -158), vec(20, 25, -158), vec(20, deckY, -204), vec(32, deckY, -204), vec(32, 25, -204), vec(20, 25, -204)]
    const edges = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]
    edges.forEach(([a, b]) => line(island[a], island[b], basis, fov, deckStyle))
    line(vec(26, 25, -182), vec(26, 40, -182), basis, fov, bright)
    line(vec(26, 40, -182), vec(20, 31, -182), basis, fov, faint)
    line(vec(26, 40, -182), vec(32, 31, -182), basis, fov, faint)
    const flols = corner(-24, -92)
    for (let index = 0; index < 5; index += 1) {
      line(vec(flols.x - 0.8, flols.y + 0.6 + index * 0.7, flols.z), vec(flols.x + 0.8, flols.y + 0.6 + index * 0.7, flols.z), basis, fov, { color: index === 3 ? 'rgba(140,255,180,.95)' : 'rgba(255,190,80,.85)', width: 1.5, glow: 5 })
    }
  }

  function contactPosition(entity, index) {
    const group = phaseGroup(entity.phase)
    if (group === 'approach') return vec(-85 + index % 4 * 48, 28 + index % 3 * 18, -92 - index % 4 * 46)
    if (group === 'airborne') return vec(-260 + index % 5 * 115, 185 + index % 4 * 36, -520 - index % 3 * 85)
    if (group === 'maint') return vec(22, 6.8, -150)
    return vec(-20 + index % 5 * 10, 6.8, -88 - index % 5 * 30)
  }

  function drawAircraft(entity, position, basis, fov, selected = false) {
    const state = entity.state || {}
    const group = phaseGroup(entity.phase)
    const callsign = entity.callsign && entity.callsign !== '—' ? entity.callsign : entity.aircraft_id
    const scale = selected ? (group === 'airborne' ? 1.8 : 1) : (group === 'airborne' ? 0.72 : group === 'approach' ? 0.78 : 0.85)
    const model = transformSegments(jetSegments(entity.type, state.loadout), position, Number(state.bank_deg) || 0, Number(state.pitch_deg) || 0, (Number(state.heading_deg) || 90) - 90, scale)
    const color = selected ? 'rgba(125,255,176,.95)' : group === 'approach' ? 'rgba(255,209,102,.72)' : group === 'maint' ? 'rgba(255,93,93,.55)' : group === 'deck' ? 'rgba(109,255,166,.38)' : 'rgba(94,215,255,.62)'
    let minX = Infinity; let minY = Infinity; let maxX = -Infinity; let maxY = -Infinity
    for (const segment of model) {
      const style = selected ? SENSOR_STYLE[segment.kind] : { color, width: 1, glow: 0, alpha: 0.85 }
      line(segment.a, segment.b, basis, fov, style)
      if (selected) {
        for (const point of [segment.a, segment.b]) {
          const projected = projectPoint(point, basis, scene.width, scene.height, fov)
          if (!projected) continue
          minX = Math.min(minX, projected.x); maxX = Math.max(maxX, projected.x)
          minY = Math.min(minY, projected.y); maxY = Math.max(maxY, projected.y)
        }
      }
    }
    const center = projectPoint(position, basis, scene.width, scene.height, fov)
    if (!center) return
    if (selected && Number.isFinite(minX)) {
      context.save(); context.strokeStyle = color; context.lineWidth = 1.1; context.shadowColor = color; context.shadowBlur = 5
      const x0 = minX - 10; const y0 = minY - 10; const x1 = maxX + 10; const y1 = maxY + 10
      context.beginPath()
      context.moveTo(x0, y0 + 14); context.lineTo(x0, y0); context.lineTo(x0 + 14, y0)
      context.moveTo(x1 - 14, y0); context.lineTo(x1, y0); context.lineTo(x1, y0 + 14)
      context.moveTo(x0, y1 - 14); context.lineTo(x0, y1); context.lineTo(x0 + 14, y1)
      context.moveTo(x1 - 14, y1); context.lineTo(x1, y1); context.lineTo(x1, y1 - 14)
      context.stroke(); context.shadowBlur = 0; context.fillStyle = color; context.font = '9px Courier New, monospace'
      context.fillText(`TRACK · ${entity.type || ''} ${callsign || ''}`, x0, y0 - 6)
      context.fillText('LOCK', x1 - 24, y0 - 6); context.restore()
    } else {
      scene.hits.push({ x: center.x, y: center.y, r: 18, id: entity.aircraft_id })
      context.save(); context.font = '9px Courier New, monospace'; context.fillStyle = 'rgba(0,8,5,.72)'
      const label = `${callsign || '?'} · ${String(entity.aircraft_id || '').slice(-3)}`
      const width = context.measureText(label).width + 8
      context.fillRect(center.x + 4, center.y - 12, width, 12); context.fillStyle = color
      context.fillText(label, center.x + 7, center.y - 3); context.restore()
    }
    if (selected && Number(state.throttle_pct) > 78) {
      const length = 4 + (Number(state.throttle_pct) - 78) * 0.35
      for (const side of [-0.8, 0.8]) {
        line(vec(position.x + side, position.y, position.z + 8.6), vec(position.x + side, position.y, position.z + 8.6 + length), basis, fov, { color: 'rgba(255,175,80,.8)', width: 1.4, glow: 8 })
      }
    }
  }

  function drawTape(x, y, width, height, value, step, label) {
    const centerY = y + height / 2
    const base = Math.round(value / step) * step
    context.save(); context.fillStyle = 'rgba(2,10,14,.55)'; context.fillRect(x, y, width, height)
    context.strokeStyle = 'rgba(94,215,255,.22)'; context.strokeRect(x, y, width, height)
    context.textAlign = 'center'; context.font = '9px Courier New, monospace'
    for (let index = -2; index <= 2; index += 1) {
      if (!index) continue
      const py = centerY - index * height / 5
      context.fillStyle = 'rgba(170,225,245,.6)'; context.fillText(String(base + index * step), x + width / 2, py - 3)
    }
    context.fillStyle = 'rgba(140,200,220,.6)'; context.fillText(label, x + width / 2, y + 13)
    context.fillStyle = 'rgba(2,12,16,.97)'; context.fillRect(x + 2, centerY - 15, width - 4, 30)
    context.strokeStyle = 'rgba(94,215,255,.9)'; context.strokeRect(x + 2, centerY - 15, width - 4, 30)
    context.fillStyle = 'rgba(210,245,255,1)'; context.font = '700 18px Courier New, monospace'
    context.fillText(String(Math.round(value)), x + width / 2, centerY + 6); context.restore()
  }

  function drawBar(x, y, width, value, label) {
    context.save(); context.font = '9px Courier New, monospace'; context.fillStyle = 'rgba(170,225,245,.65)'
    context.fillText(`${label} ${Math.round(value)}%`, x, y - 4)
    context.fillStyle = 'rgba(94,215,255,.12)'; context.fillRect(x, y, width, 6)
    context.fillStyle = 'rgba(94,215,255,.68)'; context.fillRect(x, y, width * clamp(value / 100, 0, 1), 6)
    context.strokeStyle = 'rgba(94,215,255,.28)'; context.strokeRect(x, y, width, 6); context.restore()
  }

  function drawHud(entity, decision) {
    if (!entity) {
      context.save(); context.fillStyle = 'rgba(140,200,220,.6)'; context.font = '13px Courier New, monospace'
      context.textAlign = 'center'; context.fillText('选择左侧实体以接入三维态势', scene.width / 2, scene.height / 2); context.restore()
      return
    }
    const state = entity.state || {}
    const width = scene.width; const height = scene.height
    context.save(); context.fillStyle = 'rgba(2,10,14,.55)'; context.fillRect(14, 52, 270, 64)
    context.strokeStyle = 'rgba(94,215,255,.22)'; context.strokeRect(14, 52, 270, 64)
    context.fillStyle = 'rgba(210,245,255,.95)'; context.font = '700 15px Courier New, monospace'
    context.fillText(`${entity.type || '—'} · ${entity.callsign && entity.callsign !== '—' ? entity.callsign : entity.aircraft_id || '—'}`, 22, 73)
    context.fillStyle = 'rgba(140,200,220,.7)'; context.font = '10px Courier New, monospace'
    context.fillText(`${entity.mission_id || '—'} · ${PHASE_ZH[entity.phase] || entity.phase}`, 22, 90)
    context.fillStyle = 'rgba(140,200,220,.5)'; context.font = '9px Courier New, monospace'
    context.fillText(`升降 ${fmt(state.vsi_fpm)} 英尺/分 · 挂载 ${state.loadout || '—'}`, 22, 106)
    const decisionColor = decision.wave ? 'rgba(255,93,93,.98)' : 'rgba(109,255,166,.95)'
    const boxWidth = Math.min(170, width * 0.28); const boxX = width - boxWidth - 16
    context.fillStyle = 'rgba(2,10,14,.6)'; context.fillRect(boxX, 52, boxWidth, 44)
    context.strokeStyle = decisionColor; context.lineWidth = 1.5; context.strokeRect(boxX, 52, boxWidth, 44)
    context.fillStyle = decisionColor; context.font = '700 20px Courier New, monospace'; context.textAlign = 'center'
    context.fillText(decision.label, boxX + boxWidth / 2, 81); context.textAlign = 'left'
    const tapeHeight = Math.max(150, Math.min(height - 330, 380))
    drawTape(16, 132, 72, tapeHeight, Number(state.speed_kt) || 0, 20, '空速 KT')
    drawTape(width - 88, 132, 72, tapeHeight, Number(state.alt_ft) || 0, 200, '高度 FT')
    drawBar(16, height - 118, 128, Number(state.throttle_pct) || 0, '油门')
    drawBar(16, height - 92, 128, Number(state.fuel_pct) || 0, '燃油')
    context.fillStyle = 'rgba(190,235,250,.85)'; context.font = '11px Courier New, monospace'
    context.fillText(`迎角  ${fmt(state.aoa_deg, 1)}°`, width - 164, height - 100)
    context.fillText(`过载  ${fmt(state.g, 1)} G`, width - 164, height - 68)
    context.textAlign = 'center'; context.font = '10px Courier New, monospace'; context.fillStyle = 'rgba(140,200,220,.6)'
    context.fillText(`俯仰 ${fmt(state.pitch_deg, 1)}° · 坡度 ${fmt(state.bank_deg, 1)}° · 航向 ${fmt(state.heading_deg)}°`, width / 2, height - 54)
    context.fillStyle = 'rgba(255,193,77,.85)'
    context.fillText(`LSO：${LSO_ZH[snapshot.lso?.[entity.aircraft_id]] || snapshot.lso?.[entity.aircraft_id] || '—'}`, width / 2, height - 34)
    context.restore()
  }

  function drawScope(entity) {
    const state = entity?.state || {}
    if (entity && ['FINAL', 'APPROACH', 'GROOVE'].includes(entity.phase)) {
      scene.scopeHistory.push({ x: Number(state.lineup_m) || 0, y: Number(state.glideslope_error_deg) || 0 })
      if (scene.scopeHistory.length > 140) scene.scopeHistory.shift()
    }
    const width = 236; const height = 62; const x = scene.width / 2 - width / 2; const y = scene.height - 128
    context.save(); context.fillStyle = 'rgba(0,10,5,.82)'; context.fillRect(x, y, width, height)
    context.strokeStyle = 'rgba(109,255,166,.32)'; context.strokeRect(x, y, width, height)
    if (scene.scopeHistory.length > 1) {
      context.strokeStyle = 'rgba(125,255,176,.9)'; context.shadowColor = 'rgba(125,255,176,.8)'; context.shadowBlur = 7; context.lineWidth = 1.1; context.beginPath()
      scene.scopeHistory.forEach((point, index) => {
        const px = x + clamp((point.x + 6) / 12, 0, 1) * width
        const py = y + height / 2 - clamp(point.y / 0.7, -1, 1) * (height / 2 - 6)
        if (index) context.lineTo(px, py); else context.moveTo(px, py)
      })
      context.stroke(); context.shadowBlur = 0
    }
    context.fillStyle = 'rgba(140,200,220,.6)'; context.font = '8px Courier New, monospace'
    context.fillText('OSC · GLIDE / LINEUP', x + 6, y + 10)
    context.fillStyle = 'rgba(125,255,176,.9)'
    context.fillText(`G ${Number(state.glideslope_error_deg) >= 0 ? '+' : ''}${Number(state.glideslope_error_deg || 0).toFixed(2)}°  L ${Number(state.lineup_m) >= 0 ? '+' : ''}${Number(state.lineup_m || 0).toFixed(1)} m`, x + 6, y + height - 6)
    context.restore()
  }

  function draw(timestamp = 0) {
    if (destroyed) return
    scene.frame = requestAnimationFrame(draw)
    if (timestamp - scene.lastDraw < 33) return
    scene.lastDraw = timestamp
    snapshot = getSnapshot()
    const rect = canvas.getBoundingClientRect()
    const dpr = window.devicePixelRatio || 1
    const width = Math.max(1, Math.floor(rect.width)); const height = Math.max(1, Math.floor(rect.height))
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr); canvas.height = Math.round(height * dpr)
    }
    scene.width = width; scene.height = height
    context.setTransform(dpr, 0, 0, dpr, 0, 0)
    context.fillStyle = '#000503'; context.fillRect(0, 0, width, height)
    const entity = snapshot.selectedEntity
    const decision = decisionFor(entity)
    const { aircraft, position, target } = cameraFor(entity)
    const basis = cameraBasis(position, target)
    const fov = 72 * Math.PI / 180
    scene.hits = []
    if (entity) {
      snapshot.entities.forEach((other, index) => {
        if (phaseGroup(other.phase) === 'airborne') drawAircraft(other, contactPosition(other, index), basis, fov)
      })
    }
    drawCarrier(basis, fov)
    if (entity) {
      snapshot.entities.forEach((other, index) => {
        if (phaseGroup(other.phase) !== 'airborne') drawAircraft(other, contactPosition(other, index), basis, fov)
      })
      drawAircraft(entity, aircraft, basis, fov, true)
      if (scene.trailId !== entity.aircraft_id) { scene.trailId = entity.aircraft_id; scene.trail = [] }
      const center = projectPoint(aircraft, basis, width, height, fov)
      if (center) { scene.trail.push({ x: center.x, y: center.y }); if (scene.trail.length > 55) scene.trail.shift() }
      context.save()
      for (let index = 1; index < scene.trail.length; index += 1) {
        context.strokeStyle = decision.wave ? `rgba(255,93,93,${index / scene.trail.length * 0.26})` : `rgba(109,255,166,${index / scene.trail.length * 0.26})`
        context.beginPath(); context.moveTo(scene.trail[index - 1].x, scene.trail[index - 1].y); context.lineTo(scene.trail[index].x, scene.trail[index].y); context.stroke()
      }
      context.restore()
    }
    context.save(); context.strokeStyle = 'rgba(94,215,255,.2)'; context.lineWidth = 1
    const margin = 12; const arm = 26
    context.beginPath()
    context.moveTo(margin, margin + arm); context.lineTo(margin, margin); context.lineTo(margin + arm, margin)
    context.moveTo(width - margin - arm, margin); context.lineTo(width - margin, margin); context.lineTo(width - margin, margin + arm)
    context.moveTo(margin, height - margin - arm); context.lineTo(margin, height - margin); context.lineTo(margin + arm, height - margin)
    context.moveTo(width - margin - arm, height - margin); context.lineTo(width - margin, height - margin); context.lineTo(width - margin, height - margin - arm)
    context.stroke(); context.fillStyle = 'rgba(94,215,255,.45)'; context.font = '8px Courier New, monospace'
    context.fillText('SENSOR · LST', margin + 4, margin + 12); context.textAlign = 'right'
    context.fillText('FOV 72° · 30 HZ', width - margin - 4, margin + 12); context.restore()
    drawHud(entity, decision)
    drawScope(entity)
    context.save(); context.fillStyle = 'rgba(0,0,0,.16)'
    for (let y = 0; y < height; y += 3) context.fillRect(0, y, width, 1)
    const vignette = context.createRadialGradient(width / 2, height / 2, height * 0.32, width / 2, height / 2, height * 0.86)
    vignette.addColorStop(0, 'rgba(0,0,0,0)'); vignette.addColorStop(1, 'rgba(0,0,0,.68)')
    context.fillStyle = vignette; context.fillRect(0, 0, width, height); context.restore()
  }

  function pointerDown(event) {
    scene.dragging = true; scene.moved = 0; scene.lastX = event.clientX; scene.lastY = event.clientY
    canvas.classList.add('dragging'); canvas.setPointerCapture(event.pointerId)
  }
  function pointerMove(event) {
    if (!scene.dragging) return
    const dx = event.clientX - scene.lastX; const dy = event.clientY - scene.lastY
    scene.moved += Math.abs(dx) + Math.abs(dy)
    scene.yaw = clamp(scene.yaw - dx * 0.005, -0.9, 0.9)
    scene.pitch = clamp(scene.pitch + dy * 0.003, -0.2, 0.45)
    scene.lastX = event.clientX; scene.lastY = event.clientY
  }
  function pointerUp(event) {
    scene.dragging = false; canvas.classList.remove('dragging')
    if (scene.moved >= 5) return
    const rect = canvas.getBoundingClientRect()
    const x = event.clientX - rect.left; const y = event.clientY - rect.top
    const hit = scene.hits.find((item) => Math.hypot(item.x - x, item.y - y) <= item.r)
    if (hit) onSelect(hit.id)
  }
  function wheel(event) {
    event.preventDefault()
    scene.distance = clamp(scene.distance + event.deltaY * 0.0008, 0.55, 2.4)
  }

  canvas.addEventListener('pointerdown', pointerDown)
  canvas.addEventListener('pointermove', pointerMove)
  canvas.addEventListener('pointerup', pointerUp)
  canvas.addEventListener('wheel', wheel, { passive: false })
  scene.frame = requestAnimationFrame(draw)

  return {
    update(nextSnapshot) { snapshot = nextSnapshot },
    resetCamera() { scene.yaw = 0; scene.pitch = 0.08; scene.distance = 1 },
    destroy() {
      destroyed = true
      cancelAnimationFrame(scene.frame)
      canvas.removeEventListener('pointerdown', pointerDown)
      canvas.removeEventListener('pointermove', pointerMove)
      canvas.removeEventListener('pointerup', pointerUp)
      canvas.removeEventListener('wheel', wheel)
    },
  }
}
