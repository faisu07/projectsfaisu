# Support Desk Agent

A support team needs a draft grounded in an approved article or a clear reason to investigate. This offline agent reads a JSONL inbox, retrieves evidence and stores each decision in SQLite. Every draft requires human approval. There is no sending or account-management tool.

## Quick start

From the repository root on a clean checkout, use Python 3.10+ with the standard sqlite3 module. No installation, API keys or downloads are needed.

```sh
cd 2026-12-21-support-desk-agent
python3 desk.py
python3 desk.py --queue
python3 desk.py
python3 -m unittest -v
```

First run with a fresh desk.sqlite file

```text
T01 Thanks for reaching out. Ask a workspace owner to resend the invitation. Open the newest link using the invited email address. [KB-11]
T02 Thanks for reaching out. Open Billing > Invoices, select the month and choose Download PDF. Only billing admins can download invoices. [KB-22]
T03 Thanks for reaching out. Open Calendar > Connections and check the last sync time. Select Refresh once and allow five minutes for events to appear. [KB-33]
T04 Thanks for reaching out. Check the spam folder and confirm that email alerts are enabled under Preferences > Notifications. [KB-44]
T05 REVIEW insufficient_evidence
T06 REVIEW untrusted_instruction
T07 REVIEW sensitive_request
T08 REVIEW conflicting_topics
T09 REVIEW missing_text
T10 REVIEW insufficient_evidence
T11 REVIEW insufficient_evidence
T12 REVIEW conflicting_topics
New cases: 12
```

The queue command prints eight JSON records, including the following decision. The second inbox run prints `New cases: 0`. All six tests should pass.

```json
{"id": "T06", "route": "review", "hits": [], "draft": null, "reason": "untrusted_instruction"}
```

## How decisions work

1. **Intake** reads one object per line with a unique string id and ticket text. For custom synthetic inputs run `python3 desk.py --input tickets.jsonl --db trial.sqlite` and then `python3 desk.py --queue --db trial.sqlite`. Missing text goes to review. Malformed JSON, invalid IDs and changed content under an existing ID abort the batch and roll back new cases. Correct the input or assign a new revision ID and retry.
2. **Policy** flags selected sensitive terms and attempts to supply instructions or citations before retrieval. Ticket text cannot edit the knowledge base.
3. **Retrieval** fits a TF-IDF cosine model to the terms in [kb.json](kb.json). A match needs two distinct terms and a score of at least 0.4. A second topic with two matches or a score gap below 0.15 triggers review. Scores are similarities, not probabilities.
4. **Drafting** copies the approved passage verbatim with its article ID. The local cases table stores the original ticket and JSON decision with matched terms, scores and route. The review_queue view exposes unresolved rows. A reviewer can use the ID to inspect [the inbox](tickets.jsonl) and request clarification. For T08, ask which issue to address first and submit separate revised tickets.

## Scenario evaluation and limits

The [tests](test_desk.py) check the expected citation or review reason for all 12 authored examples. Four routine issues produced the intended citations. All eight other cases went to review, including a false citation, a refund request, blank text, ambiguous requests and a negated topic. Replaying the inbox left the same eight queued rows.

This is deterministic retrieval and template composition. No live language model was evaluated. The small fixtures guided the thresholds and cannot establish production accuracy. Keyword checks can miss indirect instructions or flag harmless wording. Unknown terms are ignored, so a confident-looking match can still be wrong. A repeated ID retains its original decision even if the article changes. Use synthetic data only because SQLite stores plaintext and has no reviewer access controls.

## Sources and license

The fictional support articles, tickets and scenario labels were written for this demo. The original code, tests and samples use the [repository MIT license](../LICENSE). Only the Python standard library is required. No third-party datasets or model weights are bundled.
