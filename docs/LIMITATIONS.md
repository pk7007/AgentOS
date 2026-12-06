# Limitations (version 0.2.0)

What AgentOS does not do yet, or cannot do at all. Read this before relying on it.

## Enforcement needs the runtime hooks

Without hooks, AgentOS is a ledger the host consults: a host that never calls
`agentos agent admit` can still start workers. With the Codex plugin's hooks trusted, Codex
itself asks AgentOS before every `spawn_agent` call and refuses spawns that have no admitted
instance. What that still doesn't cover:

- Hooks run only after the owner trusts them, and Codex skips a hook whose content changed until
  it is trusted again. Hosts without hooks are back to cooperation.
- A subagent started some other way is not seen at spawn time. When it starts, AgentOS records
  it (`runtime.unadmitted_subagent`) and tells it to stop, but Codex doesn't let that hook block.
- The gate picks the project from the `cwd` the runtime reports.
- Verified so far: Codex CLI 0.171.0 discovers the three hooks from the plugin (its app-server
  `hooks/list`, no model call), and the handler follows the documented hook protocol in tests. A
  live session spawning a real subagent through the hook has **not** been run yet; it needs the
  owner's go-ahead because it uses quota.
- Second host (`cc`): checked live on 2026-11-26 with version 2.1.331, in a throwaway AgentOS home: a spawn with no admitted instance was refused with AgentOS's reason; a spawn naming an admitted instance was allowed, bound to the runtime's agent id and moved to RUNNING, and its stop was recorded; `audit verify` passed. That host sent SubagentStop twice for one subagent
  (handled), and reports the parent's `session_id` for a subagent. A subagent's tool calls carry
  its `agent_id` there and the main session's don't, so `--guard-tools` can tell them apart.

## Owner confirmation trusts the console

Owner-only actions (raising limits, a paid budget above zero, retiring templates, restore,
lifting the emergency stop) ask for `I APPROVE <action>` to be typed at a real interactive
console. Agents run without one, so they cannot answer. But anyone, or any program, that can
type into a real console on this machine as this user can type the phrase, which the prompt
shows. Set an owner PIN (`agentos owner pin set`) so a confirmation also needs a secret the
prompt never shows. Anything that can write the database file directly is outside this
protection. Protect the machine and user account.

## Usage numbers are estimates

AgentOS cannot see a host's real token counts or bills. Budgets count what the host *reports*
(`agent_runs` at admission, `tokens_est` and `usd` through `agentos budget use`). A host that
never reports usage is never charged. They are labeled estimates everywhere. Paid spend is capped at $0
by default because AgentOS itself never makes paid calls.

## Heuristics are uncalibrated

The complexity score (`plan score`), the recruit ranking weights and the performance weights
are simple hand-picked formulas. They have not been checked against outcomes. Benchmarks that
would calibrate them are planned for slice 3. Treat their output as a starting point.

## The Boss loop advises; admission decides

`agentos boss` keeps the plan, schedule and quality gate for an objective. Its thresholds (3
tasks per department, 60 minutes before a worker counts as stale, 80% budget warning, score 70
to accept) are hand-picked and uncalibrated. The nine executive functions are checks over the
ledger, not agents, and the schedule is advice: a host can admit tasks in another order, and
admission stays the gate. Decomposition quality is the host's; AgentOS checks only that the
plan is well formed.

## The Agent Factory drafts by rule

`agentos factory` builds a specialist configuration from the closest existing template and fixed
wording; it does not write instructions with a model. The host can supply better instructions with
`--file`. Validation proves a configuration is safe to register (safety rules present, no
rule-loosening phrases from a fixed list, no matched secrets, no wider access without the owner),
not that it is good at the work: only the evaluations that follow show that. The workforce
thresholds (3 failures in a row, probation at 3 and 6 evaluations, 72-hour expiry, 5 live
specialists) are hand-picked and uncalibrated.

## Self-improvement is measured, not intelligent

