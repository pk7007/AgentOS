# V4.0 Phase 9: criterion-by-criterion scores

Every one of the 213 criteria from the 41 original V4.0 audit domains, scored 0 to 10 against the rubric in
[AUDIT_CRITERIA.md](AUDIT_CRITERIA.md), which was written before any grading. Six columns:

- **Baseline**: before the Phase 9 fixes ([PHASE9_BASELINE.md](PHASE9_BASELINE.md)).
- **Re-grade 1** to **Re-grade 5**: after each round of fixes.

Each grade was given by a separate, independent grader that did not write the code, could not edit the
repository, verified each claimed fix in the code and tests, and ran the full suite itself. Scores are never
averaged. A BLOCKED row is not a pass.

**Result: 59 of 213 criteria are at 9 or above** (39 at the baseline, 56 at re-grade 4). 154 are below 9:

- 112 could be fixed in code, tests or docs (each with its concrete gap below).
- 30 are blocked by an external limit: there is no live Codex session (no model quota), and hosts expose
  no stop API and no token, cost or usage data. Each BLOCKED row names its limit.
- 12 measure the host model's own reasoning, which AgentOS records but does not do.

The goal of 9 or more on every criterion was **not reached**. The rubric gives 9 only to complete work with
a refusal test and a stated limit, so the BLOCKED rows cannot reach it without a live host session, and many
rows at 8 need more negative tests or capabilities AgentOS does not have.

## What the fifth grader saw

The grader's first full run had 999 passed and 2 failed: the installer tests, because pip 22.3 in hash mode
refused `coverage[toml]`, which pytest-cov asks for, once coverage 7.18.0 was published. The lock was fixed
to pin `coverage[toml]` during the round (H8 below). The second run, the one scored: 1001 passed, 3
deselected (the live tests), 96.22% branch coverage, the 90% gate met; lint clean. Probes in fresh AgentOS
homes followed doctor's migration advice step by step, ran doctor on a newer schema, ran retention followed
by `intel failures`, read `settings show` with a hand-written value, and searched seven commands' output for
the owner PIN's hash. Not run: live host sessions (no Codex quota), CI on these uncommitted changes, a wheel
build, a real MCP client.

## After re-grade 5

The fifth grader found seven new defects (H1 to H7 below; H8 was fixed and verified in the round). They were
fixed after it ran, with tests, but **they have not been re-graded**, so the scores below do not count them:

| Defect | Fix | Test |
| --- | --- | --- |
| H1 doctor advised `backup` before `init`, but `backup` migrated first | `agentos backup` copies the database as it is, without migrating; the test follows the advice and checks that the backup and the live database still have the old schema before `init` | `unit/test_upkeep.py::test_doctor_reports_a_database_that_still_needs_a_migration` |
| H2 doctor called a newer schema VERIFIED | a schema newer than this AgentOS fails the check with exit 5, as every other command does | `unit/test_upkeep.py::test_doctor_refuses_a_database_newer_than_this_agentos` |
| H3 emptied evidence output grouped unrelated failures into one pattern | retention leaves a removal note instead of an empty text, and failure patterns leave such evidence out | `unit/test_upkeep.py::test_removed_evidence_output_does_not_become_a_failure_pattern` |
| H4 `settings show` ended in a traceback on a non-JSON value | the value is shown as stored, with a problem note | `unit/test_upkeep.py::test_settings_show_lists_each_setting_with_its_command_and_hides_the_pin` |
| H5 `protected` did not mean "needs the owner" | the column is replaced by `owner_needed`, which states the rule each command enforces, and a test checks the commands agree | `unit/test_upkeep.py::test_the_owner_rule_settings_show_states_is_the_one_the_commands_enforce` |
| H6 the skill history could be rewritten with the skill | the history must agree with every earlier commit's history (CI fetches the full history) | `unit/test_upkeep.py::test_no_released_version_was_ever_given_another_skill`, `::test_the_rewrite_check_catches_a_planted_rewrite` |
| H7 licence names matched by substring | each name must match an allowed name as a whole; the grader's four names are planted cases | `unit/test_release_hygiene.py::test_the_licence_rule_refuses_copyleft_proprietary_and_unknown_licences` |
| H8 residual: nothing checked that extras asked for inside the lock are pinned | a test reads each locked package's requirements and fails on an extra the lock does not name | `unit/test_release_hygiene.py::test_extras_asked_for_inside_the_lock_are_pinned`, `::test_the_extras_check_catches_a_planted_unpinned_extra` |

The stale text the grader found is corrected: the Migrations limit in `docs/LIMITATIONS.md`, the
`settings show` line in `README.md`, and the Diagnostics and Skill versioning rows in `reports/AUDIT.md`.

## 2. Scores

The Baseline to Re-grade 4 columns are copied from `reports/PHASE9_SCORES.md` section 2. For an unchanged
row, the note repeats the re-grade 4 reason, or gives a short update where round 5 touched the row.

