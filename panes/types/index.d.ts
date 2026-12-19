export type Goal = { id: number; n: number; words: string; meaning: string; at: string }
export type Todo = { key: string; value: string }
export type Note = { id: number; at: string; title: string }
export type Usage = { percent: number; resets: string }
export type Account = { name: string; current: boolean; hourly: Usage | null; weekly: Usage | null }
export type Snapshot = { goals: Goal[]; todos: Todo[]; notes: Note[]; accounts: Account[]; autoSwitch: boolean; switcher: string; error: string }

declare module 'claude-code' {
  interface PluginState {
    'logger-plus': { snap: Shaped<Snapshot> }
  }
}
