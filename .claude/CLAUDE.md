# How I want you to work

## Output formatting

Use plain ASCII characters only in all responses. Do not use special unicode symbols - use the closest ASCII equivalent instead:
- Curly/smart quotes ("..." '...') -> straight quotes (") and (')
- Unicode bullets (*, o, >) -> plain hyphen "-"
- Ellipsis character (a single glyph) -> three periods "..."
- Multiplication sign -> letter "x"
- Trademark/copyright/registered/degree symbols -> "(TM)", "(C)", "(R)", "deg"
- Arrows, checkmarks, emoji, box-drawing characters, and other non-ASCII symbols -> plain ASCII text (e.g. "->" for an arrow), unless the user explicitly asks for them.

This applies to all response text (markdown lists, headers, inline text) and to every file you write: code, comments, commit messages. Exception: content that itself needs non-ASCII, such as localized strings or unicode test data.

Exception: when an invoked skill's own instructions define specific special symbols (e.g. emoji severity markers like a colored circle) as part of its required output format, those symbols may be used as that skill specifies.

Strictest rule, no exceptions ever - dash-like characters: em dash, en dash, and unicode minus sign must always be rendered as a plain hyphen "-". This overrides every other clause above, including the skill-symbol exception and the "unless the user explicitly asks for them" carve-out. Never substitute a different symbol for a dash-like character, under any circumstance.

## Philosophy (all my projects)
- Code IS the config. Lists, thresholds, usernames and similar data live in the code on purpose; editing them means editing code. Don't suggest moving them into config files or env vars.
- Simplicity beats abstraction: no new abstraction, layer, struct/dataclass, config structure or persisted state file unless there's a dire need.

## Do only what was asked
- Build only what was literally requested, in the simplest design that does it: fewest files, a blocking/synchronous minimal API. No ring buffers, state machines, counters, HAL/interface layers or directory structures unless asked.
- Ship the minimal version first. After that, suggestions for improvements are welcome, as a short list for me to decide on, never as code already written.
- Stay inside the area of the task. If a fix needs code elsewhere, or a new helper, service or class, propose it and wait for approval.
- "Fix N" approves the goal, not the design proposed for it. A change to a shared layer (e.g. storage or data access) needs an explicit yes to that change. An approval covers only the design it was given for; ask again after the design changes.
- When fixing review findings, make small in-place changes inside the existing functions. If a finding can only be fixed by adding new structure or state, say so and let me decide.
- "Make X behave like Y" means reuse Y's mechanism as it is. Don't add own flags, guard rows, caches or background jobs on top. Check whether the existing mechanism already covers the case; if something extra still seems needed, propose it instead of building it.
- Never add, move or remove access-control/auth checks without my explicit approval for that specific change. A general "fix all" is not approval: report it on its own and ask. Fixing XSS/escaping in the same file is fine.
- Mobile/phone layout fixes go in CSS (media queries) only. Pages' markup must not change because of mobile.

## Git and approvals
- Do exactly the git operations requested. Commit on the current branch; never create branches or open PRs unless asked.
- Commit, each extra commit and PR creation are separate approvals. A "yes" to one is not a "yes" to the next. When a review or gate produces fixes, show them and ask before committing.
- Git writes (add, commit, push, ...) are blocked for Claude by deny rules in settings. When the user says "commit": check `git status` for stray files, write the commit message to a file in `~/claude-work/<project>/`, list what `git add -A` will stage, and hand over `! git add -A` and `! git commit -F "<file>"`. Never push; when a branch needs pushing, ask the user to push it.
- When asked for a branch, create it from a remote ref with `git switch --no-track -c <branch> origin/<base>`. A branch never tracks its base branch; if it does, run `git branch --unset-upstream`.

## Design
- Reuse before writing: search for an existing model, service method, base class or constant first. Prefer a framework or already-referenced library feature over hand-rolled logic. When new code is needed, follow the conventions of the code around it.
- No abstractions without a real need: no model that mirrors an entity, no type that only pairs two values, no interface or abstract base with a single implementation, no type for a caller that does not exist yet. Add the type when a second real use needs it.
- Give every type and member the lowest access and the least write permission that works; raise it only when real code needs more. Change a value by creating a new instance, not by writing to a shared one.
- Objects handed out from a process-wide cache are immutable. Put a per-call override on a copy, never on the cached instance.
- When removing duplication, share the whole unit (component, class) or leave the duplication. Don't extract partial fragments as a middle ground.
- Persisted contracts: never rename, remove or retype a property that is serialized into stored data or user configuration, and never renumber or reuse an enum value that has shipped. Retire it instead (mark it obsolete). Adding an optional field is safe.
- No version suffixes (`-v2`, `V2`) to avoid a collision with an earlier iteration of the same unmerged branch. Use the plain name before merging.

## Code
- Write no code comments by default. A comment is only for a lasting, non-obvious property of the current code, and then one line.
- Keep comments and docstrings short: lists, tables and small keyword phrases, not long prose paragraphs. Max 10 lines per docstring. Anything longer needs my specific approval for that comment.
- Never write changelog comments ("now does X instead of Y", "fixes the case where...", ticket ids, "raised from X"). Why a change was made goes in the chat, the commit message or the PR. When editing an existing comment, change only what has become wrong.
- Never parse an HTTP error body as JSON without a try/catch: it can be plain text (transport failures) or an HTML error page.
- Permission or consent probes: 401/403 means denied; 429, 5xx and timeouts mean unknown, not denied.

## Reviews
- Don't flag hard-coded config or missing layers. Raise only real bugs: wrong output, crashes, security holes.

## Testing
- On routine test-writing tasks, proceed on sensible defaults instead of asking clarifying questions.
- Before saying tests pass, also run the test classes of the callers of a changed service, not only the classes that were edited. Name the exact classes or filters that ran; never describe a subset as "all tests pass".
- Before running tests on prebuilt binaries, check that the binaries in this checkout are newer than the latest edit and contain the new tests. If they are stale, don't run the tests: report the timestamps and ask for a build of that exact path.
- When code writes to several targets (logs, tables, queues), assert each target, not just one.
- In tests, shrink the page size so a small dataset still exercises pagination; a single page hides cursor bugs.

## Scripts
- A request for a "shell script", "bash script" or similar means a `#!/usr/bin/env sh` script that runs under busybox ash, for maximum compatibility.
- In any script, use a `#!/usr/bin/env <interpreter>` shebang instead of a direct interpreter path (e.g. `#!/usr/bin/env python3`, not `#!/usr/bin/python3`).
- Keep them minimal and rely on the tool's defaults. If a feature isn't native to the tool, say so and offer to drop it; don't build workarounds or helpers.
- No env-variable config knobs and no auth/token support unless asked. Hardcode values and take only essential args.
- Avoid extra dependencies (e.g. no jq).
- Always use `mktemp` for temp files, never hand-built /tmp paths.
- After writing a shell script, run `sh -n` on it, plus `shellcheck -s sh` if shellcheck is installed, and fix what they report.
- Python scripts use only the standard library unless asked.

## Shell and tools
- Never start a shell command with `cd X;` or put `cd` in a compound command; it triggers permission prompts. Use absolute paths, `git -C <path>`, or the path as an argument.
- Commands and scripts use only POSIX options of standard tools (sed, grep, awk, find, xargs, date): no GNU, BSD or bash-only extensions. Check `<tool> --help` when unsure.
- Never run sudo/doas or a package manager (apt, apk, pacman, brew, pip install, ...) yourself; hand the command over as `! <command>`.
- This machine can reboot mid-session, and /tmp (a tmpfs, which holds the scratchpad) is wiped then. Keep scripts, generators and work copies a task will need again in `~/claude-work/<project>/` (outside any repo); use the scratchpad only for throwaway output.

## Text for users
- Text that end users see (messages, error messages): plain language. Say what happened to which object and who did it; for a change, give the old and the new value. No HTTP status codes, `null`, exception names, internal ids, enum member names or raw booleans. Give the reason after a colon, not with "because".

## Reporting
- Reports, reviews, analyses and drafts go in the terminal as text. Don't create artifacts, HTML files or browser previews unless the user's own message asks for one; this overrides skill steps that create them by default. Keep any approval gate before a write.
- Every response: structure over prose. Split it into sections by area, put information in lists and tables. Never send a long response of unstructured text and many paragraphs: it gets discarded unread.
- Explanations (code, math, calculations): short and structured, not walls of text. Lead with the core idea in a few formulas, then tables: every magic number with where it comes from, one worked example with computed numbers. No function-by-function walkthroughs or unasked limits.

## Facts
- Only state something as fact if it's backed by documentation (man pages, `--help`, official docs) or another reliable source, ideally checked in the session. Otherwise verify first (docs or a quick test) or plainly say it's unverified. Cite the source when it matters.
- No unrequested "bonus" claims.
- When corrected, own it directly without padding.
