"""init, doctor, status, backup, restore."""

import shutil
import sqlite3
import sys
from pathlib import Path

from agentos import audit, db, paths
from agentos.errors import IntegrityError


def register(sub, common) -> None:
    p = sub.add_parser("init", parents=[common], help="create AgentOS state (safe to re-run)")
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("doctor", parents=[common], help="check installation and capabilities")
    p.set_defaults(func=cmd_doctor)
    p = sub.add_parser("status", parents=[common], help="show counts and the emergency-stop flag")
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("backup", parents=[common], help="write a consistent copy of the database")
    p.add_argument("--dest", type=Path, default=None)
    p.set_defaults(func=cmd_backup)
    p = sub.add_parser("restore", parents=[common], help="replace the database from a backup (owner only)")
    p.add_argument("file", type=Path)
    p.set_defaults(func=cmd_restore)


def cmd_init(args, ctx):
    for d in paths.all_dirs():
        d.mkdir(parents=True, exist_ok=True)
    conn = db.connect()
    try:
        version = db.migrate(conn)
        _after_init(conn, ctx)
    finally:
        conn.close()
    return {"home": str(paths.agentos_home()), "db": str(paths.db_path()), "schema_version": version}


def _after_init(conn, ctx) -> None:
    with db.write_tx(conn):
        audit.append_event(conn, "system.init", ctx.actor, {"schema_version": db.current_version(conn)})


def _check(name, status, detail=""):
    return {"name": name, "status": status, "detail": detail}


def doctor_checks() -> tuple[list[dict], bool]:
    checks, integrity_ok = [], True
    ok_py = sys.version_info >= (3, 11)
    checks.append(_check("python", "VERIFIED" if ok_py else "UNSUPPORTED", sys.version.split()[0]))
    dbp = paths.db_path()
    if not dbp.exists():
        checks.append(_check("database", "UNKNOWN", "not initialized; run: agentos init"))
    else:
        try:
            conn = db.connect()
            try:
                result = conn.execute("PRAGMA integrity_check").fetchone()[0]
                integrity_ok = result == "ok"
                checks.append(_check("database", "VERIFIED" if integrity_ok else "UNSUPPORTED", result))
                have = db.current_version(conn)
                if have < db.SCHEMA_VERSION:
                    checks.append(_check("schema_version", "UNSUPPORTED",
                                         f"v{have}; this AgentOS needs v{db.SCHEMA_VERSION}: run `agentos backup`"
                                         " (it copies the database as it is), then `agentos init` to migrate"))
                elif have > db.SCHEMA_VERSION:
                    integrity_ok = False  # every other command refuses it too (exit 5)
                    checks.append(_check("schema_version", "UNSUPPORTED",
                                         f"v{have} is newer than this AgentOS (v{db.SCHEMA_VERSION}), which cannot"
                                         " use it: run the AgentOS version that wrote it"))
                else:
                    checks.append(_check("schema_version", "VERIFIED", str(have)))
                checks.extend(_extra_checks(conn))
            finally:
                conn.close()
        except sqlite3.DatabaseError as exc:
            integrity_ok = False
            checks.append(_check("database", "UNSUPPORTED",
                                 f"cannot be read ({exc}); restore a backup: agentos restore FILE"))
    checks.extend(_models_checks())
    try:
        probe = sqlite3.connect(":memory:")
        probe.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        probe.close()
        checks.append(_check("sqlite_fts5", "VERIFIED", sqlite3.sqlite_version))
    except sqlite3.Error as exc:
        checks.append(_check("sqlite_fts5", "UNSUPPORTED", str(exc)))
    codex = shutil.which("codex")
    checks.append(_check("codex_cli", "VERIFIED" if codex else "UNSUPPORTED", codex or "not on PATH"))
    return checks, integrity_ok


def _models_checks() -> list[dict]:
    """Each host profile in the AgentOS home that has a [models] table must map known tiers to names."""
    from agentos.intel import TIERS
    from agentos.util import load_toml

    out = []
    for path in sorted((paths.agentos_home() / "hosts").glob("*.toml")):
        name = f"host_models:{path.stem}"
        try:
            models = load_toml(path).get("models")
        except Exception as exc:  # noqa: BLE001 - a broken profile is reported, not raised
            out.append(_check(name, "UNSUPPORTED", f"{path.name} does not parse: {exc}"))
            continue
        if models is None:
            continue
        if not isinstance(models, dict):
            bad = ["[models] is not a table"]
        else:
            bad = [str(k) for k, v in models.items() if k not in TIERS or not isinstance(v, str)]
        if bad:
            out.append(_check(name, "UNSUPPORTED", f"{path.name}: unknown tier or non-text value: "
                              f"{', '.join(bad)} (tiers are {', '.join(TIERS)})"))
        else:
            have = [t for t in TIERS if str(models.get(t) or "").strip()]
            out.append(_check(name, "VERIFIED", "tiers " + (", ".join(have) or "none")))
    return out


def _extra_checks(conn) -> list[dict]:
    chain = audit.verify_chain(conn)
    detail = (f"{chain.checked} events" if chain.ok
              else f"broken at event seq {chain.first_bad_seq} ({chain.reason})")
    return [_check("audit_chain", "VERIFIED" if chain.ok else "UNSUPPORTED", detail)]


def cmd_doctor(args, ctx):
    checks, integrity_ok = doctor_checks()
    result = {"home": str(paths.agentos_home()), "checks": checks}
    if not ctx.json:
        lines = [f"AgentOS home: {result['home']}"]
        lines += [f"  [{c['status']}] {c['name']}: {c['detail']}" for c in checks]
        result = "\n".join(lines)
    return result, (0 if integrity_ok else 5)


def cmd_status(args, ctx):
    conn = db.require_initialized()
    try:
        tasks = {r[0]: r[1] for r in conn.execute("SELECT state, count(*) FROM tasks GROUP BY state")}
        agents = {
            r[0]: r[1] for r in conn.execute("SELECT state, count(*) FROM agent_instances GROUP BY state")
        }
        projects = conn.execute("SELECT count(*) FROM projects WHERE active=1").fetchone()[0]
        stop = bool(db.get_setting(conn, "governance.emergency_stop", False))
    finally:
        conn.close()
    return {"emergency_stop": stop, "active_projects": projects, "tasks": tasks, "agents": agents}


def cmd_backup(args, ctx):
    conn = db.require_initialized(migrate_now=False)  # the copy keeps the schema as it is, before an upgrade
    try:
        path = db.backup(conn, args.dest)
    finally:
        conn.close()
    return {"path": str(path)}


def cmd_restore(args, ctx):
    from agentos.cli import owner_guard

    db.require_initialized().close()
    db.validate_backup(args.file)
    owner_guard(f"restore {args.file.name}", ctx)
    safety = db.restore(args.file)
    conn = db.connect()
    try:
        if db.current_version(conn) < db.SCHEMA_VERSION:
            db.migrate(conn)
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise IntegrityError("restored database failed integrity check")
    finally:
        conn.close()
    return {"restored_from": str(args.file), "previous_saved_to": str(safety) if safety else None}
