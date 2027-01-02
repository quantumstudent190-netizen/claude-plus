# Changes

## 3.6.0.1

- At every helper start Claude now hears which helper size your usage limits allow (none, Haiku, Sonnet, Opus), counted over all your accounts, so the work lasts to the next 5-hour reset. A bigger one is held once; the same call again goes through.
- Every message now names the skills still on in the chat, also when you skip the card. Before, they were sent once and then never mentioned again until a tidy-up.
- What you click on the question card now stays on for its chat. A new message or a finished answer no longer ends it; **Clear last tree** on the card takes the newest choice away.
- Once a plan page is made, follow-up messages in that chat are not held back again.
- The talk door is back: Claude's words are shown only after it opens the door with a reason (`talk report`, `question` or `blocked`). The answer marks are gone.
- Fixed: two installs at once (the daily update beside an install line) no longer share their staging folder.
- New skill `godlike` for medium and big jobs: say "godlike", and every part of your wish gets a finish line set as high as it goes, so the work does not stop at good enough. Reports stay honest.
- Pictures, textures and icons are made by a strong model and must match the look of the game or app.
- New: `/send MESSAGE` sends a message directly. No question card opens and your answers on it stay as they are. Pictures and `@file` do not work in it. While Claude works, it goes in right after the step under way. It shows once in the chat.
- Every slash command of Claude+ acts at once, also while Claude works. Before, all but `/send` waited for the end of the round. What a command tells Claude goes into the running round.
- The question card knows more kinds of work. Other games: Unity or Godot, Unreal, browser or phone, own code. Also new: parts for 3D printing, voice or sounds, four kinds each of website, film and new program, and for a PC, server, data or automation. Answers you gave before still hold.
- New: the question card can always be skipped. Its first question has a Skip button, and closing the card at any later question skips the rest: no more questions, nothing held back.
- The blocker for medium and big jobs holds only file changes now. Before, it refused every command, so a plan could not prove its facts by a run. A command that runs out of time says so by its own name.
- Plan, status and map pages: folders that Git ignores are counted, not walked through. In a project with half a million such files the plan page never came.
- Skill `planmode`: a plan is right by construction. One rule for all cases instead of hand-made lists, every step proved before it is built, and a surprise while building means: stop and plan that piece again.
- Skill `design-proof`: five more places for ready parts and styles, with their licences.
- Films: the fast way is now the standard (skill `film-recipe`): twice as many moves in the same time, fewer words, music only. A new program, `mix.py`, fits a song to a film. Every video gets a song of its own.
- New: the updater keeps your copy equal to the tested branch `main` instead of waiting for a release. Small things come in by themselves and no chat speaks of them (only a new first or second number is told); a change taken back on `main` leaves your PC too. A download that is not whole changes nothing, and a change that does not go in is tried three times at most, then by hand (`setup.py update`).
- New: the card knows games of every engine, mods, pictures and logos, and work on the PC, a server, data or automations.
- New: at the first message of a day Claude is told which skills and rules are your own, so they win over ours.
- New: skill `plan-gaps`: a finished big thing is tried once, promise by promise, then everything is repaired in one go.
- An add-on of Claude+ that you switched off stays off after an update.
- Better on a Claude Code you have changed a lot: a protected (read-only) settings file is named before anything is changed, a settings file that is a link stays a link, and Claude also writes down which of your own skills do the same job as one of ours, so that yours are used.

## 3.6.0

- Planned runs and other chats that start by themselves no longer hang at their start. A listener of Claude+ kept them waiting until the app gave up after about 16 minutes ("The session stopped responding").
- **The door is gone.** No more yes or no questions to Claude, no small model that guesses, no last list. In three days of our own use Claude answered "no" to 94 of 100 of them, because no is less work.
- **New: the question card.** After your message you click what the job is and how big. The program puts the right skills into Claude's memory itself, once, and again after a tidy-up. Later messages have a Skip. Where it makes sense you can click several answers (a website and a program): the skills of all of them come, each once. Two messages can have two different answers: both hold, each until its own goal is closed or everything is delivered. A card that a new message closes keeps your clicks and goes on at the same question.
- **New: your language.** All that Claude+ shows you comes in the language you set in Claude Code (`language` in its settings), else the one of the Claude app: the card, commands and their answers, the status, plan and map pages, the diagram, the accounts window, notices, questions of the guards, the installer. German, Spanish, French, Hindi, Indonesian, Italian, Japanese, Korean, Portuguese; any other: English. Claude made the translations; no native speaker has read them yet. What only Claude reads (skills with their lines in the menu, guides, help texts of the programs) stays English.
- **New: a real blocker.** Medium job: nothing can be changed until the keeper has written the goal. Big job: the plan page must stand too.
- **New: commands** for all that is done the same way each time, with a slash for you and as one tool for Claude: `/pstatus`, `/planpage`, `/keeper`, `/goals`, `/find`, `/note`, `/timer`, `/jobs`, `/accounts`, `/account`, `/afk`, `/finish` and more. The skill `keeper` became one. What the notebook hands over (`/goals`, `/find`, `/timers`, `/who`) comes as readable lines, no longer as program text.
- **New: `/diagram`** draws all of Claude+. A click on a part opens the diagram under it, down to the single decision.
- Claude's words are shown only at the true end: no goal of the chat open, nothing of it still running. Before, a short answer could come in the middle.
- The status page has a much bigger top (1,000 points in the chat, 85% of the window as a file). Its comment field is gone, on maps and plans too: write in the chat what should change.
- Every skill stands in at least one last branch of the questions. With your first message of a day Claude+ looks for skills of yours without a place, and Claude gives them one (`/place`).
- Nobody has to open the files of Claude+ any more: `/guide SKILL [FILE]` gives the text. Before, Claude Code asked you for permission each time.
- Away by itself: no key, mouse, controller or message for 10 minutes, or a game is open (a controller counts on Windows only; on Linux keys and mouse are seen under GNOME only). With Claude's window in front and a key or the mouse just used you count as there, also with a game open or after `/afk`; the moment another window is in front, you are away again. While you are away, a permission question gets the answer No by itself and Claude takes another way, so nothing stalls. A Yes is always yours. The card of Claude+ and the yes to a plan wait for your click, also while a game is open. Claude's own questions do not bother you while you are away: it decides itself and tells you what it chose. Only something crucial opens as a question and waits for you. After `/afk` Claude is told again that you are away when the chat was tidied up.
- Changed: before the final answer Claude is told what still runs and ends it itself; the program no longer ends it (only what a helper left behind). A wake-up names what hangs, not its goal, and a wait for another goal is no longer sent back.
- Fixed: invisible windows in Alt+Tab. Page checks, films and the spare browser started your Edge hidden, and Windows listed its pages there. They now use a small Chrome that has no window.
- Games are also found by what Windows itself knows as a game; tools for making games (Roblox Studio) are none.
- Films and music: the first choice is a cool, fast song and the picture moves on its beat; only the moments that matter have a sound, no kind twice in a row; sounds stand at one and a half times the song, laid over it by one command (`fit.py mix`), and the song dips by 3 to 5 dB under each; the camera moves much more. The film takes the tempo of its song, one number in `src/core.js`. `fit.py` now wants the speed you ordered: `SONG@BPM`.
- Every skill that models, paints or lights something points at the one about realism.
- New skill `ownership`: the proof that a work is yours (history, dates, licences of parts by others, what stays secret), loaded with every project.
- Changed: only words and thoughts wait for the end. Pictures, sent files, phone notices and question cards come at once.
- Gone with the questions at the door: the check of task list, notes and texts at every 12th action, and the proof that a skill was loaded. The keeper checks the result instead. "Nothing left out" now looks in 23 places; the log of the door was the 24th.
- Gone: "hints only" (`setup.py strict off`). The guards hold in the same way on every PC.

