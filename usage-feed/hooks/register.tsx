import type { EngineInterface, Register, SessionRateLimit } from 'claude-code'

// Runs the switcher's own feeder (one writer for usage.json); a missing switcher or Python is named in the debug log.
const FEED = "import os,runpy,sys;p=os.path.expandvars(r'%LOCALAPPDATA%\\claude-account-switcher\\app\\usage_feed.py');sys.argv=[p,sys.argv[1]];runpy.run_path(p,run_name='__main__')"

async function feed($: EngineInterface, limits: SessionRateLimit[]) {
  if (limits.length === 0) return
  const r = await $.process.run(['python', '-c', FEED, JSON.stringify(limits)], { timeoutMs: 30000 }).catch((e: unknown) => ({ exitCode: -1, stdout: '', stderr: String(e) }))
  if (r.exitCode !== 0) $.ui.log(`plus-usage-feed: ${r.stderr.slice(-300)}`, { to: 'debug' })
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    const u = await $.session.usage().catch(() => null)
    if (u) await feed($, u.rateLimits)
    return started
  })

  on('session.measure', async ($, e, next) => {
    if (e.changed.includes('rateLimits')) await feed($, e.rateLimits)
    return next(e)
  })
}
