import type { EngineInterface, Register, SessionRateLimit } from 'claude-code'

// Runs the switcher's own feeder (one writer for usage.json); a missing switcher or Python is named in the debug log.
const FEED = "import os,runpy,sys;p=os.path.expandvars(r'%LOCALAPPDATA%\\claude-account-switcher\\app\\usage_feed.py');sys.argv=[p,sys.argv[1]];runpy.run_path(p,run_name='__main__')"

async function feed($: EngineInterface, limits: SessionRateLimit[]) {
  if (limits.length === 0) return
  const windows = (await $.session.info()).platform === 'windows'
  const r = await $.process.run(windows ? ['python', '-c', FEED, JSON.stringify(limits)] : ['sh', '-c', 'd="$HOME/.claude-plus/switcher/app"; exec "$d/python" "$d/usage_feed.py" "$1"', 'sh', JSON.stringify(limits)], { timeoutMs: 30000 }).catch((e: unknown) => ({ exitCode: -1, stdout: '', stderr: String(e) }))
  if (r.exitCode !== 0) $.ui.log(`plus-usage-feed: ${r.stderr.slice(-300)}`, { to: 'debug' })
}

export const register: Register = on => {
  // no session.start feed: a resumed session reports its last cached limits, which can belong to the account
  // it ran on before a switch (2026-12-20: the other account's used-up week was shown as this one's). Live measures only.
  on('session.measure', async ($, e, next) => {
    if (e.changed.includes('rateLimits')) await feed($, e.rateLimits)
    return next(e)
  })
}
