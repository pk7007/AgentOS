"""Keeping an install healthy over time: a database that still needs a migration, the stored settings, old
evidence output, data surviving every migration, a tampered package refused offline, the host's model
fallback from the command line, the skill's version history, and generated references that match the code."""

import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import tomllib
import zipfile
from base64 import urlsafe_b64encode
from pathlib import Path

import pytest

from agentos import db, evidence, governance, intel, paths, retention
from agentos.errors import PolicyDenied
from agentos.gen import apiref, reasons
from tests.conftest import add_evidence

ROOT = Path(__file__).resolve().parents[2]


def _j(result):
    code, out, err = result
    assert code == 0, err
    return json.loads(out)


def _migrate_to(conn: sqlite3.Connection, version: int) -> None:
    """Apply the migrations up to `version` exactly as `db.migrate` does, and stop there."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    for v, sql in db._migration_files():
        if v <= version:
            conn.executescript("BEGIN IMMEDIATE;\n" + sql +
                               f"\nINSERT INTO schema_migrations VALUES ({v}, '2026-01-01T00:00:00Z');\nCOMMIT;")


# --- doctor sees a database that still needs `agentos init` ------------------------------------------------

def test_doctor_reports_a_database_that_still_needs_a_migration(cli, home):
    conn = db.connect(paths.db_path())
    _migrate_to(conn, db.SCHEMA_VERSION - 1)
    conn.close()
    code, out, err = cli(["doctor", "--json"])
    assert code == 0 and "Traceback" not in err  # the data is sound; it only needs the migration
    check = next(c for c in json.loads(out)["checks"] if c["name"] == "schema_version")
    assert check["status"] == "UNSUPPORTED"
    assert f"v{db.SCHEMA_VERSION - 1}" in check["detail"] and "agentos backup" in check["detail"]
    assert "agentos init" in check["detail"]
    # follow the advice: the backup is taken before any migration, so it holds the old schema
    backup = Path(_j(cli(["backup", "--json"]))["path"])
    for path in (backup, paths.db_path()):
        con = sqlite3.connect(path)
        assert db.current_version(con) == db.SCHEMA_VERSION - 1, path
        con.close()
    cli(["init"])  # then the migration runs and doctor is satisfied
    check = next(c for c in _j(cli(["doctor", "--json"]))["checks"] if c["name"] == "schema_version")
    assert check == {"name": "schema_version", "status": "VERIFIED", "detail": str(db.SCHEMA_VERSION)}


def test_doctor_refuses_a_database_newer_than_this_agentos(cli, home):
    cli(["init"])
    con = sqlite3.connect(paths.db_path())
    con.execute("INSERT INTO schema_migrations VALUES (?, '2030-01-01T00:00:00Z')", (db.SCHEMA_VERSION + 1,))
    con.commit()
    con.close()
    code, out, err = cli(["doctor", "--json"])
    assert code == 5 and "Traceback" not in err  # the same exit code every other command gives it
    check = next(c for c in json.loads(out)["checks"] if c["name"] == "schema_version")
    assert check["status"] == "UNSUPPORTED" and "newer than this AgentOS" in check["detail"]
    assert cli(["status", "--json"])[0] == 5


# --- settings show ---------------------------------------------------------------------------------------

def test_settings_show_lists_each_setting_with_its_command_and_hides_the_pin(cli, home, owner):
    cli(["init"])
    conn = db.connect()
    governance.set_owner_pin(conn, "4321-test", owner, "t")
    db.put_setting(conn, "limits.max_concurrent", 3)
    db.put_setting(conn, "breaker.floor", 0.5)
    db.put_setting(conn, "policy.retry_limit", 2)
    db.put_setting(conn, "left.by.hand", "x")
    conn.execute("INSERT INTO settings(key, value) VALUES ('typed.by.hand', 'not json {')")
    conn.close()
    rows = {s["key"]: s for s in _j(cli(["settings", "show", "--json"]))["settings"]}
    pin = rows["governance.owner_pin"]
    assert pin == {"key": "governance.owner_pin", "value": "(set, not shown)", "changed_by": "agentos owner pin",
                   "owner_needed": "always"}
    assert "salt" not in json.dumps(rows) and "scrypt" not in json.dumps(rows)
    assert rows["limits.max_concurrent"] == {"key": "limits.max_concurrent", "value": 3,
                                             "changed_by": "agentos limits set", "owner_needed": "to raise a limit"}
    assert rows["breaker.floor"]["changed_by"] == "agentos health breaker"
    assert rows["breaker.floor"]["owner_needed"] == "to make the breaker milder"
    assert rows["policy.retry_limit"]["changed_by"] == "agentos improve decide"
    assert rows["policy.retry_limit"]["owner_needed"].startswith("no:")
    assert rows["left.by.hand"]["changed_by"].startswith("no AgentOS command")
    assert rows["left.by.hand"]["owner_needed"].startswith("unknown")
    bad = rows["typed.by.hand"]  # shown as stored, with the problem named, never a traceback
    assert bad["value"] == "not json {" and "not valid JSON" in bad["problem"]
    code, out, err = cli(["settings", "show"])
    assert code == 0 and "Traceback" not in err and "typed.by.hand" in out


def test_the_owner_rule_settings_show_states_is_the_one_the_commands_enforce(seeded, project):
    """`settings show` says when changing a setting needs the owner; the commands behind it agree."""
    from agentos import governor, health

    governor.set_limit(seeded, "max_concurrent", 1, "t")  # lowering a limit: nobody needed
    with pytest.raises(PolicyDenied):
        governor.set_limit(seeded, "max_concurrent", 5, "t")  # "to raise a limit"
    governor.set_project_limit(seeded, project.id, "max_concurrent", 1, "t")
    with pytest.raises(PolicyDenied):
        governor.set_project_limit(seeded, project.id, "max_concurrent", 2, "t")  # "to raise a project limit"
    governance.emergency_stop(seeded, "t", "test")  # "anyone may engage it"
    with pytest.raises(PolicyDenied):
        governance.lift_stop(seeded, "t", None)  # "to lift the stop"
    window = health.breaker_settings(seeded)["window"]
    with pytest.raises(PolicyDenied):
        health.set_breaker(seeded, "t", window=window + 10)  # "to make the breaker milder"


def test_every_settings_owner_names_a_real_command(cli):
    from agentos.policy_log import SETTING_OWNERS

    cli_md = (ROOT / "docs" / "CLI.md").read_text(encoding="utf-8")
    for _prefix, command, _owner in SETTING_OWNERS:
        if command.startswith("agentos "):
            assert f"`{command}`" in cli_md, command


# --- retention empties old evidence output, keeps what proves it -----------------------------------------

def test_retention_empties_old_evidence_output_but_keeps_its_proof(seeded, project, owner):
    old = add_evidence(seeded, project.id)
    new = add_evidence(seeded, project.id, exit_code=1)
    seeded.execute("UPDATE evidence SET finished_at='2000-01-01T00:00:00Z' WHERE id=?", (old,))
    before = dict(seeded.execute("SELECT * FROM evidence WHERE id=?", (old,)).fetchone())
    assert retention.plan(seeded, 90)["would_remove"]["evidence_output"] == 1
    with pytest.raises(PolicyDenied):
        retention.apply(seeded, 90, "t")
    assert seeded.execute("SELECT output_tail FROM evidence WHERE id=?", (old,)).fetchone()[0] == "3 passed"
    assert retention.apply(seeded, 90, "t", owner=owner)["removed"]["evidence_output"] == 1
    after = dict(seeded.execute("SELECT * FROM evidence WHERE id=?", (old,)).fetchone())
    assert after["output_tail"] == evidence.OUTPUT_REMOVED
    assert {k: v for k, v in after.items() if k != "output_tail"} == {
        k: v for k, v in before.items() if k != "output_tail"}  # exit code, hashes, command, HEAD all kept
    assert seeded.execute("SELECT output_tail FROM evidence WHERE id=?", (new,)).fetchone()[0] == "3 passed"
    assert retention.plan(seeded, 90)["would_remove"]["evidence_output"] == 0  # already emptied: not counted


def test_removed_evidence_output_does_not_become_a_failure_pattern(seeded, project, owner):
    """Two unrelated old failures must not turn into one recurring failure once their output is removed."""
    a, b = add_evidence(seeded, project.id, exit_code=1), add_evidence(seeded, project.id, exit_code=1)
    seeded.execute("UPDATE evidence SET output_tail='ImportError: no module named x' WHERE id=?", (a,))
    seeded.execute("UPDATE evidence SET output_tail='AssertionError: 1 != 2' WHERE id=?", (b,))
    seeded.execute("UPDATE evidence SET finished_at='2000-01-01T00:00:00Z'")
    assert intel.failure_patterns(seeded, project.id)["patterns"] == []
    retention.apply(seeded, 90, "t", owner=owner)
    assert intel.failure_patterns(seeded, project.id)["patterns"] == []


# --- data written at every schema version survives the migrations after it ------------------------------

def _value(table_sql: str, col: dict):
    """A value the column accepts: the first choice of a `CHECK (col IN (...))`, else one of its type."""
    m = re.search(rf"\b{re.escape(col['name'])}\b[^,]*?CHECK\s*\(\s*{re.escape(col['name'])}\s+IN\s*\(([^)]*)\)",
                  table_sql, re.IGNORECASE | re.DOTALL)
    if m:
        first = m.group(1).split(",")[0].strip()
        return int(first) if first.lstrip("-").isdigit() else first.strip("'\"")
    kind = (col["type"] or "").upper()
    if "INT" in kind:
        return 0
    if "REAL" in kind or "FLOA" in kind or "NUM" in kind:
        return 0.0
    if col["name"].endswith(("_json", "payload", "data")):
        return "{}"
    return "2026-01-01T00:00:00Z" if col["name"].endswith("_at") else f"seed-{col['name']}"


def _seed_every_table(conn) -> dict[str, int]:
    conn.execute("PRAGMA foreign_keys=OFF")
    seeded, skipped = {}, {}
    for name, sql in conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table'"
                                  " AND name NOT LIKE 'sqlite_%' AND name != 'schema_migrations'").fetchall():
        cols = [dict(zip(("cid", "name", "type", "notnull", "default", "pk"), c, strict=True))
                for c in conn.execute(f"PRAGMA table_info({name})")]
        values = [_value(sql, c) for c in cols]
        try:
            conn.execute(f"INSERT INTO {name}({', '.join(c['name'] for c in cols)}) VALUES"
                         f" ({', '.join('?' * len(cols))})", values)
            seeded[name] = 1
        except sqlite3.DatabaseError as exc:
            skipped[name] = str(exc)
    conn.execute("PRAGMA foreign_keys=ON")
    assert not skipped, f"could not seed: {skipped}"
    return seeded


@pytest.mark.parametrize("version", range(1, db.SCHEMA_VERSION))
def test_rows_written_at_each_schema_version_survive_the_later_migrations(tmp_path, version):
    conn = db.connect(tmp_path / f"v{version}.db")
    _migrate_to(conn, version)
    tables = _seed_every_table(conn)
    assert db.migrate(conn) == db.SCHEMA_VERSION
    for name in tables:
        assert conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0] >= 1, f"{name} lost its row"
    conn.close()


# --- a package whose hash does not match is refused, with no network -----------------------------------

def _wheel(directory: Path) -> Path:
    path = directory / "tamperprobe-1.0-py3-none-any.whl"
    files = {"tamperprobe/__init__.py": b"VALUE = 1\n",
             "tamperprobe-1.0.dist-info/METADATA": b"Metadata-Version: 2.1\nName: tamperprobe\nVersion: 1.0\n",
             "tamperprobe-1.0.dist-info/WHEEL": b"Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\n"
                                                b"Tag: py3-none-any\n"}
    record = "".join(f"{n},sha256={urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b'=').decode()},{len(b)}\n"
                     for n, b in files.items()) + "tamperprobe-1.0.dist-info/RECORD,,\n"
    with zipfile.ZipFile(path, "w") as z:
        for n, b in files.items():
            z.writestr(n, b)
        z.writestr("tamperprobe-1.0.dist-info/RECORD", record)
    return path


def _install(tmp_path: Path, wheels: Path, digest: str) -> subprocess.CompletedProcess:
    req = tmp_path / f"req-{digest[:8]}.txt"
    req.write_text(f"tamperprobe==1.0 --hash=sha256:{digest}\n", encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--find-links", str(wheels),
                           "--require-hashes", "--no-deps", "--target", str(tmp_path / f"t-{digest[:8]}"),
                           "-r", str(req)], capture_output=True, text=True, timeout=300, check=False)


def test_a_package_that_does_not_match_its_locked_hash_is_refused_offline(tmp_path):
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    good = hashlib.sha256(_wheel(wheels).read_bytes()).hexdigest()
    ok = _install(tmp_path, wheels, good)  # the control: the right hash installs, from the local folder only
    assert ok.returncode == 0, ok.stderr
    bad = _install(tmp_path, wheels, "0" * 64)
    assert bad.returncode != 0 and "DO NOT MATCH THE HASHES" in (bad.stdout + bad.stderr)
    assert not (tmp_path / "t-00000000" / "tamperprobe").exists()


# --- the host's model fallback from the command line -----------------------------------------------------

def test_intel_route_with_a_host_picks_the_fallback_its_profile_offers(cli, home, repo, monkeypatch):
    cli(["init"])
    cli(["template", "seed"])
    cli(["project", "activate", str(repo)])
    monkeypatch.chdir(repo)
    task = _j(cli(["task", "add", "small fix", "--risk", "low", "--json"]))["id"]
    (home / "hosts").mkdir(parents=True, exist_ok=True)
    (home / "hosts" / "codex.toml").write_text('[models]\nmedium = "m-model"\n', encoding="utf-8")
    r = _j(cli(["intel", "route", task, "--host", "codex", "--json"]))
    assert r["tier"] == "small" and r["available_tiers"] == ["medium"] and r["selected"] == "medium"
    assert r["availability"] == "small unavailable: fall back to medium"
    r = _j(cli(["intel", "route", task, "--json"]))  # no host: unknown, never guessed
    assert r["available_tiers"] is None and r["availability"].startswith("unknown")


# --- the skill's version history -------------------------------------------------------------------------

def _history_problems(history: dict, version: str, digest: str) -> list[str]:
    problems = []
    if version not in history:
        problems.append(f"version {version} is not in [skill_history]")
    elif history[version] != digest:
        problems.append(f"version {version} is listed with another skill: the skill changed without a new version")
    problems += [f"{v} is not a version" for v in history if not re.fullmatch(r"\d+\.\d+\.\d+", v)]
    problems += [f"{v} has no sha256" for v, h in history.items() if not re.fullmatch(r"[0-9a-f]{64}", h)]
    return problems


def test_each_released_version_is_listed_with_the_skill_it_shipped():
    meta = tomllib.loads((ROOT / "definitions" / "plugin.toml").read_text(encoding="utf-8"))
    skill = (ROOT / "definitions" / "skills" / "agentos" / "SKILL.md").read_text(encoding="utf-8")
    digest = hashlib.sha256(skill.replace("\r\n", "\n").encode()).hexdigest()
    assert _history_problems(meta["skill_history"], meta["version"], digest) == []
    assert meta["skill_history"][meta["version"]] == meta["skill_sha256"]


def test_the_history_check_catches_a_planted_problem():
    h = "a" * 64
    assert _history_problems({"0.2.0": h}, "0.2.0", "b" * 64) == [
        "version 0.2.0 is listed with another skill: the skill changed without a new version"]
    assert _history_problems({"0.1.0": h}, "0.2.0", h) == ["version 0.2.0 is not in [skill_history]"]
    assert _history_problems({"0.2.0": h, "next": "zz"}, "0.2.0", h) == ["next is not a version", "next has no sha256"]


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8",
                          check=False)


def _history_rewrites(now: dict, past: list[tuple[str, dict]]) -> list[str]:
    """Versions an earlier commit listed with one skill that the current history drops or pairs with another."""
    return [f"{version} was {digest[:12]} in {commit[:9]}, now {str(now.get(version))[:12]}"
            for commit, table in past for version, digest in table.items() if now.get(version) != digest]


def test_no_released_version_was_ever_given_another_skill():
    """The current history must agree with the history in every earlier commit, so a released version cannot
    be given a new skill by rewriting its entry along with the skill and `skill_sha256`."""
    if _git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        pytest.skip("not a git checkout: there is no history to read")
    if _git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        pytest.fail("a shallow clone hides the history this check reads; run: git fetch --unshallow")
    now = tomllib.loads((ROOT / "definitions" / "plugin.toml").read_text(encoding="utf-8"))["skill_history"]
    past = []
    for commit in _git("log", "--format=%H", "--", "definitions/plugin.toml").stdout.split():
        shown = _git("show", f"{commit}:definitions/plugin.toml")
        if shown.returncode == 0 and (table := tomllib.loads(shown.stdout).get("skill_history")):
            past.append((commit, table))
    assert _history_rewrites(now, past) == []


def test_the_rewrite_check_catches_a_planted_rewrite():
    a, b = "a" * 64, "b" * 64
    past = [("1234567890abc", {"0.1.0": a, "0.2.0": a})]
    assert _history_rewrites({"0.1.0": a, "0.2.0": b}, past) == ["0.2.0 was aaaaaaaaaaaa in 123456789, now bbbbbbbbbbbb"]
    assert _history_rewrites({"0.2.0": a}, past) == ["0.1.0 was aaaaaaaaaaaa in 123456789, now None"]
    assert _history_rewrites({"0.1.0": a, "0.2.0": a, "0.3.0": b}, past) == []  # a new version may be added


# --- generated references match the code -----------------------------------------------------------------

def test_the_committed_api_reference_matches_the_source():
    committed = (ROOT / "docs" / "API.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert committed == apiref.render(), "docs/API.md is stale: run agentos gen docs"


def test_the_api_reference_lists_public_names_and_leaves_out_private_ones():
    text = apiref.render()
    assert "## `agentos.retention`" in text and "- `apply(" in text and "- `plan(" in text
    assert "_cutoff(" not in text and "## `agentos.cli" not in text and "migrations" not in text.split("\n## ")[1]


def test_every_stated_reason_count_matches_the_code():
    count = len(reasons.scan())
    stated = []
    for path in [ROOT / "README.md", ROOT / "reports" / "AUDIT.md", *sorted((ROOT / "docs").glob("*.md"))]:
        stated += [(path.name, int(n)) for n in
                   re.findall(r"\b(\d+) (?:refusal )?reasons\b", path.read_text(encoding="utf-8"))]
    assert stated, "no document states the reason count"
    assert [s for s in stated if s[1] != count] == [], f"the code has {count} reasons"