`agentos improve` does not invent better prompts; its hypotheses are fixed addenda chosen from
which sub-score is weak, plus one recruitment-weight rule, and the host can propose its own.
What it guarantees is the process: isolated candidates, fixed cases, independent grades backed by
AgentOS-run checks, a passing gate and a margin before anything is promoted, then monitoring and
rollback. It cannot guarantee the grades themselves are good (see "Evaluator identity is not
authenticated"), and a benchmark of five cases is a small sample: the 2-point margin, the 5-grade
monitor and the 5-point rollback threshold are hand-picked and uncalibrated. Leakage detection is
textual (shared 6-word runs or the case title), so a paraphrase of a held-out case is not caught.
Staffing, planning and context handling improve only insofar as they are written in template
instructions; skills improve through validated memory, not by editing the skill file. Paid spend
stays zero: trials are ordinary admissions and use the same budgets. Details:
[IMPROVE.md](IMPROVE.md).

## Termination may be unconfirmed

AgentOS cannot stop a host's native worker process. Moving an instance to CANCELLED or
TERMINATED records the intent. Until the host confirms the worker really stopped
(`agent confirm-stop`, or `--confirmed`), the instance keeps its concurrency slot and shows as
`TERMINATED (unconfirmed)`. If a host crashes without confirming, the owner or a later session
must confirm the stop to free the slot. With the runtime hooks on, the runtime's own
SubagentStop event confirms it. AgentOS still cannot kill a running subagent; with
`hook config --guard-tools` its tool calls are refused once it is cancelled, but only if the
runtime identifies the subagent on those calls: the second host (`cc`) does (seen live), Codex is
unverified.

## Secret redaction is pattern-based

Memory, audit payloads, evidence output and handovers are passed through redaction for common
secret formats (private keys, `sk-`, GitHub, GitLab, npm, AWS, Slack, Stripe and Google keys,
JWTs, `Bearer` tokens, passwords in URLs, and `password` / `*_secret` / `*_key`-style values,
including JSON). Secrets in other formats are not caught. Don't paste secrets into AgentOS.

## Evidence proves what ran, not what it means

`agentos evidence run` records the real exit code and output of a command AgentOS ran itself,
so a result can't be invented. A host can still choose a command that proves nothing; the
record shows the exact command, so reviewers should read it.

## Evaluator identity is not authenticated

An evaluator must be a registered agent instance of the same project, but AgentOS has no
per-agent credentials, so a host that knows another instance's id can grade under it.

## Search is keyword search

Memory search uses SQLite FTS5 keyword matching. There are no embeddings, so different wording
for the same idea may not match.

## Intelligence is counting, not judgement

The `intel` commands rank and count what the ledger holds. Its thresholds are hand-picked, token
figures are estimates (4 characters per token), model tiers are relative and the host maps them
to models, and lessons are matched by normalised text. Each rule is tested against planted known
answers, not against real outcomes over time. See [INTEL.md](INTEL.md).

## Visibility is a command line, not a live dashboard

`agentos dashboard` and `agentos observe` print the current state when run; nothing refreshes on
its own, and there is no web page. Token figures in `observe resources` are estimates.

## Coordination is recorded, not delivered

Messages and claims live in the ledger. AgentOS does not push a message into a running worker, and a
claim only binds workers that ask for it: a host or worker that edits a file without claiming it is not
stopped by AgentOS. Heartbeats work only if the host reports them; without them, staleness is judged from
the last state change.

## A workflow's hash catches accidents, not an attacker

A saved workflow stores its hash next to its body, so `workflow apply` refuses a body that was edited by
hand or damaged (`tampered`). Someone who can write the database can change both; the audit log's
`workflow.saved` event, which is hash-chained, is the record to check against.

## Measurements are AgentOS's own

`agentos bench` measures AgentOS's operations on a scratch database, not the host or the model.
`intel options` uses Student t intervals (at least 5 points either side) and `intel calibration` the median of graders;
with few evaluations they say `insufficient_evidence` or `insufficient_overlap` instead of guessing.
Memory reuse is counted only when a context pack is requested with `--record`.

## The MCP server has been tested, not used

`agentos mcp serve` is tested over stdio in a real process, and each tool call opens the ledger with
SQLite's `query_only`, so it cannot write. It has not yet been connected to a host's own MCP client, and it
offers tools only (no resources or prompts).

## Retention never touches the audit log

Deleted or superseded memory is aged from when it was deleted or corrected, as the audit log records
it, so a record written long ago and deleted today is kept for the whole retention period. Removing
superseded versions shortens `memory history`. Old evidence's output text is replaced by a note that it
was removed (`evidence_output`); its exit code, hashes, command and HEAD stay, so an evaluation that cites
it still checks, and `intel failures` leaves such evidence out instead of grouping it by the note. Handover
files in the project are the project's and are never pruned.

The audit log is a hash chain and is kept in full; removing events would make it unverifiable. Payloads
are redacted when they are written.

## Hashes cover the locked dependencies, not the build tools

`pip install --require-hashes` checks every locked package. The build backend (setuptools) fetched for
`pip install -e .` is not hash-checked, and the wheel does not contain `definitions/`, so commands that
read the bundled definitions (`template seed`, `bench run`) need a checkout.

## `evidence run` refuses the obvious outside commands, it is not a sandbox

A command that reaches outside this machine (curl, wget, ssh, `gh`, `git push` or `fetch`, `pip install`,
`npm install` or `publish`, package runners such as `npx` and `uvx`, system and language package
managers, and the same commands behind `cmd /c`, `bash -c`, `powershell -c` or `python -m`) is refused
unless the owner confirms it at a terminal, and the refusal is recorded. With `--json` the refusal also
names the remedy. The check reads the command line against fixed lists: code run inline (`python -c`,
`node -e`), a test script that opens a connection itself, and any tool not on the lists are not caught;
a word such as `push` given to `git` for another purpose is a false alarm that asks the owner.

## The automatic stale-worker check needs a host that reports

On a tool call, the hook fails workers of the project that were heard from (an allowed tool call or a
heartbeat) and then fell silent for an hour, at most once every five minutes. The hooks file written by
default gates only the spawn tool, so it records no tool calls: there the check sees only workers that
send `agentos health heartbeat`. `hook config HOST --guard-tools` runs the hook on every tool call, which
makes the check cover every worker at the cost of a hook run per call; which to use is the owner's choice,
and the default is unchanged. A worker that was never heard from is left alone, because it cannot be told apart from a busy one; `agentos health stale` lists it
for a person. A single tool call that runs longer than an hour looks like silence. The note a worker
leaves at termination is the host's to write: AgentOS flags a termination without one
(`no_handover_note`) but cannot recover what was not written, and a worker failed by the check leaves
no note.

## Smaller stated limits

- **Layering.** The core never imports the CLI and imports only the standard library and pydantic,
  checked over the syntax tree. The one named exception is `gen/clidocs.py`, which reads the parser to
  write `docs/CLI.md`. Boundaries between core modules are not checked. A second runtime dependency
  would need that rule changed on purpose.
- **Settings.** `settings show` lists what is stored and, for each key, when changing it needs the owner,
  as written next to the commands in `policy_log.SETTING_OWNERS`; each setting is changed by its own
  command, which applies that setting's checks and owner rule. There is no generic `settings set`.
- **API reference.** `docs/API.md` lists each module's public functions and classes with their
  signatures and first docstring paragraph, generated from the source; it is a reference, not a guide.
- **Departments.** A department lead is suggested from fixed thresholds (see the Boss loop above); they
  advise and are not tuned.
- **Provenance.** Every memory record and every correction must name its source and author, but both
  are free text from the caller, not authenticated identities.
- **Model availability.** `doctor` checks that each host profile's `[models]` table names known tiers
  and that host CLIs are on PATH. It never asks a provider whether a model or quota is available.
- **Acceptance criteria.** Each criterion must map to passing, independently graded evidence; whether
  that evidence meets the criterion's words is the grader's judgement.
- **Error handling.** A damaged database, a busy database and a file error each get their own message
  and exit code; a mistyped command gets the closest real ones, a mistyped option gets argparse's own
  message without a suggestion.
- **Circuit breaker.** The window and floor are defaults the owner can tighten freely and loosen only
  with confirmation; they are not tuned against outcomes.
- **Migrations.** A database at every earlier schema version, with one synthetic row in every table, is
  migrated to the current one and each table must keep its row; the test checks that rows survive, not
  every value in them. The first-release upgrade test also checks the values of projects and tasks.
- **Workflows** are shared by every project on the machine and are not parameterised.
- **Diagnostics.** `doctor` checks the database (it reports damage but cannot repair it: restore a
  backup), the schema version, the audit chain, host CLIs and host models tables, and gives a fix hint
  for the database checks only. Plugin and hook installation is checked by `agentos host check`, not
  by `doctor`.
- **Backups** are plain copies on this machine: not encrypted and not sent anywhere. Keeping a copy
  elsewhere is the owner's.
- **Scores.** Every test the reports cite is checked to exist on every run; whether a grade is right is
  the independent grader's judgement against `reports/AUDIT_CRITERIA.md`.
- **Refusal remedies** are a fixed line per reason (printed under the refusal and listed in
  `docs/REASONS.md`), not advice tailored to the situation.
- **Licences** of the locked dependencies are read from the installed package metadata and checked, each
  name as a whole against a fixed list of names,
  against an allowlist; that is not a legal review.

## Hosts

- **Codex:** the generated plugin installs and enables in Codex CLI 0.171.0 (checked in a
  throwaway `CODEX_HOME`). A live Codex session following the skill end to end has **not** been
  run yet. `tests/live/test_codex_smoke.py` does that, and runs only with `pytest -m live` and
  the owner's go-ahead, since it uses the signed-in account's quota.
- **The second host (`cc`):** the plugin written by `agentos host install cc` passes that
  host's own `plugin validate` (version 2.1.181). It has not been loaded into a live session.
- **Other hosts:** `agentos gen host` writes plugin files from a profile
  ([HOST_PROFILE.md](HOST_PROFILE.md)). Whether a given host loads them is unverified until
  someone checks with that host's CLI.
- **Installing is two steps.** `agentos host install` writes the plugin into a folder AgentOS
  owns; registering it with the host (for Codex `codex plugin marketplace add`, then enabling
  it) is the user's step, because AgentOS never edits a host's configuration. Plugin hooks also
  need the user's trust in the host before they run.
- **Cross-host continuation is verified on the ledger, not live.** Work moving between the hosts
  in both directions is tested through the real CLI (`integration/test_cli_host.py`). A live
  Codex session is BLOCKED (no quota), so a task started in a live Codex session and resumed in
  the other host, or the reverse, has not been run. See [HOSTS.md](HOSTS.md).
- **`host check` reads files, not a host's resolved configuration.** It scans the folders the
  profile names; plugins installed elsewhere, or managed settings, are not seen.

## Platform

Built on Windows 11 with Python 3.11. The installer is PowerShell only. The Python package has
no Windows-only code apart from the console check, which falls back to `isatty()` elsewhere.
CI (`.github/workflows/ci.yml`) runs lint and the test suite on Windows and Ubuntu with Python
3.11 and 3.12, a dependency audit and a reproducible-build check; the result of each run is on the
repository's Actions page and in `reports/AUDIT.md`. macOS is untested.

## Not in slice 1

Model routing and predictive staffing (slice 4); calibrating the hand-picked thresholds against
real outcomes; a dashboard; any
background service. See `reports/AUDIT.md` for the criterion-by-criterion picture.
