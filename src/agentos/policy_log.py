"""Policy versions: the policy in force as one hashed snapshot, and every change to it in order.

The policy is the limits (local, host-reported and per project), the budgets, the tunable values, the
circuit breaker and the emergency stop; the snapshot hash covers exactly these. A change made through the
generic setting command (`settings.set`) also raises the version, and its key and value are in `history`,
but its value is not part of the hashed snapshot. Its version is the number of policy changes the audit log records, so it only ever goes up,
and each change names who made it and whether the owner confirmed it. The snapshot hash lets two
machines, or a before-and-after report, show that they ran under the same policy. Nothing here writes."""

import json
import sqlite3

from agentos import governance, governor, health, policy
from agentos.util import sha256_json

CHANGE_KINDS = ("limits.set", "limits.host", "limits.project", "budget.set", "governance.stop",
                "governance.stop_lifted", "governance.owner_pin_set", "governance.owner_pin_cleared",
                "improve.promoted", "improve.rolled_back", "health.breaker_set", "settings.set")


# each stored setting: the command that changes it, and when that change needs the owner (as the command
# enforces it); a key no command writes is reported as such
SETTING_OWNERS = (
    ("limits.", "agentos limits set", "to raise a limit"),
    ("host.", "agentos limits host", "never: a host limit can only tighten"),
    ("project.", "agentos policy project-limit", "to raise a project limit"),
    ("breaker.", "agentos health breaker", "to make the breaker milder"),
    ("policy.", "agentos improve decide", "no: a change is promoted only on graded evidence"),
    ("governance.emergency_stop", "agentos stop", "to lift the stop (anyone may engage it)"),
    ("governance.owner_pin", "agentos owner pin", "always"),
    ("health.last_auto_reap.", "the hook (automatic stale-worker check)", "no: bookkeeping"),
)
HIDDEN = ("governance.owner_pin",)


def settings(conn: sqlite3.Connection) -> list[dict]:
    """Every setting stored in the ledger, with the command that changes it and when that change needs the
    owner. The owner PIN's stored hash is not shown; a value that is not valid JSON is shown as stored, with
    a problem note, instead of failing."""
    out = []
    for key, raw in conn.execute("SELECT key, value FROM settings ORDER BY key"):
        rule = next((r for r in SETTING_OWNERS if key.startswith(r[0])), None)
        row = {"key": key, "value": "(set, not shown)" if key.startswith(HIDDEN) else raw,
               "changed_by": rule[1] if rule else "no AgentOS command (written by hand or by an older version)",
               "owner_needed": rule[2] if rule else "unknown: no AgentOS command writes this key"}
        if not key.startswith(HIDDEN):
            try:
                row["value"] = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                row["problem"] = "not valid JSON: AgentOS cannot read this value; correct or remove it"
        out.append(row)
    return out


def _marks() -> str:
    return ",".join("?" * len(CHANGE_KINDS))


def snapshot(conn: sqlite3.Connection) -> dict:
    host = {r[0]: json.loads(r[1]) for r in conn.execute("SELECT key, value FROM settings WHERE key LIKE 'host.%'")}
    projects = {}
    for (pid,) in conn.execute("SELECT id FROM projects ORDER BY id"):
        if own := governor.project_limits(conn, pid):
            projects[pid] = own
    budgets = [dict(r) for r in conn.execute(
        "SELECT scope, scope_id, kind, limit_value FROM budgets ORDER BY scope, scope_id, kind")]
    body = {"limits": governor._local(conn).model_dump(), "host_limits": host, "project_limits": projects,
            "budgets": budgets, "tunables": policy.current(conn), "breaker": health.breaker_settings(conn),
            "emergency_stop": governance.is_stopped(conn)}
    version = conn.execute(f"SELECT count(*) FROM events WHERE kind IN ({_marks()})", CHANGE_KINDS).fetchone()[0]
    return {"version": version, "hash": sha256_json(body), "policy": body}


def history(conn: sqlite3.Connection, limit: int = 50) -> list[dict]:
    rows = conn.execute(f"SELECT seq, ts, kind, actor, project_id, payload FROM events WHERE kind IN ({_marks()})"
                        " ORDER BY seq", CHANGE_KINDS).fetchall()
    out = [{"version": i + 1, "seq": r["seq"], "ts": r["ts"], "kind": r["kind"], "actor": r["actor"],
            "project_id": r["project_id"], "change": json.loads(r["payload"])} for i, r in enumerate(rows)]
    return out[-limit:]
