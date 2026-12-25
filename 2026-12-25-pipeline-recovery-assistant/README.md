# Data Pipeline Recovery Assistant

A timeout can conceal a broken input. In run G the source becomes available on retry, but the order rows lack a required column. The assistant stops immediately and records both failures for a reviewer.

[Inspect the final job states, review queue and audit log](example.json)

## Quick start

Use Python 3.10+ with the standard sqlite3 module. From a clean repository checkout run these commands. Each invocation performs one pass, so the second process resumes the first.

```sh
cd 2026-12-25-pipeline-recovery-assistant
python3 recover.py
python3 recover.py
python3 recover.py
python3 recover.py --report
python3 -m unittest -v
```

Expected first three lines with a fresh state.sqlite

```text
attempted 4 recovered 1 pending 2 review 4
attempted 2 recovered 2 pending 0 review 5
attempted 0 recovered 2 pending 0 review 5
```

The report prints the JSON shown in [example.json](example.json). All eight tests should pass. To start another independent demo, append `--db trial.sqlite` to each recovery and report command using an unused database name.

## Workflow

1. **Inspect.** Read [failure logs](failures.jsonl) and snapshot the corresponding [order batches](batches.json). The run ID identifies an immutable incident. Replaying identical records adds no new incident. Conflicting content aborts the pass.
2. **Decide.** Only TIMEOUT and THROTTLED qualify. Free-text messages cannot authorize work. Every other initial failure goes straight to the SQLite review view.
3. **Run.** One invocation retries each pending run once, up to two retries beyond the initial failure. A deterministic fault list simulates source availability. After the simulated faults clear, Python checks columns, nonempty IDs, uniqueness and nonnegative integer cents, then sums the actual local rows.
4. **Checkpoint.** One SQLite transaction persists the pass, including results and audit rows. Attempt zero records intake. Later events capture the observed code, decision and reason. The next process resumes pending work from stored inputs. A failed transaction leaves the previous checkpoint intact.

## Scenario results

| Run | Retries | Outcome |
|---|---:|---|
| A | 1 | Recovered, 1,625 cents |
| B | 2 | Throttled once more, then recovered, 800 cents |
| C | 2 | Persistent timeout reached the limit |
| D and E | 0 each | Schema and quality failures held for review |
| F | 0 | Access denied despite a message suggesting a retry |
| G | 1 | Schema error discovered during recovery |

For G, a reviewer should confirm the missing cents field against the upstream contract. After a verified correction, use a new batch key and run ID for a new incident. Existing review records remain available. The assistant never edits source rows, grants permissions or calls external services.

## Trade-offs and license

The [tests](test_recover.py) cover bounded recovery, duplicate intake, changed inputs, restart, validation and interrupted transactions. The single write lock keeps the sample consistent but serializes work. A crash can repeat pure computation. External writes would need separate idempotency controls. Passes are manually paced with no backoff timer. The audit is a local sequence without timestamps or tamper protection.

This is deterministic automation with simulated source failures and no live model. All logs, order records and expected outcomes are synthetic examples created for this demo. The [root MIT license](../LICENSE) covers the original code, tests and samples. No third-party datasets, weights or packages are required.
