export type Answers = (string | string[])[]
// One way through the card. What was clicked is an entry of the notebook (kind choice) and stays until the logger-keeper removes it; the same answers are one entry.
export type Tree = {
  text: string
  answers: Answers
  block: string[]       // what is asked for before anything is changed: keeper, plan
  since: number         // when the answers came, in seconds as the notebook counts them; no two are the same
  free: boolean         // all of it was there
  plan: boolean
  plain: boolean        // nobody clicked: it holds until somebody does, and has no entry
  key?: string          // of its notebook entry
}

// answers: the clicks so far; null: not even "the same job?" was answered
export type Half = { text: string; answers: Answers | null }

export type Chat = {
  seen: boolean         // the person has written in this chat before
  half: Half[]          // messages whose card a newer message closed, oldest first
  answers: Answers | null      // the newest ones
  trees: Tree[]
  loaded: string[]      // the skills that are in memory since the last tidy-up
  afk: boolean          // the person is away
  owes: boolean         // a medium or big job changed something since its end was last checked
  rounds: number        // rounds a search for perfect may have: 5, or 10 after "rounds more"
  running: string[]     // the numbers of what was started in the background and is not back
  tidied: boolean       // a tidy-up happened, the skills are to come back
  anew?: boolean        // /project was typed and the card not yet answered since
}

declare module 'claude-code' {
  interface PluginState {
    'plus-quiet': { chat: Shaped<Chat> }
  }
}
