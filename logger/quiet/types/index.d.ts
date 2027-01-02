export type Answers = (string | string[])[]
// One way through the card. What was clicked stays on for its chat until the person clears it on the card; the same answers are one.
export type Tree = {
  text: string
  answers: Answers
  block: string[]       // what is asked for before anything is changed: keeper, plan
  since: number         // when the answers came, in seconds as the notebook counts them; no two are the same
  free: boolean         // all of it was there
  plan: boolean
  plain: boolean        // nobody clicked: it holds until somebody does, and 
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
  rounds: number        // rounds a search for perfect may have: 5, or 10 after "rounds more"
  running: string[]     // the numbers of what was started in the background and is not back
  tidied: boolean       // a tidy-up happened, the skills are to come back
  door?: boolean        // the talk door is open: Claude's words are shown
}

declare module 'claude-code' {
  interface PluginState {
    'plus-quiet': { chat: Shaped<Chat> }
  }
}
