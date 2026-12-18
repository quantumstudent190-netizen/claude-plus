import type { ClientModule } from 'claude-code'

// The account button under the message box: click opens the account window.
const Label: ClientModule<string, boolean> = (name, surface) => {
  surface.onPointer(e => {
    if (e.type === 'enter' || e.type === 'leave') surface.setState(e.type === 'enter')
    if (e.type === 'up' && (e.button ?? 'left') === 'left') surface.post('open')
  })
  const { Text } = surface.elements as any
  return Text({ dimColor: !surface.state, children: name })
}
export default Label
