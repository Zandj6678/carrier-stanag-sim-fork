async function request(path, options = {}) {
  const response = await fetch(path, {
    cache: 'no-store',
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok || data.ok === false) {
    throw new Error(data.error || `${path}: HTTP ${response.status}`)
  }
  return data
}

export const getJSON = (path) => request(path)

export const postJSON = (path, body) => request(path, {
  method: 'POST',
  body: JSON.stringify(body),
})

export const opsApi = {
  entities: () => getJSON('/api/ops/entities'),
  summary: () => getJSON('/api/ops/summary'),
  pipeline: () => getJSON('/api/ops/pipeline'),
  missions: () => getJSON('/api/ops/missions'),
  events: (limit = 80) => getJSON(`/api/ops/events?limit=${limit}`),
  command: (aircraftId, action) => postJSON('/api/ops/command', {
    aircraft_id: aircraftId,
    action,
    reason: 'CONTROL',
  }),
  fake: (action, rate = 2) => postJSON('/api/ops/fake', { action, rate, seed: 7 }),
  simulateCatapult: (payload) => postJSON('/api/ops/catapult/simulate', payload),
  ingest: (event) => postJSON('/api/ops/ingest', event),
  stream: () => new EventSource('/api/ops/stream'),
}
