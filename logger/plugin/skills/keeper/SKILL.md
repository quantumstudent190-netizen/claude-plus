---
name: keeper
description: Talk to the logger-keeper directly: the owner's own order goes to the keeper (Sonnet 5.6, low effort), which checks and carries it out on goals, todos and the logger. Use for "/keeper ...". Only the owner types it.
disable-model-invocation: true
agent: claude-plus:logger-keeper
model: claude-sonnet-5-6
effort: low
---

FIRST Read ~/.claude-plus/plugin/agents/logger-keeper.md.

This order comes DIRECTLY FROM THE OWNER (typed by them as /keeper), not from main Claude:

$ARGUMENTS

Carry it out. The owner's own word is the authority for their order, but still check facts with your own commands
before writing, and say plainly what you did, what you refused and why (e.g. a frozen plan changes only on the owner's
own order). End with the open todos you touched.
