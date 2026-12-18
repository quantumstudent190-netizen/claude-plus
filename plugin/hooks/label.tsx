import type { ClientModule } from 'claude-code'

// The account name, centred in the widest free run of its row; a click opens the account window.
export const place = (len: number, columns: number, beneath: readonly { x: number, y: number, columns: number, rows: number }[]) => {
  const taken = new Array(columns).fill(false)
  for (const b of beneath) if (b.y <= 0 && b.y + b.rows > 0)
    for (let x = Math.max(0, b.x); x < Math.min(columns, b.x + b.columns); x++) taken[x] = true
  let best = [0, -1], start = -1
  for (let x = 0; x <= columns; x++) {
    if (x < columns && !taken[x]) { if (start < 0) start = x; continue }
    if (start >= 0 && x - start > best[1] - best[0]) best = [start, x]
    start = -1
  }
  const gap = best[1] - best[0] - 2            // a blank each side of the chips
  return gap >= len ? best[0] + 1 + Math.floor((gap - len) / 2) : -1
}

const Label: ClientModule<string, boolean> = (name, surface) => {
  const at = place(name.length, surface.columns, surface.beneath)
  surface.onPointer(e => {
    if (e.type === 'enter' || e.type === 'leave') surface.setState(e.type === 'enter')
    if (e.type === 'up' && (e.button ?? 'left') === 'left') surface.post('open')
  })
  const { Box, Text } = surface.elements as any
  if (at < 0) return Box({})
  return Box({ paddingLeft: at, children: Text({ dimColor: !surface.state, children: name }) })
}
export default Label
