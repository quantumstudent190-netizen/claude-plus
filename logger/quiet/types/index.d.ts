export type Chat = {
  seen: boolean         // the person has written in this chat before
  answers: string[] | null
  loaded: string[]      // the skills that are in memory since the last tidy-up
  block: string[]       // what the answers ask for before anything is changed: keeper, plan
  since: string         // when these answers came
  served: boolean       // all of it was there
  plan: boolean
  afk: boolean          // the person is away
  running: string[]     // the numbers of what was started in the background and is not back
  tidied: boolean       // a tidy-up happened, the skills are to come back
}

declare module 'claude-code' {
  interface PluginState {
    'plus-quiet': { chat: Shaped<Chat> }
  }
}