## 3.5.0

- A short list of skills: what belongs together shares one line, so 131 skills of the packs take 22 lines in every chat instead of 131. Nothing is gone: each skill lies whole inside its big one (`parts/NAME/GUIDE.md`), and the door finds it by its old name. A command such as `/claude-plus:unslop` is no longer in the menu: write the name, and Claude reads that part. A skill of your own with the same name still wins and stays as it is.
- After a change of account your chats stand in the list of the new account too. Before, that needed a script of its own that only the maker's PC had. A chat you deleted in one account does not come back there.
- A quiet chat is quiet on every screen: Claude's thoughts are held back too, not only the words of an answer. Some screens showed them as talk in the middle of the work.
- New in the pack `code`: `find-skills` by Vercel (MIT). When no skill of yours fits, Claude searches the open directory skills.sh, reads what it found before it goes in, and asks you first.
- New skills: `release` (a new version, step by step) and `switch` (what to look at after a change of account).
- Skills `design-proof` (taste rules, eyes after the numbers), `film-music` (rules from clients of launch films) and `photoreal-threejs` (a sky that lives) brought up to what we use ourselves.
- Skill `design-proof` knows how to make a site that plays like a film: scrolling moves the story, flat drawings get depth, every scene can be touched, and the same words stand ready as a normal page.
- Claude+ has a brand of its own: a door that opens (big things wait for your yes) and a checked plus as the small icon, in marigold and soot. The accounts window, the tray icon and this page wear it. Before, they borrowed Claude's logo and its clay color.
- An update also brings the newer copy of a hidden browser when Claude+ names one; before, the first copy stayed for good. While the browser is in use, the new copy waits for the next check.
- The accounts window shows where the keyboard is.
- The page check of `design-proof` walks to the end of a page whose buttons come with scrolling; before, it stopped early and called the rest unreachable.

## 3.4.0

- The clicking browser is now `gunwale`, in place of `hands`. On Windows it runs on Gunwale, a separate checked copy with a profile of its own that is deleted after each run, on a hidden desktop: nothing shows on your screen and the keyboard stays yours. On Linux and macOS it still runs on Moli. Your saved sign-ins stay. Restart Claude Code once after the update; what the old tool had downloaded goes with the update after this one.
- Skill `film-recipe` is new inside: one method for every film (story, a table of beats, motion, flat drawings that turn into depth, changes of scene, sound) with a ready kit, recorded free sounds and a check that names every place where things cover each other. The other film skills and the agent `art` point to it.
- Skill `photoreal-threejs`: built parts, snow and moss by slope, ray-marched smoke, things that break, rolling sea, foam.
- New skill `quick-3d`: small 3D models without Blender, made, made lighter and moved with a few typed lines. The three tools behind it (Sculta, Hullyeah, BoneDry) stay with their makers and are fetched in a fixed version when needed.
- Skill `design-proof`: a table of ready moving parts for pages, each with its license.
- A hidden browser that could not be fetched is fetched again with the next update check; before, it stayed away until you asked.
- A command that has ended no longer raises the alarm "no sign of life" when a helper started it.

## 3.3.1

