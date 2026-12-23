---
name: planmode
description: How to plan any project or big request. First imagine the absolute pinnacle the request can reach (anything not proved impossible), split it into MUST and CAN, push both to the limit of possibility and generalization, ask the owner about CAN choices with tunable SVG examples, then hand the finished spec to the logger-keeper, which freezes plan + final goal + goals + todos for the WHOLE project. Use for "/planmode", "plan this", any new project or new session goal.
---

# /planmode

A plan is made ONCE per project and then frozen; after that only the owner's own order changes it. Take time here.

## Every request, big or small (this part is always on)
A hook repeats it with every message. Small asks need no frozen plan, but always these five steps, quietly:
1. **Picture the best result** the request can reach, and everything the person could have meant.
2. **List the ways** to get there. Reuse what exists first.
3. **An unsafe way is not an answer.** Ask what exactly is unsafe, then change the way until that is gone, or find another.
   Say "it cannot be done" only with proof, and name what you tried.
4. **Take the safest way that does all of it**, not the easiest one, and do it yourself. Do not hand steps to the person.
5. **Check the result** before you report it.
Only these wait for the person: money, publishing, deleting, sign-ins, and security prompts.

## 0. Run every startup skill first (never skip one)
Before steps 1-5, invoke these with the Skill tool, in order, and carry what each finds into the plan:
1. `/laziness`: who already solved each piece; reuse the original.
2. `/ponytail`: smallest design that fully solves it.
3. `/generalize`: widen every one-case reach to every case.
4. `/robustness`: no silent wrong answer, no hang, no data loss.
Skip a skill that is not installed, and say so in one line.

## 1. Imagine the pinnacle
Picture the best possible version of what was asked: anything not proved impossible is allowed.
Example, "a calculator": it can do ANY possible operation, at the silicon speed limit, exact, on every device.

## 1b. Exhaustive list (assist step)
Before splitting, write down EVERYTHING the thing must do and can do: every feature, behaviour, input, output, edge,
failure, platform, user, modality (code, architecture, data, UI/design, UX, docs, tests, security, performance,
release, promotion, upkeep). Detailed, one line each, no "etc.". Then for each line gather the best known design
(who does it best, which original to reuse, which Anthropic skill applies: feature-dev code-architect for
architecture, frontend-design/unslop for UI, webapp-testing for web QA, pr-review-toolkit for review). Steps 2-4 pick
from this list; nothing enters the plan that is not on it, and nothing on it is dropped silently (refuse by name).

## 2. Split into two lists
- **MUST**: what the thing is for (a calculator MUST calculate). Push each item to its limit:
  "can it do every operation? yes -> all of them; if not -> every one that is possible, and name the rest with the proof".
  Speed, correctness, coverage: always the pinnacle, never "good enough".
- **CAN**: optional extras the owner may want (an interface, its style, themes, sharing, platforms).
  Also pushed to their limit once chosen.

## 3. Ask the owner only about CAN choices
- Every CAN item is always asked, one by one (AskUserQuestion), never skipped or assumed. Recommended option first.
- Ask for each CAN item even when it looks obvious; the owner decides, not the skill.
- For visual or broad choices (interface style, layout, colours), show a quick tunable SVG/HTML widget
  (show_widget) with the options, so the owner picks by looking, not by reading.
- MUST items are not questions: they are always the pinnacle.

## 4. Generalize every item
For each MUST and chosen CAN: does it reach every case it can (every language, platform, input shape, size)?
Widen it until a proof says it cannot go further (run /generalize). Write what done means for each, measurable.

## 5. Freeze the plan through the keeper
Send the finished spec to the logger-keeper (prompt starts with "FIRST Read ~/.claude-plus/plugin/agents/logger-keeper.md"):
final goal (owner's words + meaning), goals, every todo with its done-when and waits. The keeper writes it and marks it
FROZEN (`python ~/.claude-plus/logger/logger.py state plan PROJECT/frozen "..."`). From then on, the plan, final goal, goals and todos of that
project change only on the owner's own order.

## 6. After the freeze: only the owner changes the plan
- Claude never edits or pivots the plan on its own.
- The owner's word wins: when the owner orders a change to the plan, send their exact
  words to the keeper, which logs them, makes the change and freezes the plan again.
- A request that is not about this plan: say so and suggest a new session (offer a start_session card with a brief).
  If the owner says do it here, do it here.
- Todos may only be closed with proof (keeper checks). Steps are not added, reworded or removed, except on the
  owner's order or by the keeper recording a proved fact about an existing step (its waits, a result).