| Domain | Criterion | Baseline | Re-grade 1 | Re-grade 2 | Re-grade 3 | Re-grade 4 | Re-grade 5 | Re-grade 5 note (changed rows: why; other rows: reason if below 9 or BLOCKED) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | Modularity | 6 | 6 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; the core-never-imports-the-CLI boundary is enforced and the scanner is shown catching a planted `agentos.cli` import; boundaries between core modules are still not checked |
| A | Extensibility | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no third-party plugin API |
| A | Separation of concerns | 4 | 4 | 8 | 8 | 9 | 9 | unchanged |
| A | Dependency boundaries | 4 | 4 | 8 | 8 | 9 | 9 | unchanged |
| A | Architectural simplicity | 4 | 4 | 7 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; every test now fails on an in-process connection (autouse fixture, refusal tested); subprocesses (`evidence run`, the installer) are not covered and 'no background process' is untested |
| A | Configuration design | 5 | 5 | 6 | 7 | 7 | 8 | raised: `settings show` lists every stored setting with its command and protection, the PIN hash and salt are hidden (test_settings_show_lists_each_setting_with_its_command_and_hides_the_pin; grader probe: no hash or salt in `settings show`, `policy show`, `policy history`, `status`, `observe controls`, `audit log`); no generic `settings set` is stated in LIMITATIONS; not 9: a hand-written non-JSON value ends in a traceback (H4) and the `protected` column does not mean what README says (H5) |
| A | Documentation | 5 | 8 | 8 | 8 | 8 | 8 | unchanged at 8: the Python API reference now exists and is checked against the source (test_the_committed_api_reference_matches_the_source; renders identically on Python 3.12.16), and stated reason counts are checked (test_every_stated_reason_count_matches_the_code); G5 fixed; but new wrong text: docs/LIMITATIONS.md:218-219 still says later migrations are tested on empty tables (now false), README.md:408-409 says `protected` means 'changing it needs the owner' (H5), reports/AUDIT.md overstates Diagnostics and Skill versioning (H1, H6) |
| B | Objective understanding | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; understanding is never measured |
| B | Planning | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; plan quality unmeasured; heuristics uncalibrated |
| B | Decision-making | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; schedule is advice only |
| B | Delegation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; BLOCKED: no live Codex spawn through the hook (no Codex model quota) |
| B | Coordination | 5 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; claim_denied defect fixed (committed before the refusal, shown in incidents, tested); proof local only; BLOCKED: no live worker has read an inbox or taken a claim (live skill-follow needs model quota) |
| B | Accountability | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| B | Escalation | 5 | 7 | 8 | 8 | 9 | 9 | unchanged |
| C | Clear authority | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| C | Role separation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; evaluator identity unauthenticated |
| C | Dynamic departments | 8 | 8 | 8 | 8 | 9 | 9 | unchanged |
| C | Managerial effectiveness | 0 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; built (intel managers); test covers only the `effective` verdict, not `ineffective`/`unrated`; departments are not measured; no refusal case |
| C | Organizational adaptability | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; not measured across real objectives |
| D | Capability detection | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no near-miss capability test |
| D | Candidate selection | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; weights uncalibrated |
| D | Onboarding | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no probation for brand-new templates |
| D | Validation | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; no behavioural trial before first use |
| D | Recruitment efficiency | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; efficiency not measured |
| E | Recursive delegation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; BLOCKED: live gate proven on `cc` only; Codex needs quota |
| E | Concurrency | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| E | Workload adaptation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; effort figures are host estimates |
| E | Overhead management | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; bench measures AgentOS ops, not coordination overhead |
| E | Workforce contraction | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; running native workers are reported, not stopped; BLOCKED: hosts expose no stop API to AgentOS |
| F | Performance diagnosis | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; weights uncalibrated |
| F | Rehabilitation | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| F | Suspension | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| F | Safe cancellation | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; BLOCKED: guard-tools needs agent_id on Codex tool calls, unverified without a live session; no native kill |
| F | Replacement | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; old native worker stopped by hand; BLOCKED: hosts expose no stop API |
| F | Knowledge preservation | 8 | 8 | 8 | 8 | 9 | 9 | unchanged |
| G | Owner authority | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| G | Approval requirements | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| G | Policy enforcement | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; BLOCKED: no live Codex spawn refusal (quota); hosts without hooks only cooperate |
| G | Emergency controls | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; running workers cannot be halted; guard-tools unverified on Codex; BLOCKED: needs a live Codex session and a host stop API |
| G | Independent oversight | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; evaluator identity unauthenticated |
| H | Failure detection | 5 | 7 | 7 | 7 | 8 | 8 | unchanged: D1 fixed: the automatic check fails only workers that were heard from and then silent for an hour, and runs on tool calls only (probe: a worker never heard from, 3 hours busy, stayed RUNNING through its own SubagentStop and another spawn; a worker heard from and then silent 61 minutes was failed and its task reset to pending); limit in LIMITATIONS; but the default hook config records no heartbeat, so a crashed worker is found automatically only with `hook config --guard-tools` or a host that runs `health heartbeat`, and agent_id on Codex tool calls is unverified (live session needs quota) |
| H | Recovery | 6 | 7 | 7 | 7 | 8 | 8 | unchanged: the false recoveries of D1 are gone (a worker never heard from is left alone; tested and probed); automatic recovery covers only workers that reported before, which the default hook config never makes happen; the host starts the retry |
| H | Checkpointing | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no automatic checkpoints |
| H | Reassignment | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; host must stop the old native worker; BLOCKED: hosts expose no stop API |
| H | Fault isolation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no direct quarantined-template admission test |
| I | Decision quality | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; host makes the decisions; outcomes unmeasured |
| I | Context understanding | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; understanding unmeasured |
| I | Capability matching | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; weights uncalibrated |
| I | Evidence synthesis | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; synthesis is the host's |
| I | Organizational effectiveness | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; no longitudinal outcome metric |
| J | Task decomposition | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; the host decomposes |
| J | Dependency management | 10 | 10 | 10 | 10 | 10 | 10 | unchanged |
| J | Scheduling | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; no enforcing scheduler |
| J | Prioritization | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; happy path only |
| J | Execution state | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| K | Memory quality | 5 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; scoring and prune candidates tested; low-quality writes are never refused; fixed weights |
| K | Provenance | 8 | 8 | 8 | 8 | 9 | 9 | unchanged |
| K | Retrieval | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; keyword only |
| K | Versioning | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; happy path only |
| K | Knowledge transfer | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| L | Feedback capture | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| L | Failure analysis | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no healthy-record negative retro test |
| L | Improvement hypotheses | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; fixed rule-based addenda |
| L | Experimentation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; small samples |
| L | Learning retention | 5 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; reuse rate built and tested; counted only when a host asks for `intel context --record` (stated in LIMITATIONS), which no live host has done |
| M | Capability matching (routing) | 6 | 6 | 7 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; tiers map through a documented, tested [models] table and doctor now reports a malformed one (tested); the user writes the table by hand; whether the host used the chosen model is unverified (live session needs Codex quota) |
| M | Cost-quality balance | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; hand-picked thresholds, no real cost data; BLOCKED: host cost/usage telemetry is not exposed |
| M | Availability checks | 4 | 5 | 7 | 8 | 8 | 8 | unchanged at 8: availability still comes only from the hand-written [models] table |
| M | Fallback behavior | 0 | 6 | 7 | 7 | 7 | 8 | raised: the CLI now picks the fallback a host profile offers (test_intel_route_with_a_host_picks_the_fallback_its_profile_offers) and the no-tier `escalate` refusal is tested; not 9: availability is the hand-written table and whether the host switches model is unproven (needs a live session; no quota) |
| M | Routing evidence | 7 | 7 | 8 | 8 | 9 | 9 | unchanged |
| N | Codex compatibility | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; BLOCKED: no live Codex session (no model quota) |
| N | Second host (`cc`) compatibility | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; live gate ran from local settings, not the installed plugin; BLOCKED: live run from the installed plugin uses the owner's model quota (not authorised) |
| N | Skills compatibility | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; version bump done (0.2.0, skill hash pinned); BLOCKED: no live host followed the skill |
| N | MCP integration | 0 | 7 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; N1 fixed (serve no longer opens the ledger at startup; tested) and N11 fixed (LIMITATIONS has an MCP entry); still never connected from a real MCP client: the only client is the project's own test |
| N | Hooks and plugin support | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; the runtime hook now also records heartbeats (unit/test_runtime.py); BLOCKED: live Codex spawn through the hook not run (quota) |
| O | Logging | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; filters/error cases untested |
| O | Metrics | 5 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; daily series tested incl. days=0 refusal; series are event counts only (no amounts, durations or scores); command line only |
| O | Tracing | 5 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; one span per worker; test covers a single root span only (no parent/child trace sharing, no open span); no tool-call spans; not in LIMITATIONS |
| O | Auditability | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| O | Runtime visibility | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; not live; Codex runtime data unverified; BLOCKED: Codex runtime data needs a live session |
| P | Agent quality | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; weights uncalibrated; tests mostly arithmetic |
| P | Reliability | 5 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; failure rate drives the breaker; still no dedicated reliability metric (success rate over time per template) with its own test |
| P | Latency | 1 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; bench measures AgentOS's own ops; agent latency exists only as span duration_s, asserted only >= 0; no per-task or per-template latency figures |
| P | Resource efficiency | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; host-reported estimates; BLOCKED: hosts do not expose real token usage |
| P | Performance trends | 1 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; trend and regression flag exist only for AgentOS benchmarks; no trend of agent performance (grades over time) |
| Q | Acceptance criteria | 6 | 6 | 8 | 8 | 9 | 9 | unchanged |
| Q | Independent evaluation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; identity unauthenticated |
| Q | Testing | 9 | 9 | 9 | 9 | 9 | 9 | unchanged at 9: regression_r5b.txt (after the H8 fix): 1001 passed, 3 deselected (live), no failures, 96.22% branch coverage (7290 statements, 182 missed), 90% gate met; ruff clean; the first run (regression_r5.txt) had 2 installer failures, fixed in-round (H8); stated limit: live tests opt-in, macOS untested; residual: the installer tests still resolve against live PyPI, and these changes have not run in CI |
| Q | Regression prevention | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| Q | Evidence integrity | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| Q | Live host follows the skill | 3 | 3 | 3 | 3 | 3 | 3 | unchanged: unchanged since re-grade 3; BLOCKED: needs a Codex model session; this account has no quota |
| R | Error handling | 8 | 8 | 8 | 8 | 9 | 8 | lowered: H4, `agentos settings show` (new) ends in an uncaught JSONDecodeError traceback when a setting holds a non-JSON value, although it labels such keys 'written by hand' (grader probe through cli.main); doctor does not detect it either |
| R | Idempotency | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; not every mutating command covered |
| R | Circuit breakers | 4 | 8 | 8 | 8 | 9 | 9 | unchanged |
| R | State consistency | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| R | Failure recovery | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| S | Permission boundaries | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; agent tool permissions enforced by the host; BLOCKED: a runtime tool-permission gate needs live host hooks |
| S | Isolation | 9 | 8 | 9 | 9 | 9 | 9 | unchanged |
| S | Secret protection | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; pattern-based |
| S | Injection resistance | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; prompt content reaching hosts untested |
| S | Supply-chain security | 5 | 6 | 7 | 8 | 8 | 8 | unchanged at 8: the install-time tamper refusal is now in tests/ offline (test_a_package_that_does_not_match_its_locked_hash_is_refused_offline, passed); not 9: the absence of signing is in the AUDIT row but not in docs/LIMITATIONS.md |
| T | Capability registry | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no registry-specific refusal tests |
| T | Performance history | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; uncalibrated |
| T | Promotion | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| T | Reassignment | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; native stop is the host's; BLOCKED: hosts expose no stop API |
| T | Succession planning | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no negative case |
| U | Token efficiency | 1 | 1 | 1 | 1 | 1 | 1 | unchanged: unchanged since re-grade 3; host tokens invisible; BLOCKED: hosts do not expose token telemetry |
| U | Context management | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; 4-chars-per-token estimate |
| U | Resource budgets | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; host-reported usage; BLOCKED: runtime-reported usage not available from hosts |
| U | Duplicate-work prevention | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; exact duplicates only |
| U | Cost awareness | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; host-reported costs; BLOCKED: hosts do not expose real cost data |
| V | Agent versioning | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no version-conflict refusal |
| V | Skill versioning | 4 | 4 | 7 | 7 | 7 | 7 | unchanged at 7: `[skill_history]` added and 0.1.0's hash matches SKILL.md at f882c1b (grader check against git history); but the check only compares the current version's entry with the current skill, so changing the skill and rewriting both `skill_sha256` and the `0.2.0` history line still passes: the defect named in re-grade 4 remains (H6) |
| V | Policy versioning | 2 | 7 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; the docstring now says what the hash covers (N4); the behaviour remains: a generic `settings.set` raises the version without changing the hash, so two machines can share a hash under different settings; no rollback |
| V | Migration | 7 | 7 | 8 | 8 | 8 | 8 | unchanged at 8: a row in every table at v1 to v7 now survives migration to v8 (test_rows_written_at_each_schema_version_survive_the_later_migrations, 7 cases passed); not 9: only row counts are checked (a migration that blanks or mis-maps a column passes), and docs/LIMITATIONS.md:218-219 still states the old limit, not this one |
| V | Rollback | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no release rollback |
| W | Execution graphs | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; host executes the graph |
| W | Parallelism | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; actual parallel execution is the host's; BLOCKED: live parallel run needs host sessions |
| W | Communication | 1 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; mailbox built and tested with refusals and redaction; proof local only: no live worker has read an inbox (live skill-follow BLOCKED) |
| W | Conflict resolution | 1 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; refused claims are now audited (fixed); unclaimed overlapping edits are not detected; resolution is escalation |
| W | Workflow reuse | 2 | 8 | 8 | 8 | 9 | 9 | unchanged |
| X | Handover quality | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| X | Configuration synchronization | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; reads files only |
| X | Shared learning | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no live cross-host run; BLOCKED: live sessions on both hosts (quota) |
| X | Session recovery | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| X | Compatibility verification | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; BLOCKED: live Codex session (no quota) |
| Y | Installation | 7 | 7 | 7 | 7 | 7 | 7 | unchanged at 7: test_install_then_uninstall failed in the first run (H8) and passed after the lock pinned `coverage[toml]==7.17.5`; Windows only; PATH edit untested; the installer still installs test tools and resolves against live PyPI |
| Y | Updates | 4 | 4 | 5 | 5 | 5 | 5 | unchanged at 5: doctor now reports a pending migration, but there is still no update command or package-upgrade test |
| Y | Diagnostics | 8 | 8 | 8 | 8 | 8 | 8 | unchanged at 8: G1 fixed (integrity_check result path now tested) and doctor reports a pending migration (test_doctor_reports_a_database_that_still_needs_a_migration); but its advice is wrong: `agentos backup` itself migrates before copying, so the 'backup, then init' copy is already at v8 (H1, grader probe), and a database newer than this AgentOS is reported `schema_version VERIFIED 9`, exit 0, while every other command refuses it with exit 5 (H2) |
| Y | Backup | 8 | 8 | 8 | 8 | 9 | 9 | unchanged |
| Y | Restoration | 9 | 10 | 10 | 10 | 10 | 10 | unchanged |
| Y | Uninstallation | 8 | 8 | 8 | 8 | 8 | 8 | unchanged at 8: the real uninstall tests passed in regression_r5b.txt after the H8 fix; Windows only |
| Z | No fabricated agents | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| Z | No fabricated test results | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; a command that proves nothing is accepted |
| Z | No fabricated costs | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no test that no cost is computed |
| Z | No fabricated performance | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| Z | No fabricated quality scores | 4 | 4 | 4 | 8 | 8 | 8 | unchanged at 8: G5 fixed (PHASE9_SCORES.md rebuilt with all columns, job count corrected) and the reason counts are checked; but two AUDIT rows overstate what their tests prove (H1, H6) |
| AA | Improvement over baseline | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no real improvement measured |
| AA | Candidate validation | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AA | Regression detection | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; window/margin uncalibrated |
| AA | Reproducibility | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; repeat-run variance unmeasured |
| AA | Learning transfer | 5 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; `intel reuse` reports cross_project_lessons_used, but no test creates or asserts a cross-project lesson's use |
| AB | Experiment isolation | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AB | Versioned proposals | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no conflicting-proposal refusal |
| AB | Staged promotion | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AB | No unauthorized self-modification | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AB | Protected governance | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AB | Rollback | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no release rollback |
| AC | Database consistency | 8 | 8 | 8 | 8 | 8 | 9 | raised: G1 fixed, a database that opens but whose index disagrees with its table makes doctor report what integrity_check returns ('missing from index filler_a', exit 5; test_doctor_reports_what_integrity_check_finds_in_a_readable_database), and damaged pages are reported separately; stated limit: doctor detects but cannot repair (LIMITATIONS, Diagnostics) |
| AC | Transactions | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AC | Migration | 7 | 7 | 8 | 8 | 8 | 8 | as V Migration |
| AC | Retention | 0 | 8 | 8 | 8 | 8 | 8 | unchanged at 8: evidence output is now covered, owner refusal and kept columns tested, handover files stated; but emptying output_tail turns unrelated old failures into one recurring '(no output)' failure pattern in `intel failures` (and a failure memory with `--record`) (H3, grader probe) |
| AC | Privacy | 5 | 7 | 7 | 7 | 7 | 8 | raised: old evidence output is now erased by retention, owner only, every other column kept (test_retention_empties_old_evidence_output_but_keeps_its_proof); not 9: two limits remain (pattern-based redaction; handover files never pruned), and emptying the output creates a false recurring failure (H3) |
| AD | Queue performance | 0 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; admission queue p50/p95 and throughput measured; the regression guard is a manual `bench history`, not a CI gate; single machine |
| AD | Concurrency | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AD | Load management | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; caps only |
| AD | Resource forecasting | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; linear, estimate-based |
| AD | Scaling efficiency | 0 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; one small growth point (a few hundred events); slowdown only asserted not None; no bound or stated scaling limit |
| AE | Code quality | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no type checking |
| AE | Dependency management | 6 | 6 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; dependency set, lock completeness and lock-to-range agreement are tested; no update policy or automation |
| AE | Documentation | 5 | 8 | 8 | 8 | 8 | 8 | as A Documentation: API reference closed; stale LIMITATIONS Migrations entry, misleading `protected` wording, overstated AUDIT rows |
| AE | Testability | 8 | 8 | 8 | 9 | 9 | 9 | unchanged at 9: as Q Testing (1001 passed in regression_r5b.txt) |
| AE | Technical debt | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no tracked debt items |
| AF | Installation usability | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; Windows only |
| AF | Task visibility | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no cited view test incl. empty/error |
| AF | Clear error messages | 8 | 8 | 8 | 8 | 8 | 9 | raised: G4 fixed, the `--json` error body carries `remedies` (unit/test_hardening.py::test_the_json_refusal_carries_the_remedy, passed in the regression); stated limit: one fixed remedy line per reason (docs/LIMITATIONS.md, Refusal remedies) |
| AF | Configuration clarity | 5 | 7 | 8 | 8 | 8 | 8 | unchanged at 8: `settings show` lists generic settings now; but it crashes on a hand-written non-JSON value (H4) and its `protected` column reports `governance.emergency_stop` as protected (anyone may engage the stop) and project limits as unprotected (raising one needs the owner) (H5) |
| AF | Owner controls | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AG | Existing framework integration | 0 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; standard protocol server built and tested; no named agent framework connected or tested |
| AG | ECC compatibility | 6 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; no live session with both loaded; BLOCKED: live session uses the owner's quota |
| AG | Portable skills | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; live skill-follow unproven; BLOCKED: live skill-follow runs (quota) |
| AG | Adapter architecture | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; no third host verified |
| AG | Standard schemas | 4 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; freshness test only: no test validates a real `--json` output or plan against a schema and no invalid-record refusal; the hand-written plan schema allows `parent`, which `workflow save` refuses |
| AH | Benchmark protection | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; textual leakage check |
| AH | Reviewer independence | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; identity unauthenticated |
| AH | Score calibration | 0 | 6 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; evaluator bias detection built and tested with a negative case; the scoring weights themselves are still uncalibrated against outcomes |
| AH | Evidence traceability | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AH | Resistance to manipulation | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; a host can mint many evaluator ids |
| AI | Subscription efficiency | 3 | 3 | 3 | 3 | 3 | 3 | unchanged: unchanged since re-grade 3; host usage invisible; BLOCKED: hosts expose no subscription usage |
| AI | Long-term maintenance | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no maintenance policy |
| AI | Dependency sustainability | 5 | 5 | 6 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; the one-dependency rule is enforced by a test; no maintenance or update policy |
| AI | Operational overhead | 4 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; op latency measured, not per-command overhead; no guard |
| AI | Incremental extensibility | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no plugin API |
| AJ | Provider usage restrictions | 4 | 4 | 7 | 8 | 8 | 9 | raised: the G3 misses are closed and the remaining ones are stated (LIMITATIONS); in-process connections are refused in every test (no_network fixture) and subprocess reach is a stated limit |
| AJ | Authorization | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AJ | Data handling | 5 | 7 | 7 | 7 | 7 | 8 | raised: as AC Privacy |
| AJ | External action boundaries | 4 | 4 | 4 | 6 | 8 | 9 | raised: G3 fixed, npx/uvx/pipx, poetry, conda, winget, go get, pip3.12 and git ls-remote are refused (grader probe on 17 commands; test_external_commands_are_recognised); stated limit names inline code and tools not on the lists (LIMITATIONS, `evidence run` section); residual misses seen: `bun install`, `cargo fetch`, `deno run`, all covered by the stated 'any tool not on the lists' |
| AJ | License compliance | 4 | 4 | 4 | 7 | 8 | 8 | unchanged at 8: G2 mostly fixed ('Proprietary AND MIT' refused, version mismatch fails); but each term is still matched by substring, so 'LicenseRef-Limited-Use', 'Commercial-Permitted', 'LicenseRef-Miscellaneous' and a License field 'Custom Limited Licence' are allowed ('mit' or 'isc' inside the word; grader probe) (H7) |
| AK | Backups | 8 | 8 | 8 | 8 | 9 | 9 | unchanged |
| AK | Restoration | 9 | 10 | 10 | 10 | 10 | 10 | unchanged |
| AK | Interrupted tasks | 6 | 7 | 7 | 7 | 8 | 8 | unchanged: as H Failure detection: no false positives now (D1 fixed); an interrupted task is found automatically only when its worker reported before, which the default hook config never records |
| AK | Recovery testing | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AK | Recovery documentation | 5 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; migration wording fixed and backed by a test; no procedure is executed end to end by a test |
| AL | CLI usability | 7 | 7 | 7 | 8 | 9 | 9 | unchanged |
| AL | Configuration validation | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AL | Examples | 6 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; examples parse but are never executed |
| AL | Debugging | 5 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; spans, timeline, incidents and policy history exist; no verbose/trace mode; spans are worker-level |
| AL | Troubleshooting | 6 | 7 | 8 | 8 | 9 | 9 | unchanged at 9; note H1: the new doctor hint for a pending migration gives a backup that is already migrated |
| AM | Alternative comparison | 2 | 6 | 6 | 6 | 6 | 6 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; worker templates compared side by side; strategic alternatives are not recorded with any decision |
| AM | Uncertainty handling | 1 | 6 | 7 | 7 | 7 | 7 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; Student t interval with a minimum half-width, `recommend` needs 3+ evaluations on both sides; LIMITATIONS now matches (N6 fixed); uncertainty appears only in `intel options` |
| AM | Risk analysis | 2 | 5 | 5 | 5 | 5 | 5 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; fixed per-option risk list; only `no_history` is asserted; no risk register |
| AM | Cost-benefit evaluation | 1 | 5 | 5 | 5 | 5 | 5 | unchanged: host-model reasoning (AgentOS records, the host decides): unchanged since re-grade 3; relative cost units; one arithmetic assertion; not recorded |
| AM | Decision traceability | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no decision record type |
| AN | Project activation | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AN | Memory isolation | 9 | 9 | 9 | 9 | 9 | 9 | unchanged |
| AN | Project budgets | 8 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; host-reported usage; BLOCKED: runtime usage not exposed by hosts |
| AN | Cross-project coordination | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no shared work items |
| AN | Project-specific governance | 4 | 8 | 8 | 8 | 8 | 8 | unchanged: unchanged since re-grade 3; per-project limits tighten only, loosening needs the owner; only max_concurrent enforcement is tested (max_depth / agents_per_task via get_limits untested); no per-project policies beyond limits; not in LIMITATIONS |
| AO | Dependency provenance | 5 | 6 | 7 | 8 | 8 | 8 | unchanged at 8: the offline tamper test closes the 'CI only' gap; provenance is PyPI hashes only, with no attestation check, and that is not stated in docs/LIMITATIONS.md |
| AO | Version pinning | 5 | 6 | 8 | 8 | 9 | 9 | unchanged |
| AO | Release reproducibility | 0 | 4 | 4 | 6 | 6 | 6 | unchanged: unchanged since re-grade 3; proven in CI only, with no test in tests/ (rule 1 caps the row below 7); both builds ran on one runner; the wheel still lacks definitions/ (in LIMITATIONS) |
| AO | Update safety | 7 | 7 | 7 | 7 | 7 | 7 | unchanged: unchanged since re-grade 3; no package update path |
| AO | Rollback verification | 5 | 5 | 5 | 5 | 5 | 5 | unchanged: unchanged since re-grade 3; no release rollback |
## 3. Status of each round-5 claim

