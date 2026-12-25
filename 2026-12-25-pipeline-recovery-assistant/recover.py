"""One bounded recovery pass over a local order pipeline."""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRANSIENT = {"TIMEOUT", "THROTTLED"}
LIMIT = 2


def load():
    logs = (ROOT / "failures.jsonl").read_text().splitlines()
    return [json.loads(line) for line in logs], json.loads((ROOT / "batches.json").read_text())


def aggregate(batch, attempt):
    """Replay source availability, then actually validate and sum the orders."""
    if attempt <= len(batch["faults"]):
        fault = batch["faults"][attempt - 1]
        if fault not in TRANSIENT:
            raise ValueError("Only transient source faults can be simulated")
        return fault, None
    rows = batch["rows"]
    if any(not isinstance(r, dict) or set(r) != {"id", "cents"} for r in rows):
        return "SCHEMA", None
    if not rows or any(type(r["cents"]) is not int or r["cents"] < 0
                       or not isinstance(r["id"], str) or not r["id"].strip() for r in rows):
        return "QUALITY", None
    if len({r["id"] for r in rows}) != len(rows):
        return "QUALITY", None
    return "OK", sum(r["cents"] for r in rows)


def setup(db):
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(
          run TEXT PRIMARY KEY, source TEXT, state TEXT, attempts INTEGER,
          code TEXT, total_cents INTEGER);
        CREATE TABLE IF NOT EXISTS audit(
          seq INTEGER PRIMARY KEY, run TEXT, attempt INTEGER, code TEXT,
          state TEXT, reason TEXT, UNIQUE(run, attempt));
        CREATE VIEW IF NOT EXISTS review AS
          SELECT jobs.run, jobs.attempts, jobs.code, audit.reason
          FROM jobs JOIN audit ON jobs.run=audit.run AND jobs.attempts=audit.attempt
          WHERE jobs.state='review';
    """)


def route(code, attempt):
    if attempt and code == "OK":
        return "recovered", "validated"
    if code not in TRANSIENT:
        return "review", "manual_check"
    if attempt >= LIMIT:
        return "review", "limit_reached"
    return "pending", "transient"


def tick(db, logs, batches, runner=aggregate):
    """Persist intake and at most one retry per run in one transaction."""
    attempted = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        for log in logs:
            run, batch, code = log["run"], batches[log["batch"]], log["code"]
            if not all(isinstance(x, str) and x.strip() for x in (run, code)):
                raise ValueError("Missing run ID or failure code")
            source = json.dumps([log, batch], sort_keys=True)
            old = db.execute("SELECT source FROM jobs WHERE run=?", (run,)).fetchone()
            if old:
                if source != old["source"]:
                    raise ValueError(f"Changed input for {run}. Use a new run ID.")
                continue
            state, reason = route(code, 0)
            db.execute("INSERT INTO jobs VALUES (?,?,?,0,?,NULL)", (run, source, state, code))
            db.execute("INSERT INTO audit VALUES (NULL,?,0,?,?,?)", (run, code, state, reason))
        pending = db.execute("SELECT * FROM jobs WHERE state='pending' ORDER BY run").fetchall()
        for job in pending:
            run, n = job["run"], job["attempts"] + 1
            batch = json.loads(job["source"])[1]
            code, total = runner(batch, n)
            state, reason = route(code, n)
            db.execute("UPDATE jobs SET state=?, attempts=?, code=?, total_cents=? WHERE run=?",
                       (state, n, code, total, run))
            db.execute("INSERT INTO audit VALUES (NULL,?,?,?,?,?)", (run, n, code, state, reason))
            attempted += 1
    return attempted


def report(db):
    return {name: [dict(row) for row in db.execute(query)] for name, query in {
        "jobs": "SELECT run,state,attempts,code,total_cents FROM jobs ORDER BY run",
        "review": "SELECT * FROM review ORDER BY run",
        "audit": "SELECT * FROM audit ORDER BY seq"
    }.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="state.sqlite")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    db = sqlite3.connect(args.db)
    try:
        setup(db)
        if args.report:
            print(json.dumps(report(db), indent=2))
        else:
            count = tick(db, *load())
            rows = report(db)["jobs"]
            print("attempted", count, *(f"{s} {sum(r['state']==s for r in rows)}"
                                        for s in ("recovered", "pending", "review")))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as error:
        parser.error(str(error))
    finally:
        db.close()
