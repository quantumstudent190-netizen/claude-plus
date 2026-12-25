# Which part of Claude+ asks the mini brain

The rule: the brain is asked where a **sentence has to be understood**. Where a program can know the answer for sure, a program decides: it is faster and never wrong about it.
The brain only hints. It never blocks by itself, and every part works without it.

## Uses it
| Part | What it asks |
|---|---|
| `hooks/goal_gate.py` | small or big task? a correction? a new request? |
| `hooks/keep_going.py` | did you say stop? does the reply say that work is left? does it hide a failure? |
| `hooks/asks.py` | requests and rules of the whole chat, and what is wrong at the end of a turn |
| `hooks/live.py` | does a step break a rule, work against the goal, or does a thought decide what is yours to decide? which skill fits? |
| `hooks/checks.py` | does the last report say that work is left, or tell of a failure? (for whoever has to decide "is it done?") |
| `hooks/fit_rules.py` | starts the end-of-turn look of `asks.py` |

## Does not use it
| Part | Why not |
|---|---|
| `hooks/own_guard.py`, `hooks/never.py`, `hooks/folder_guard.py`, `hooks/logger_guard.py` | They hold back or repeat exact things. A guard must not depend on a guess |
| `hooks/advisor_gate.py`, `hooks/pace_gate.py`, `hooks/report_due.py` | They count and compare: calls, use, lists |
| `hooks/afk_answer.py` | Takes the answer that is marked as recommended. Choosing for you is not the brain's job |
| `hooks/after_compact.py`, `hooks/prompt_memory.py`, `hooks/log_calls.py`, `hooks/usage_view.py` | They carry your exact words and numbers. Reading them with a model could only change them |
| `hooks/places.py` | Where folders are on Windows, macOS and Linux: exact |
| `hooks/stale.py` | A forgotten program is known by its age, its work and its owner |
| `hooks/wake.py`, `hooks/wakemark.py` | A chat is marked by its messages; the reset time is a number |
| `mind/` | Finds old notes with its own search model (234 MB), made for searching and much faster at it |
| `improve/` | Works on measured costs. The words of a finding are judged by Claude, which is better at it and runs rarely |
| `jobs/`, `kaggle/`, `watchdog/`, `logger/`, `packs/`, `browser/`, `plugin/`, `switcher/` | Processes, files, limits and accounts: all exact |
