export type Chat = {
  seen: boolean         // the person has written in this chat before
  half: (string | string[])[] | null      // the answers of a card that was closed before its end
  answers: (string | string[])[] | null
  loaded: string[]      // the skills that are in memory since the last tidy-up
  block: string[]       // what the answers ask for before anything is changed: keeper, plan
  since: number         // when these answers came, in seconds as the notebook counts them
  served: boolean       // all of it was there
  plan: boolean
  afk: boolean          // the person is away
  owes: boolean         // a medium or big job changed something since its end was last checked
  rounds: number        // rounds a search for perfect may have: 5, or 10 after "rounds more"
  running: string[]     // the numbers of what was started in the background and is not back
  tidied: boolean       // a tidy-up happened, the skills are to come back
}

declare module 'claude-code' {
  interface PluginState {
    'plus-quiet': { chat: Shaped<Chat> }
  }
}