| # | Claim | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Doctor sees a pending migration | PARTIAL | Built: src/agentos/cli/cmd_system.py:62-68 reports `schema_version UNSUPPORTED "v7; this AgentOS needs v8: run agentos backup, then agentos init"`, exit 0; `unit/test_upkeep.py::test_doctor_reports_a_database_that_still_needs_a_migration` passes (my run, and in the regression). But the advice is wrong in one step: `agentos backup` (cmd_system.py:148-149) calls `db.require_initialized()`, which runs `migrate()` (src/agentos/db.py:85-90), so the backup copy is already at v8. My probe: doctor said v7, then `backup` wrote a file whose `schema_migrations` max is 8 and left the live database at 8 (H1). The test runs only `init`, never `backup`, so "the advice works" (reports/AUDIT.md:288) is not what it proves. A database newer than this AgentOS goes to the `else` branch: `VERIFIED 9`, exit 0, while `status` refuses it with exit 5 (H2). |
| 2 | Retention empties old evidence output | VERIFIED | src/agentos/retention.py:31 (`_BLANK`), :44-45 (plan), :59-60 (apply, inside the owner check and the write transaction, counted in `retention.applied`). `::test_retention_empties_old_evidence_output_but_keeps_its_proof` covers the refusal without the owner, every other column unchanged, newer evidence kept and no double count. The two older retention tests were updated for the new key. Retention touches only `output_tail` of rows with `finished_at` before the cutoff; the audit log, hashes and exit codes stay. Side effect (H3): `intel.failure_patterns` builds its signature from `output_tail` (src/agentos/intel.py:381-390, :406), so after retention unrelated old failures group as one recurring `(no output)` failure (my probe: 0 patterns before, 1 after, count 2). |
| 3 | `settings show` lists settings and hides the PIN | PARTIAL | src/agentos/policy_log.py:21-39, src/agentos/cli/cmd_ops.py:51-52, :109-111. The PIN is hidden: my probe found neither the scrypt hash nor the salt in the output of `settings show`, `policy show`, `policy history`, `status`, `observe controls` or `audit log`. `::test_settings_show_lists_each_setting_with_its_command_and_hides_the_pin` and `::test_every_settings_owner_names_a_real_command` pass. Defects: a non-JSON value, the very case the code labels "written by hand", raises an uncaught `JSONDecodeError` at policy_log.py:36, ending in a traceback through `cli.main` (H4). The `protected` column is `key.startswith(PROTECTED_PREFIXES)` (policy_log.py:38), not "changing it needs the owner" as README.md:408-409 says: `governance.emergency_stop` shows protected although anyone may engage it (governance.py:136), and `project.<id>.max_concurrent` shows unprotected although raising it needs the owner (governor.py:70-72) (H5). No generic `settings set`, as stated. |
| 4 | Python API reference | VERIFIED | src/agentos/gen/apiref.py (reads the syntax tree, imports nothing); `gen docs` writes it (cmd_gen.py:57-62); docs/API.md is committed and linked from README.md:39. `::test_the_committed_api_reference_matches_the_source` and `::test_the_api_reference_lists_public_names_and_leaves_out_private_ones` pass; under CPython 3.12.16 it renders byte-identical to the committed file. |
| 5 | Reason-count consistency | VERIFIED | `::test_every_stated_reason_count_matches_the_code` scans README.md, reports/AUDIT.md and docs/*.md for "N reasons" and compares with `len(reasons.scan())`; it passes. PHASE9_SCORES.md is excluded, as stated. |
| 6 | Skill version history | PARTIAL | definitions/plugin.toml `[skill_history]`. The 0.1.0 hash `a4014820...` equals SKILL.md at f882c1b, the last 0.1.0 commit, and 0.2.0 equals the current skill (my check against git history). But `_history_problems` (tests/unit/test_upkeep.py:214-222) checks only the current version's entry against the current skill. Change the skill, then rewrite both `skill_sha256` and the `"0.2.0"` line, and every test passes. The plugin.toml comment says "a version, once listed, never gets another skill", but nothing enforces that: no test pins past entries (H6). The re-grade 4 defect (an update without a version bump passes) remains; it now needs two lines edited instead of one. |
| 7 | Rows at every schema version survive migration | VERIFIED | `::test_rows_written_at_each_schema_version_survive_the_later_migrations[1..7]`: 7 cases pass. It seeds every table (an unseedable table fails the test, test_upkeep.py:144) and checks each still has a row after `db.migrate`. Limit: it checks row counts, not values, so a migration that blanks or mis-maps a column would pass. docs/LIMITATIONS.md:218-219 still states the old limit ("tested on those tables empty"), which is now false. |
| 8 | Offline tamper test | VERIFIED | `::test_a_package_that_does_not_match_its_locked_hash_is_refused_offline`: `pip --no-index --find-links --require-hashes`; the right hash installs (control), a wrong hash fails with "DO NOT MATCH THE HASHES" and installs nothing. Passes. It proves pip's hash mode; `scripts/install.ps1:52` uses the same flag. |
| 9 | CLI fallback | VERIFIED | `::test_intel_route_with_a_host_picks_the_fallback_its_profile_offers` runs `intel route --host codex` with a profile that lists only `medium` and gets `selected: medium` and "small unavailable: fall back to medium"; without a host the availability is "unknown". Passes. |
| 10 | Docs | PARTIAL | README, RUNBOOK, CLI.md and LIMITATIONS (retention, settings, API, and the stale-worker text, which matches runtime.py:304: the default matcher is the spawn tools only) are updated. Wrong or stale: docs/LIMITATIONS.md:218-219 (Migrations); README.md:408-409 (`protected`, H5); reports/AUDIT.md:24 says "1001 passed": false for the first run (999 passed, 2 failed), true after item 11 (regression_r5b.txt: 1001 passed); reports/AUDIT.md:288 says the backup-then-init advice "works" (H1); reports/AUDIT.md:257 says "a listed version paired with another skill fails" (H6: it does not if the entry is edited too). |
| 11 | Lock install fixed for pip 22 (found during this round) | VERIFIED | requirements-lock.txt:8 now pins `coverage[toml]==7.17.5`, with the same version and the same hashes (git diff shows only the name line changed). scripts/lock_hashes.py:18 PIN regex and :37-39 keep extras when the lock is regenerated, and the docstring says why. The two lock parsers read a name with extras: tests/unit/test_architecture.py:69 and tests/unit/test_release_hygiene.py:79. The cause matches what I saw: pip 22.3.1 is the venv's pip, and the failure text names `coverage[toml]>=7.10.6` from pytest-cov. After the fix, both installer tests pass in regression_r5b.txt (1001 passed, 0 failed), and test_architecture plus test_release_hygiene give 42 passed in my run. Residual: no test checks that an extra one locked package asks for is pinned with that extra, so the same break can come back when the lock is regenerated. The installer and its tests still resolve against live PyPI, and the user install still brings in the test tools. |
| - | Deliberately not changed | VERIFIED | The default hooks file still gates only spawn tools (runtime.py:304), now stated in LIMITATIONS. No wheel-build test, no `agentos update`, no host-reported model list, no MCP client in CI. The BLOCKED rows are unchanged. |

The G1 to G5 fixes made after re-grade 4 (committed before this round) were also checked, because they
change rows:

- G1 is FIXED: `test_doctor_reports_what_integrity_check_finds_in_a_readable_database` (test_hardening.py:285-303)
  rewrites an index definition, and doctor reports "missing from index filler_a", exit 5.
- G2 is MOSTLY FIXED: 'Proprietary AND MIT' is refused, and a version mismatch now fails. But terms are still
  matched by substring (H7).
- G3 is FIXED: my probe, plus the LIMITATIONS text that names the remaining misses.
- G4 is FIXED: `test_the_json_refusal_carries_the_remedy`.
- G5 is FIXED: PHASE9_SCORES.md is rebuilt, and the reason counts are checked.

## 4. New defects

- **H1 (medium).** src/agentos/cli/cmd_system.py:65-66 together with :148-149 and src/agentos/db.py:85-90.
  Doctor tells the owner to run `agentos backup`, then `agentos init`, so that a pre-migration copy exists.
  But `agentos backup` opens the ledger through `require_initialized()`, which migrates first. Scenario: a
  user installs a new AgentOS whose migration 9 mangles a table. Doctor says v8, needs v9. The user runs
  `agentos backup`, and migration 9 runs before the copy is taken. The "safe" backup holds the mangled
  table, so the user cannot restore the old data from it. My probe: the backup's schema is 8, and the live
  database moves to 8 during `backup`. The test never runs `backup`; reports/AUDIT.md:288 says "the advice
  works".
- **H2 (low).** src/agentos/cli/cmd_system.py:63-68. Only `have < SCHEMA_VERSION` is handled. Scenario: a
  newer AgentOS writes schema v9, then the user goes back to this version. `doctor` prints
  `[VERIFIED] schema_version: 9`, exit 0, while `status` and every other command refuse with "newer than
  this AgentOS", exit 5. The diagnostic tells the user the database is fine.
- **H3 (low-medium).** src/agentos/retention.py:31 together with src/agentos/intel.py:381-390, :406. Emptied
  `output_tail` values become the signature `(no output)`. Scenario: two unrelated old failures (an
  ImportError and an AssertionError) pass the retention cutoff. After `retention apply`, `intel failures`
  reports a new recurring failure "(no output)", count 2, that did not exist before (my probe: 0 patterns,
  then 1). With `--record`, it writes a false lesson to failure memory. The retention docstring and
  LIMITATIONS say only that grades still check.
- **H4 (low).** src/agentos/policy_log.py:36 (`json.loads(value)`). `settings show` labels unknown keys
  "written by hand or by an older version", but a hand-written non-JSON value raises an uncaught
  `JSONDecodeError`, and the CLI ends in a traceback (my probe through `cli.main`: the traceback runs
  cmd_ops.py:111 to policy_log.py:36). Doctor does not detect such a value either. This breaks the
  "never a traceback" rule that the Error handling row was graded on.
- **H5 (low, docs vs code).** src/agentos/policy_log.py:38 and README.md:408-409. `protected` is "the generic
  setter would refuse this key", but README says it means "changing it needs the owner". Scenario: the
  owner reads `project.<id>.max_concurrent  protected: false` and thinks an agent can raise it, which it
  cannot (governor.py:70-72). Or the owner reads `governance.emergency_stop  protected: true` and thinks
  agents cannot stop work, which they can (governance.py:136-140).
- **H6 (low).** tests/unit/test_upkeep.py:214-230 and definitions/plugin.toml. The history check does not stop
  a released version from getting a new skill. Scenario: someone edits SKILL.md, updates `skill_sha256` and
  the `"0.2.0"` history entry to the new hash, and ships it as 0.2.0. Every test passes, which is the same
  silent change the round claims to prevent. reports/AUDIT.md:257 overstates it.
- **H7 (low).** tests/unit/test_release_hygiene.py:93-98 (`_allowed`). Each term is still accepted if any
  allowlist word is a substring. Probe: 'LicenseRef-Limited-Use', 'Commercial-Permitted' and
  'LicenseRef-Miscellaneous' (as License-Expression), and a License field 'Custom Limited Licence', are
  all allowed, because they contain "mit" or "isc". This contradicts the docstring ("one ... unknown name
  refuses").
- **H8 (high when found; FIXED in-round, verified).** requirements-lock.txt:8 and :287, used by
  scripts/install.ps1:52. In the first regression, `test_install_then_uninstall` and
  `test_uninstall_purge_keeps_final_backup` failed, and failed again when re-run on their own. pip 22.3.1,
  in `--require-hashes` mode, rejected pytest-cov's `coverage[toml]>=7.10.6` (resolved to 7.18.0 from
  PyPI) as an unpinned second requirement.
  - Effect: anyone running `scripts\install.ps1 -Apply` that day could not install AgentOS.
  - Fix (item 11): the lock pins `coverage[toml]==7.17.5`, and lock_hashes.py keeps extras. Verified: both
    tests pass in regression_r5b.txt.
  - Residual risk, not a separate defect: the installer and its tests depend on the live package index,
    and no test checks that extras requested inside the lock are pinned. I list this as gap 3, not as a
    lowered row.

## 5. Blocked rows and host-reasoning rows

No BLOCKED row could move. There is still no Codex model quota (so no live session), no host stop API, and
no host token, cost or usage data. Each row keeps its exact limitation:

| Row | Re-grade 5 | Exact limitation |
| --- | --- | --- |
| B Delegation | 8 | no live Codex spawn through the hook (no Codex model quota) |
| B Coordination | 8 | no live worker has read an inbox or taken a claim (live skill-follow needs model quota) |
| E Recursive delegation | 8 | live gate proven on `cc` only; Codex needs quota |
| E Workforce contraction | 8 | hosts expose no stop API to AgentOS |
| F Safe cancellation | 6 | guard-tools needs agent_id on Codex tool calls, unverified without a live session; no native kill |
| F Replacement | 7 | hosts expose no stop API |
| G Policy enforcement | 6 | no live Codex spawn refusal (quota); hosts without hooks only cooperate |
| G Emergency controls | 8 | needs a live Codex session and a host stop API |
| H Reassignment | 8 | hosts expose no stop API |
| M Cost-quality balance | 6 | host cost/usage telemetry is not exposed |
| N Codex compatibility | 7 | no live Codex session (no model quota) |
| N Second host (`cc`) compatibility | 7 | live run from the installed plugin uses the owner's model quota (not authorised) |
| N Skills compatibility | 5 | no live host followed the skill |
| N Hooks and plugin support | 6 | live Codex spawn through the hook not run (quota) |
| O Runtime visibility | 8 | Codex runtime data needs a live session |
| P Resource efficiency | 5 | hosts do not expose real token usage |
| Q Live host follows the skill | 3 | needs a Codex model session; this account has no quota |
| S Permission boundaries | 8 | a runtime tool-permission gate needs live host hooks |
| T Reassignment | 8 | hosts expose no stop API |
| U Token efficiency | 1 | hosts do not expose token telemetry |
| U Resource budgets | 8 | runtime-reported usage not available from hosts |
| U Cost awareness | 8 | hosts do not expose real cost data |
| W Parallelism | 8 | live parallel run needs host sessions |
| W Communication | 8 | no live worker has read an inbox (live skill-follow BLOCKED) |
| X Shared learning | 7 | live sessions on both hosts (quota) |
| X Compatibility verification | 6 | live Codex session (no quota) |
| AG ECC compatibility | 6 | live session uses the owner's quota |
| AG Portable skills | 7 | live skill-follow runs (quota) |
| AI Subscription efficiency | 3 | hosts expose no subscription usage |
| AN Project budgets | 8 | runtime usage not exposed by hosts |

Host-model reasoning (AgentOS records, the host decides; graded on what is recorded): B Objective
understanding 6, B Planning 6, B Decision-making 5, I Decision quality 5, I Context understanding 5,
I Evidence synthesis 6, J Task decomposition 5, L Improvement hypotheses 7, AM Alternative comparison 6,
AM Uncertainty handling 7, AM Risk analysis 5, AM Cost-benefit evaluation 5. Nothing in round 5 touched
them.

M Fallback behavior (now 8) is not counted as BLOCKED, but its last step is not proven: whether the host
actually switches model needs a live session.

## 6. Top 15 fixable gaps (largest effect first)

1. **Y Diagnostics (8), AL Troubleshooting (H1, H2):** have `doctor` advise a backup that does not migrate (add
   a `--no-migrate` path to `backup`, or make `backup` copy before `require_initialized` migrates, or tell
   the user to copy the file). Handle `have > SCHEMA_VERSION` as UNSUPPORTED, exit 5. Test both. Correct
   reports/AUDIT.md:288. Diagnostics can then reach 9.
2. **R Error handling (8), A Configuration design (8), AF Configuration clarity (8) (H4, H5):** catch
   non-JSON values in `settings()` (show the raw text, flagged), test it, and either rename `protected` to
   what it is ("refused by the generic setter") or compute "owner needed to raise" per key, matching the
   README. Error handling returns to 9; both configuration rows can reach 9 with the stated "no generic
   set" limit.
3. **Q Testing, Y Installation, S Supply-chain (H8 residual):** make the installer tests hermetic (a local wheelhouse with `--no-index`), add a test that every extra a locked package requests is pinned with that extra, and keep test tools out of the user install. This stops a new upload to PyPI from breaking installs again; it protects two rows at 9 and lets Installation move past 7.
4. **AC Retention (8) (H3):** make `intel.signature` skip, or label, evidence whose output was emptied by
   retention (for example, record an `output_pruned_at` column), with a test that retention creates no
   failure pattern. The row can then reach 9.
5. **V Migration, AC Migration (8):** compare column values (not only row counts) after each migration, and
   replace docs/LIMITATIONS.md:218-219 with the true limit (synthetic rows, one per table). Both rows can
   reach 9.
6. **A and AE Documentation (8):** fix the stale Migrations limit, the `protected` wording, the AUDIT pass
   count and the two overstated AUDIT rows (Diagnostics, Skill versioning). The API reference gap is closed,
   so these are what keep the rows at 8.
7. **V Skill versioning (7) (H6):** pin released entries in the test (for example, a constant
   `{"0.1.0": "a401...", "0.2.0": "d50e..."}` that may only grow), or check each entry against
   `git show v<version>:definitions/skills/agentos/SKILL.md`, so that rewriting a listed entry fails.
8. **AJ License compliance (8) (H7):** compare each term with an exact SPDX identifier set (MIT, BSD-2-Clause,
   BSD-3-Clause, Apache-2.0, PSF-2.0, ISC) plus explicit classifier names; add 'LicenseRef-Limited-Use'
   as a planted refusal.
9. **S Supply-chain security, AO Dependency provenance (8):** state "no package signing
   or attestation check" in docs/LIMITATIONS.md (it is in the AUDIT row only). Both rows can then reach 9.
10. **AO Release reproducibility (6):** a test in tests/ that builds the wheel twice offline and compares
    hashes (needs a `wheel`/build backend available offline), and ship definitions/ as package data.
11. **Y Updates (5):** an `agentos update` command, with a test that upgrades an installed older version that
    holds data and takes a pre-migration backup (this also resolves H1).
12. **H Failure detection, H Recovery, AK Interrupted tasks (8):** the default hooks file still records no
    heartbeat (now stated). Ship `--guard-tools` as the installer default, or record a heartbeat on the spawn
    gate's SubagentStart/Stop, with a test through the generated hooks file.
13. **M Fallback behavior and Availability checks (8):** a host-reported availability input (for example,
    reading the host CLI's model list in `doctor`), so availability is not only the hand-written table.
14. **AC Privacy, AJ Data handling (8):** a retention or cleanup rule for handover files that AgentOS wrote,
    tested with the owner refusal, leaving redaction as the one stated limit.
15. **N MCP integration (8):** connect a reference MCP client in CI (list and call tools, refuse a pending
    migration).