- New skill `fast-route` (`/claude-plus:fast-route`): when the work goes round in circles, Claude drops what only proves things again and takes the shortest way to the end. It says what it left out.
- New flag `userafk`: say that you are away ("afk"), Claude switches it on, tells you, and works alone. No question card opens, and it only stops when nothing is left that can go on without you. Money, publishing, deleting and passwords still wait for you. Your next message ends it.
- The status page shows only jobs that run or wait, no longer those that ended days ago, and Claude looks at the finished page before it shows it.
- `report=done` is no longer refused because of a command nobody started: Claude Code keeps a shell ready for the next command, and the door took it for work. A helper that is back no longer counts as running.
- The accounts page on Linux and macOS answers a stranger with a clean refusal; before, the line was sometimes just cut.

## 3.3.0

- New license, [Claude+ License 1.0](LICENSE): free to use at any work, to change and to share. Not allowed: selling it, or building it into a product that is closed or costs money. Versions up to 3.2.0 stay under MIT.
- The rules hold on every PC. Until 3.2 the guards of a new install only gave Claude hints, so it behaved otherwise there; now they stop it, as on the PC where Claude+ is made. You are never stopped. `setup.py strict off` goes back to hints. An update switches this on once and says so.
- All skill packs are on after an install, and once with this update; a pack you switch off stays off. New in the pack `video`: [claude-real-video](https://github.com/HUANGCHIHHUNGLeo/claude-real-video), with its program, so Claude can watch a video. The big packs list each skill with one short line.
- 36 more skills. From their makers: 22 for Roblox by TabooHarmony, two for game menus, four for Blender, `handoff`. Our own, until now only on our PC: `visual-critic` (fresh critics until nothing that matters is left), `film-recipe` (a kit, a check program and notes for drawn films), `film-series`, `release-video`, `morph-promo`, `video-sort` (what a video says, shows and points to), `roblox-stylized-world`.
- Anthropic's six plugins that we work with (reviews, planning code, rules files, usage) come with the install, once, only where you have none. Uninstall takes out those that came this way.
- `kaggle_run.py push … --gpu-or-cpu`: no graphics card after 5 minutes in the queue, then the same command runs without one.
- A goal can be handed to a helper (`logger.py hand-over GOAL REPO`): it gets the goal alone, with a folder and a branch of its own, and the chat goes on with the next goal. Four helpers and the chat are five goals at the same time. `deliver` merges at once and clears folder and branch away, here and online. A helper that breaks off gives its goal back, with its work so far.
- As on the PC where Claude+ is made: web pages are read with the hidden browser (`web_route.py`; a second try of WebFetch goes through), and a chat is summarized only near 467,000 tokens, where your model has that room. A value you set yourself stays.
- Heavy jobs of all chats stand in one queue: one after another, so each has the whole speed. Two lines, one for the processor and one (`--gpu`) for the graphics card. `--now` is for servers and jobs that only wait, `--after JOB` makes a chain; `jobs.py ls` shows who waits for whom (`test_queue.py`). Measured: of two equal jobs the first is done in half the time, the second no later (`watchdog/MEASURED.md`).
- The containers are simpler. Without a game nobody has a ceiling any more: the place in line decides, one thread stays free, and what you see goes first. While a game runs, Claude fills the PC up to 60% and background programs up to 90%, never on the threads of the game. Measured nine times on empty Windows PCs with 4 threads: no late picture, and 54% to 66% more work done than under the old ceiling (`watchdog/measure_feel.py`).
- The switcher changes to an account that was full only 5 minutes after its reset, not in the same second.
- The README names the way back for copied rules, timers and never-rules too.

## 3.2.0

- Claude+ ships its own directives (`hooks/claude-plus.md`): when, what to do, and why. Getting better after each job is one of them. Every chat gets them at its start; your own rules win, and an update never touches your files (`test_directives.py`).
- No final report before everything is over. `report=done` names once which commands and jobs of the chat still run; sent again, the program ends them all, with everything they started, and only then the gate opens. Helpers and chats Claude stops itself first (`test_door.py`).
- Less usage: the door never needs a second answer any more, prints the skills the keeper chose with the answer, and in the middle of the work lets the answer go along with the next action. Measured on a day of 928 steps: 7% of all reading went into its questions.
- New skill `perfect`: `/claude-plus:perfect TARGET` starts the search for weak points on whatever you name. After 5 rounds the door stops it: Claude decides whether it is good enough or goes on, to 10 at most. It runs at the end of a goal; a wish that comes meanwhile waits as a goal of its own.
- Long rules of yours never push the directives out of a new chat: Claude Code keeps about 10,000 letters of one message at the start, so yours come in one of their own, and what is too long is named.
- An update whose last step fails is tried again, then finished by the next update; before, Claude+ could stay switched off. The daily update no longer opens a window. Two chats that search at the same moment no longer store every line twice.
- Small wishes in `habits.md` hold from the first word of every new chat; before, only once the skill `good-habits` was read.
- New skill `normalize`: a job that took many rounds becomes a recipe (faults and cures, a check program, ready tools), so the next one of its kind is right in one go.
- New skill `one-piece`: the simplest and most efficient way for any work, like a car chassis cast in one piece instead of welded from many parts. With examples for finding a fault, repairing, planning, 3D models, texts, data, checks and daily work. It takes in the skill `anti-overengineering`, so there is one skill for simplicity, not two; the door asks for it at a new goal and while you work.
- A helper leaves nothing running behind (`helper_end.py`). It wants to end while commands it started still run: it is told once to wait for them or to do without; what still runs when it ends again is ended, with everything it started. A helper that was stopped or broke down: the same, when the chat's round ends and no other helper works. Whose command it is and which programs belong to it is read exactly, never guessed.
- A silent task that computes is seen as working again. Claude Code 2.1.358 no longer writes the command into the command line, so its processor time was not found, and Claude was woken for nothing; now a task is known by its own output file, and everything a shell started for it counts, also what Git Bash lets go (`family.py`).
- The words after an install tell the whole way back for copied rules: the lines in all three files, and the timers and never-rules. 3.1.0 names only `rules.md`.
- No gate takes two calls any more. `report=answer` opens at once, also while things run, also how it goes, as often as needed; when a small model says that a message needs only words, it is open by itself. `report=midway` is gone (`test_door.py`).
- What the two calls showed comes back by itself: what each gate is for with every message, the last list with every 12th action, after a summary and when the final gate opens. The habits `second-check` and `good-habits` are asked in turn with the others.
- An update while chats are at work: every file changes in one go, so no chat ever reads half a file or finds a skill missing (`test_update_live.py`: twelve updates under load).
- "Perfect" means perfect: a goal in which you ask for it is only closed when fresh helpers searched for weak points and only small, not very significant points are left. The logger itself refuses before that (`test_logger.py`); keeper, plan, second check and the last list of the door say it.
- Maps, plans and status pages show everything that is known about a project: `collect.py` asks 24 places (files, git, notebook, chats, your words, memory, jobs, robots ...). A page is refused while one found thing is missing; a place that cannot be read is named (`test_collect.py`).
- Comments sent from a map count as your own words in the notebook.
- Comments from a map or status go out as attached quotes: the box is the name, the comment the text (`test_page.py`).
- Guards: a command of 60 KB could keep a guard busy for a minute. Now each call is judged within 8 seconds, or shown to you. Seven ways to hide a goal command in stored text are closed (`test_guard.py`, `test_own_guard.py`).
- Windows hides files with a path of more than 259 letters. Chats of helpers often have one, so the search missed them, a working helper was called silent, and the account switcher could take a chat at work for a resting one. All parts see them now (`test_logger.py`, `test_wake.py`).
- Account switcher: when the PC goes off in the middle of a change, the sign-in from before comes back, and no saved account is mixed with another; a sign-in you made by hand since then stays (`test_switch.py`).
- Install and uninstall work in a Windows home folder with any letters (tried with 中文 Ł). Half an emoji or an empty call ends no part with an error (`test_words.py`).
- Status and map pages: very long paths are seen, a folder that cannot be read is named, a key in the words of a goal is hidden (`test_collect.py`).
- Install and update: when a file cannot be changed, all go back to how they were, and it says why (`test_update_live.py`).
- Account switcher: an account just added gets its usage readings (before, only after you had left it once). An `add` that fails puts the sign-in back. A save stopped half way loses nothing. Many readings at the same time lose none. `tell` refuses a chat it does not know and sends at once when there is usage. Names with & work in the menu; new names may not hold & ^ % !. Windows user names with letters like é work (`test_switch.py`, `test_plus.py`).
- Jobs: a missing folder is said before the start; signs like & > % and quotes in a word arrive as they are, and what Windows cannot hand to a `.cmd` file is refused (`test_words.py`); a job whose starter was closed is still seen and can be stopped; `Build` and `build` no longer share files.
- Kaggle: the answer of an older run never stands for a new one; a command without quotes or an unknown word is refused; files and commands with letters like é are sent; what git knows but is not there is named (`test_kaggle.py`).
- Hidden browser: a site that signs it out never signs you out (`test_server.py`).
- Lessons (`issues.py`): many chats at once lose none, a damaged list is kept aside, times are right in summer too, and what happens between the list and `done` comes next time (`test_issues.py`).
- Packs: an update brings the newer version of a skill in a pack that is on; `film-music` and `make-music` come together. New songs never mix with older ones of the same name, and `online` makes the finished files too.
- Watchdog: a job that waits for memory goes on even when the list of jobs could not be read for a moment.
- Skill proposals measured anew on 200 real messages: the small model alone 89% right, with Claude's decision 95%; numbers in the README. The door now says that a proposal is a guess.
- Messages to other chats (`tell`) and timers never get lost, built anew: each one is a file of its own that only its chat takes away. Many at the same moment, a chat at work, one in a terminal, one that stays closed for days: all of them wait. An archived chat is refused, and its timer rings when it is back. A message goes at once unless the account is known to be full (`test_switch.py`, `test_wake.py`, `test_alarm.py`).
- A PC watchdog that has ended, whatever ended it, is started again with your next message (`test_guardian.py`).
- A Windows user name with a space, an apostrophe or letters of another language: the commands Claude+ prints and writes into its guides stand in quotes, and the watchdog starts (`test_hints.py`).
- The right-click menu of the switcher is read from a folder that stays. Until now it was the download folder, so the menu was gone after an update.
- Timers: "friday 19:30" said on a Friday morning is this evening, not next week. A time with an offset (`+01:00`) works. "09:00" on weekdays, said on a Saturday, begins on Monday, not on Sunday. One that you set by hand in a terminal goes to the chat you used last; it never came before (`test_timers.py`, `test_alarm.py`).
- Two account names that differ only in capital letters are refused; Windows and macOS keep both in one folder.
- The guard of an acquired folder, built anew from two rules. A write that is certain is refused: a file tool with a path there, a redirect, and the commands that change files (copy, move, delete, make, git, `sed -i`, their PowerShell names), from wherever the shell stands. Every other command that stands in the folder or names it goes through with one sentence that says whose folder it is: programs that may read or write (tar, curl, npm, python) are not guessed at (`test_folder_guard.py`). `duplicate` works before the first goal is done, too: it gives the folder as it is now. Folders kept by an older version on Linux and Mac are found again.
- Letters of every language pass through all hooks unharmed; before, one arrow or Chinese word in your own rules could keep them from Claude at the start of a chat (`test_letters.py`). The search finds words with ü or Ł in any case, and Windows paths. A second order given at the same moment, a copy of a folder that is in use, and the first notes of many chats at once no longer get lost or end in an error text.
- A Python program in a job may print any letter (one that the old alphabet of Windows does not know comes as `\u4e2d`); before, one Chinese word or arrow ended the job on Windows. A slip of the hand in the settings file of the containers is named, nothing is saved over it, and the watchdog writes it into its log; before, your own limits were lost without a word.
- Safe states of a folder are never lost or spoiled: not by closing a goal twice, setting it aside, or freeing the folder and taking it again; long paths are copied too. Two chats that ask for the same folder at the same moment: one gets it. A goal taken over after an account switch brings its folders along. A step added after a clean search opens that search again. `goals` shows all open goals, not five.
- Jobs: on Windows a command of two lines is refused in plain words; before, only its first line ran and it was called done. Uninstalling waits for running jobs and says what stayed. The shutdown time counts from half an hour before until three hours after it, over midnight too; before, "01:00" counted all day. An install names the parts you had switched off.
- A goal whose folder is gone is closed and says that no safe state was saved. Before it said "Not done" and closed it all the same.
- Making a plan, map or status page no longer asks "Claude wants to change Claude+ itself".
- Python 3.9 really is enough: all tests also run on it.
- The switcher names its commands when it does not know one.
- Wrong words, missing files, a damaged notebook: every command answers in plain words, and names the newest checked copy of the notebook (`test_words.py`).
- `photoreal-threejs`: the ten new techniques were each tried in a scene and measured; five texts were corrected.
- A gate command with something else behind it is refused with the reason; before, it got lost among the open questions and you got no answer.

## 3.1.0

| What | Before | Now |
|---|---|---|
| Final report | one call opened the gate | two calls: the first shows the last list, the second opens; work in between brings the list back (`test_door.py`) |
| Comments | only in plans, below the map | on every map, status and plan: one field always in sight, one button (`test_page.py`) |
| Mouse wheel | in the chat only after a click into the map | zooms at once |
| Lower half of status and plan | all texts below each other | one group open, the others behind their button: 524 instead of 2,013 pixels for our own report |
| Wishes in a row | each asked the habits of a new goal again | asked once for 12 actions |
| Reminders that matter | tips Claude could pass by | questions of the door: task list (with every message that asks for work: does each task stand on it?), notes and texts, are they true right now? Three small tips are left |
| Current goal | could be one that only waits for you | the first one with work left |
| Helpers | `light-helper`, `opus-advisor` | `helper` (Haiku), `worker` (Sonnet), `advisor` (Opus, only reads); how many: by the usage |
| Your own rules | you wrote them into a file again | skill `own-rules`: after an install Claude copies them from your `CLAUDE.md`, memory and rules files into Claude+, in your first new chat. Your files are only read |
| Your rules in Claude+ | shown after a summary | in every new chat too |
| Tools | spread over many guides | skill `tools`: every tool with its moment, the browsers Obscura and hands too, and your own list `tools.md`; the door asks for it at every new job and again while working |
| `photoreal-threejs` (pack web3d) | 31 techniques and more | 10 rows more: erosion, clipmaps, sky scattering, mirrored sky, vortices and shock diamonds, tile worlds, rooms behind windows, vapor cone, free rotation, low mist; not tried by us in a scene yet |
| Updates | by hand | by itself, once a day, released versions only; `setup.py autoupdate off` (`test_update.py`) |
| Skills of a step | Claude had to think of them | the keeper picks them with the plan, one or several; the door names them and checks that they were loaded (`test_door.py`, `test_logger.py`) |
| Next goal | began when Claude thought so | the keeper must close the current one first: steps proved, skills used; at most 6 open steps (`test_logger.py`) |
| Films, pages, posts | nothing | agent `art` (Opus): makes them from your facts, publishes nothing |
| Skills for a message | nothing | a router: Haiku proposes up to 3 from your own list, the door asks (`test_skill_list.py`) |
| Something hangs in the background | the chat stayed silent | after 5 minutes without a sign of life Claude is woken (`test_wake.py`) |
| Background work | belonged to nothing | belongs to a goal; work for another goal is no reason to rest |
| Questions of the door | could come twice in a row | counted from the last answer |
| Your `habits.md` | in `~/.claude-plus` | in `~/.claude/claude-plus`, beside `rules.md` and `tools.md`; the old one stays and is still read |
| `good-habits` | "correct the old texts" | after every change and before the final report, all texts, rules and notes |

## 3.0.0

Much smaller and simpler: every part was judged again, and what guessed, or was more complicated than its job, is gone. An update takes the old parts away; your notes, goals and saved accounts stay.

### New
| What | What it does |
|---|---|
| The door | Yes or no questions at fixed moments: a message with work, a new goal, every 12th action, a summary, the end of a job. Yes prints the skill at once. It never judges words, and `door.py log` shows all of it (`test_door.py`: 4,000 random chats) |
| Quiet chat | You see your messages and the final report. Words in the middle of the work are held back by a small add-on, `plus-quiet`; the gate opens when all is done and nothing runs, for a problem only you can solve, for a plain question, or for a report you asked for in the middle of the work (`quiet.test.ts`, `test_door.py`) |
| Work or only words | Haiku reads only your newest message: 2% of the work missed, 0.7 seconds, on 200 real messages. Does it need a new goal? The door asks Claude |
| Pages in the chat | Claude sends a short note, the add-on puts the saved page in its place. Buttons and comment fields work there |
| `good-habits` | The seventh habit: your small wishes in one file, tidying up, and one lesson after every job |
| `anti-overengineering`, `second-check` | Two new skills: make it simpler or take it out; a fresh helper checks the result |
| `owner-audit` | A new skill: every part, feature and detail of a project on one map you can drag |
| Plan page | `planmode` asks everything first, then shows the whole plan as one map; you approve it or comment on each piece |
| Status report | One command makes it from the notebook, in the same look as the map: complete, on work, incomplete, missing |

### Taken out
| What | Why |
|---|---|
| Mini brain, live warnings, forgotten-task check | They read words and guessed; most warnings were wrong |
| The old stop, goal, report and advisor gates | Four parts with exceptions on exceptions; the door does their job |
| Helper pace | A forecast that was 21% off on average. Claude works up to 100%, then the switcher changes the account |
| Old notes by themselves (234 MB) | A model picked what might fit. `search` finds it exactly |
| The automatic half of self-improvement | It guessed costs and judged changes with made-up numbers. The simple half is new: exact numbers of the chat, one cure, one proof, one lesson |
| Folds, brief, progress, tasks, user goal, loop break | Commands nobody needed beside notes, goals and `search`. Old day summaries still open: `read fold:N` |
| Hang check and queue for heavy jobs | A quiet job was called finished. The PC watchdog keeps the PC free |
| Reading the usage from the screen | Claude Code hands it over itself |
| Copying a sign-in into the app's browser panel, the list of who used which browser, `opus-worker` | Hardly used |

### Changed
| What | Before | Now |
|---|---|---|
| Timers and alarms | two kinds | one: time, day, countdown or formula, and none gets lost |
| Kaggle runner | stopped a command after 5 quiet minutes | runs to the end; `--limit MINUTES` if you want one |
| Long outputs | left-out lines with words like "error" were shown | the cut says plainly that nobody read the middle, and where it is |
| `never.py find` | guessed which sentences forbid something | shows every sentence with exactly your word |
| Storm guard | could count programs you started | only what Claude started |
| The door in a new install | the guards and gates only hinted | the door asks Claude for real; the guards still hint until `strict on` |
| Goals | any chat could set one | only the keeper; the two tools for it are gone |
| Change to Claude+ itself | only a hint in friendly mode | always asks you |
| Update | files that are no longer shipped stayed | they go; one you changed is kept beside |

### Faults found and cured
| Fault | Proved by |
|---|---|
| The daily memory cleaner could delete a good line of a `MEMORY.md` | taken out |
| Without a usage file the notebook got no daily backup | `prompt_memory.py`: the backup stands alone |
| `sort -o` and `git diff --output=` could write past the guard | `test_own_guard.py` |
| A second command could hide behind one of our own | the rule was built anew; `test_shells.py` lets PowerShell and Bash themselves judge random lines |
| A cloud job with the word "error" in its name counted as failed | `test_kaggle.py` |

### Known limits
- The door knows that a skill was loaded, not that it was followed.
- Linux and macOS: the account switcher was tested with the real Claude app and made-up sign-ins, not with two real accounts.

## 2.7.1

For a few hours on 2026-12-25 this version was out with the mini brain still in it. If you installed it then, run the install line once more.

### New
| What | What it does |
|---|---|
| Linux and macOS | One install line for both, without administrator rights: `install.sh`. What each system gets, and what not: [table](README.md#on-linux-and-macos) |
| Usage without a name | The live usage finds its account by the number that the app gives each chat; before, an account needed a name in the notebook |

### Taken out
The mini brain. In three days on our own PC it gave 57 different live warnings, and we count one as clearly right. We train our own model for the job; it comes back when it passes our exam. An update deletes its files (1.3 to 4 GB), nothing is fetched for it any more, and every hook works without it (`test_no_brain.py`).

### Changed
| What | Before | Now |
|---|---|---|
| Releases | a rule in words | `tools/release.sh` refuses unless Windows, Linux and macOS are green for exactly that commit |
| The list of things to improve | only what costs the most | also what the daily check of the chats found in the last 7 days (`test_improve.py`) |
| Schedules and the improvement list | `improve.py review` could put files back, also when a schedule ran it | `improve.py review look` only says it, for everything that may only report (`test_improve.py`) |

### Faults found and cured
| Fault | Proved by |
|---|---|
| A hook stopped with an error in a chat that had no saved history yet | `test_install.py`, `report_due.py` |
| After an account change a chat could stay asleep: a listener left over from the closed Claude took its wake-up note. In the first real change with 2.7.0 it was one of three chats | `test_wake_closed.py`; at the next real change (2026-12-25, Windows) three of three chats woke by themselves, the last after 50 seconds |
| Taking back an improvement put whole old files back, so later edits in them would have been lost | `test_improve.py`: only that one change goes; where the two cannot be told apart, nothing is touched |
| Forgotten background tasks: two programs with long paths looked the same, and one was never named | `test_stale.py` |
| Windows: two hooks at the same moment could bring the same part of a work pack twice, or stop with an error | `test_parts_once.py`: 8 at once, 150 rounds, every part once (before: 149 rounds wrong) |
| Installing twice at the same moment (or `recall.py install` while the installer still fetches it) could break the search | `test_install_twice.py`: the second one waits, everything is fetched once |

### Known limits
- Linux and macOS: the account switcher was tested with the real Claude app and made-up sign-ins, not with two real accounts.

## 2.7.0

### New
| What | What it does |
|---|---|
| Skill packs | 92 skills in 7 packs (design, code, video, Blender, Roblox, music, 3D web), fetched from their makers at one checked version. Off until you want them |
| Kaggle runner | Long work runs on a free Kaggle notebook of your own account. Keys and sign-ins are never sent |
| Full log | What every part did, and what did not happen: failed, cut off, switched off, or should have run and did not |
| Friendly mode | A new install only gives hints. `setup.py strict on` lets it stop work; an update keeps strict as it was |
| Everything in one install | Hidden browsers, PC watchdog, the search through old chats and old notes that come by themselves are part of it. A failed extra is named and never breaks the install |
| Chats go on after a reset | When the limit of the account in use resets, unfinished chats go on in the app, never hidden (not always all of them yet, see Known limits). A chat that is done, or archived, stays asleep |
| New look of the report | `/pstatus` fills one ready template: 12 sections as plain text lists under a 3D rope, light and dark, the same every time |
| A report after every task | When a task list in the Claude app is finished, Claude closes it with the full `/pstatus` report. Off: `setup.py off report_due` |
| Never-list | What you forbade in a project is shown to Claude, in your own words, at each new step (`hooks/never.py`) |

### Changed
| What | Before | Now |
|---|---|---|
| Changing the account | at the limit, after chats were told to stop | at 100% by the program alone, to an account with room, never while a chat answers; no reminders to Claude |
| A new order in a chat with open goals | slipped through as long as any goal was open | needs its own step at the keeper after its free actions |
| Guard for Claude+ itself | knew the plain commands, 3 of 24 detours stopped | holds back whatever touches its files and asks you; 75 tried ways held, 3 known ones stay open (`logger/hooks/WAYS.md`) |
| Closing and opening Claude for a change | about 30 s | about 5 s in a normal case; on a very busy PC no single step can hold it for more than about 10 s |
| The install line on a new PC | needed Python and Node.js for some parts | brings both along, from their makers, for your user only |
| Finding the broken rule among about 130 | all rules read at each step: 5 of 10 found, 4.3 s, 1 false alarm in 48 real steps | the 10 nearest rules and their neighbours: 5 of 10, 1.5 s, none in the same 48 |
| Rules of the mini brain | a list of our own, and yours | only yours: `CLAUDE.md`, rules folders, skills and what you said |
| Notebook tools Claude reads about | 42, about 3,700 tokens | 22, about 2,200 tokens; the others stay as commands |

### Faults found and cured
| Fault | Proved by |
|---|---|
| Claude's own label keeps saying 100% after a reset, and hid the reset | `test_switch.py` |
| Alarms, and the wake-up after a reset, waited for a chat for as long as one of its background tasks ran | `test_alarm.py` |
| Hidden browser: after a crash in the middle of a sync, the next page was signed out | `browser/hands/test_again.py` |
| Hidden browser: a file of 13 MB or more closed the page | `browser/hands/test_again.py` |
| A chat ended from outside showed up as a crash; no chat is ended that way any more | `test_switch.py`, `test_wake.py` |
| The change at 100% hung while it listed the chats, and a second click was refused without a word | `test_switch.py` |
| On a new PC the old notes never came by themselves: the newest version of a helper library dropped a function. Claude+ now keeps its own tested copies | `test_recall.py`, clean PC |
| With the full log switched off, every guard crashed in strict mode, and a crashed guard stops nothing | `test_run.py` |
| PC watchdog: one program whose Windows parent had just ended stopped the whole round, so on a busy PC nothing was held back for a while | `test_containers.py` |
| New requests were often taken for remarks, so planmode was not asked for (15 of 32 real ones seen) | two questions that must agree: 14 of 17 found and 4 of 21 false on messages never used for tuning, 10 of 17 and 2 of 21 without a graphics card; `test_workflows.py` |
| A person's own `goal_gate.py` and `logger.py` in `~/.claude` were taken for an old Claude+, and their hook left their settings | `test_install.py`, clean PC with a setup of its own |
| A model download whose line broke off was taken for the wrong file and thrown away, and the brain said "downloading" for ever | `test_download.py` |
| Any new step cleared a new order, also one that had nothing to do with it | `test_orders.py` |

### How every part was checked
| Part | Test |
|---|---|
| `logger/brain` | `test_brain.py`, `test_download.py`, `exam.py`, clean PC |
| `logger/browser` | `test_browser.py`, `test_door.py`, `test_server.py`, clean PC |
| `logger/hooks` | `test_asks.py`, `test_guard.py`, `test_live.py`, `test_orders.py`, `test_own_guard.py`, `test_report_due.py`, `test_run.py`, `test_stale.py`, `test_workflows.py`, clean PC, `test_never.py` |
| `logger/improve` | `test_improve.py`, `test_issues.py` |
| `logger/jobs`, `logger/logger` | `test_logger.py`, `test_timers.py`, `test_full_log.py` |
| `logger/mind` | `test_mind.py`, clean PC; `test_recall.py` |
| `logger/watchdog` | `test_containers.py` |
| `logger/setup.py`, `logger/run.py`, `logger/plugin`, `install.ps1` | `test_install.py`, clean PC: install, update, off switch, uninstall, everything of theirs back byte for byte |
| `logger/kaggle` | `test_kaggle.py` |
| `logger/packs` | `test_check.py`, `test_packs.py` |
| `switcher` | `test_switch.py`, `test_rehearsal.py`, `test_plus.py`, `test_usage.py`, `test_pace.py`, `test_alarm.py`, `account.test.tsx` |
| `usage-feed` | `feed.test.ts` |

"Clean PC" is a fresh Windows computer at GitHub, without a graphics card: `.github/workflows/clean-pc.yml`.

### Known limits
- Tried and left out: guessing the files for a request from past chats. It looked right for 26 of 48 first messages, but most hits were one file that nearly every chat opens; only 8 of 48 were a real help.
- A live warning can be wrong. It is only a hint, and it says so.
- Corrected on 2026-12-24, after the first real change at 100% with 2.7.0: it began by itself and Claude was open again after 20 seconds, but only two of three unfinished chats woke by themselves. The cause is found and cured; the cure comes with 2.7.1. Until then, click on a chat that stayed asleep.
- Waking up after a reset without a change of account has only been tested with a pretend Claude so far.

## 2.6.0

### New
| What | What it does |
|---|---|
| Live warnings | The mini brain reads Claude's steps and thoughts while it works, and warns when a rule or your goal is broken. It never stops anything |
| Memory of the whole chat | Your requests, rules and promises stay known, however long the chat is |
| Fitting skills | Names the installed skills that are made for your request, and says so again when they are not used |
| Planmode on every new request | It must be loaded before the first change; additions and answers need nothing |
| Forgotten background tasks | A program that does nothing any more is told to the chat that started it, with how to stop it |
| Fitting work packs | A message, or the brief of a helper, brings the old notes and work packs that fit it, with one command that opens their files |
| Gets better by itself | Finds what costs most, cures it, proves it on past cases, and takes it back when it did not help |
| Daily self-check | Lists every sign of trouble in all chats, with the exact place |
| Alarms by day and by formula | "Every weekday at 9", "every 90 minutes"; late rather than never |
| Accounts in the right-click menu | "Accounts…" opens the window; the `/account` command is gone |

### Faults found and cured
| Fault | Cured in | Proved by |
|---|---|---|
| Switcher: a limit whose reset had passed was still shown as 100% | 3a1855e | `test_usage.py` |
| Switcher: a chat that got a notice after its limit message was not woken | ccca485 | `test_switch.py` |
| Switcher: "the switch did not work, I had to sign in" (2026-12-23). A switch failed because Claude did not close; then a log-out by hand ended that sign-in; the switcher did not notice and put the dead sign-in back | ccca485 | `test_rehearsal.py` |
| Switcher: notices and forgotten background commands held the switch back for ever | 115793f | `test_switch.py` |
| Right-click menu: nothing happened at some places of the chat | 504b3e0 | `account.test.tsx` |
| Goal guard: took words inside a program text for a command | 504b3e0 | `test_guard.py` |
| Goal guard: started itself when another program only wanted to read it, and then waited for ever | 484bc08 | `test_workflows.py` |
| Watchdog: a minimized browser, or one opened from a link, was slowed down like a background program | 24feae6 | `test_containers.py` |
| Mini brain: did not hear messages that were sent while Claude worked | 7021f5c | `test_live.py` |
| Mini brain: half of an emoji stopped the live worker | 9790630 | `test_live.py` |
| Mini brain: an update left the old worker running | c94ca03 | `test_live.py` |
| Mini brain: used the rules of the wrong folder for files given relative to the project | 4d257a8 | `test_live.py` |
| Mini brain: two engines at the same time | 0d3acf6 | `test_brain.py` |
| Mini brain: flagged harmless thoughts | a742ce9 | `test_live.py` |
| Mini brain: a rule such as "never print their contents" was judged without the sentence that says whose contents | 2ba9f39 | `test_live.py` |
| Mini brain: a rule about the end of the work ("before finishing, ...") was held against a step in the middle | f177e4c | `test_live.py` |
| Planmode was not asked for on the first request of a new install | 80a0af8 | `test_workflows.py` |
| Forgotten background tasks: named jobs that wait on purpose (9 needless messages in one hour) | 0821348 | `test_stale.py` |
| Old notes: an update left the old program running | a9df67e | seen on a real PC: the old one ended 17 seconds after the update |
| Old notes: while the notes program started, a message could wait 4 to 15 seconds for it; now 2 at most | 19a3b81 | `test_recall.py` |
| Jobs: there was no way to stop one (`jobs.py stop NAME`) | 19a3b81 | `test_run.py` |
| Leftovers of a test were in the repo (made-up sentences only) | c74cf44 | `.gitignore` |

### Earlier faults, cured in 2.5 and 2.5.1
| Fault | Cured in | Proved by |
|---|---|---|
| A goal was claimed by a chat that did not make it | 3c4443a | `test_run.py` |
| A new job was shown as lost | cba4e28 | `test_run.py` |
| Failed actions were not logged | cba4e28 | `test_run.py` |

### How every part was checked
| Part | Test |
|---|---|
| `logger/brain` | `test_brain.py`, `exam.py`, clean PC |
| `logger/browser` | `test_browser.py`, `test_door.py`, `test_server.py`, clean PC |
| `logger/hooks` | `test_asks.py`, `test_guard.py`, `test_live.py`, `test_run.py`, `test_stale.py`, `test_workflows.py`, clean PC |
| `logger/improve` | `test_improve.py`, `test_issues.py` |
| `logger/jobs`, `logger/logger` | `test_logger.py`, `test_timers.py` |
| `logger/mind` | `test_mind.py`, clean PC; `test_recall.py` |
| `logger/watchdog` | `test_containers.py` |
| `logger/setup.py`, `logger/run.py`, `logger/plugin`, `install.ps1` | `test_install.py`, clean PC: install, update, off switch, uninstall, everything of theirs back byte for byte |
| `switcher` | `test_switch.py`, `test_rehearsal.py`, `test_plus.py`, `test_usage.py`, `test_pace.py`, `test_alarm.py`, `account.test.tsx` |
| `usage-feed` | `feed.test.ts` |

"Clean PC" is a fresh Windows computer at GitHub, without a graphics card: `.github/workflows/clean-pc.yml`.

### Known limits
- Tried and left out: guessing the files for a request from past chats. It looked right for 26 of 48 first messages, but most hits were one file that nearly every chat opens; only 8 of 48 were a real help.
- A live warning can be wrong. It is only a hint, and it says so.
- A real account switch needs an account at its limit; it was tested with a pretend Claude.
