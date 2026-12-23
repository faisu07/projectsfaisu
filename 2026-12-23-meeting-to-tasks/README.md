# Meeting-to-Tasks Automation

A launch team needs to know who agreed to what and when. The local board puts incomplete tasks in **Clarify** and complete proposals in **Draft**. Each card preserves the speaker, exact quote and transcript ID for human review. No messages are sent and no external tasks are created.

## Quick start

From a clean repository checkout use Python 3.10+ with its standard library. No setup, model downloads or API keys are needed.

```sh
cd 2026-12-23-meeting-to-tasks
python3 board.py
python3 board.py --answers answers.json
python3 board.py --answers answers.json
python3 -m unittest -v
```

Open `out/board.html` in a browser after the first command that runs Python. Refresh after applying the sample answers. The [initial JSON board](example-board.json) shows the four questions before clarification. Expected console output for the three runs follows.

```text
launch-17/04 update the status page - Who owns this task?
launch-17/05 share the latency chart - What is the due date (YYYY-MM-DD)?
launch-17/07 confirm the on-call rotation - Who owns this task? What is the due date (YYYY-MM-DD)?
6 cards | 3 need clarification | 3 skipped
6 cards | 0 need clarification | 3 skipped
6 cards | 0 need clarification | 3 skipped
```

The test command runs eight checks. The two confirmed runs produced byte-identical HTML and JSON.

## Workflow

1. **Read** the [meeting snapshot](meeting.json). Each turn contains a stable ID, speaker and quote. Use a unique meeting ID and an ISO meeting date. Run another snapshot with `python3 board.py --input meeting.json --out out/preview`.
2. **Extract** explicit commitments such as “I'll” and “Sam will”, plus shared requests beginning “Someone should” or “We need to”. Questions, selected negations and conditional phrases are excluded. A bare weekday means its next occurrence, even when the meeting falls on that weekday. Today and tomorrow use the meeting date.
3. **Clarify** missing owners and uncertain deadlines. For turn 07, “next week” leaves the calendar date open. Ask the team, then record the agreed owner and date alongside the original quote as in [answers.json](answers.json). Confirmations can fill only missing fields. Unknown owners, past dates, altered quotes and conflicting turn IDs halt validation before writing. Review the source and update the confirmation before retrying.
4. **Render** a local HTML board and a machine-readable JSON snapshot with confirmed field names and skipped turn IDs. Review draft cards against their quotes before assigning work. Each run rebuilds one snapshot keyed by meeting and turn. Exact repeats collapse. Keep answers in the input file and pass it on every confirmed run because generated files are replaced.

## Evaluation and limits

[Scenario tests](test_board.py) check all nine turns, including a question, a refusal and a status update. They also cover replay, invalid confirmations, conflicting evidence, year rollover and HTML escaping.

This deterministic English parser prioritizes traceability. It uses no live language model. It assumes one action per turn, simple names and a deadline introduced by “by”. It can miss indirect requests, misunderstand complex negation or duplicate a paraphrase under a different ID. Check skipped turns manually. A matching quote does not detect a changed meeting date or speaker, so review answers after transcript revisions.

The fictional transcript and simulated human confirmations were written for this demo. The original code, tests and samples use the [root MIT license](../LICENSE). No third-party datasets or weights are bundled.
