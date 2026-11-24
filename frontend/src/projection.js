const MAINLAND = (states) => states.filter((row) => row.kind === 'mainland')

export function landPath(states) {
  return MAINLAND(states).map((row) => row.d).join(' ')
}

export function shareFromValue(value) {
  const match = String(value).replace(/,/g, '').match(/^(-?\d+(?:\.\d+)?)\s*%/)
  if (!match) return null
  const published = Number(match[1])
  return {
    published,
    lit: Math.max(0, Math.min(100, Math.round(published))),
  }
}

export function shareFromReading(reading) {
  if (!reading) return null
  const unit = `${reading.unit || ''}`.toLowerCase()
  const isChange = /year earlier|a year$|during the financial year/.test(unit)
  if (isChange) return null
  return shareFromValue(reading.value)
}

function rng(seed) {
  let a = seed
  return () => {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function dotsInLand(pathData, count, viewBox, seed = 1) {
  if (typeof Path2D === 'undefined' || typeof document === 'undefined') return []
  const [, , width, height] = viewBox.split(' ').map(Number)
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  const path = new Path2D(pathData)
  const rand = rng(seed)
  const points = []
  let tries = 0
  while (points.length < count && tries < 25000) {
    const x = rand() * width
    const y = rand() * height
    if (ctx.isPointInPath(path, x, y)) points.push({ x, y })
    tries += 1
  }
  return points
}
