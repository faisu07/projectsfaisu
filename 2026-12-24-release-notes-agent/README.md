# Release Notes Agent

A pull request promises reports load 80% faster. Its commit only confirms that reports reuse cached totals. This offline workflow holds the claim for review and shows exactly which records disagree.

[Read the sample draft](example/draft.md) · [Inspect the audit](example/audit.json) · [Check the evidence](example/evidence.md)

## Quick start

From a clean repository checkout, use Python 3.10+ with the standard library. No tokens, installations or network access are needed.

```sh
cd 2026-12-24-release-notes-agent
python3 notes.py
python3 -m unittest -v
```

Expected demo output

```text
P71 draft
P72 draft
P73 reverted
P74 unsupported_or_unsafe
P75 internal
P76 draft
P77 duplicate
P78 unmerged
P79 missing_issue
3 draft entries | review out/draft.md
```

The tests should report eight passes. Open the Markdown draft alongside its evidence file. Check the excluded records in out/audit.json before deciding what to publish. The agent only writes local files. Evidence includes internal and rejected material, so keep it with reviewers when using your own inputs.

## How the workflow works

1. Load [snapshot.json](snapshot.json), a fictional order management release with six issues, nine PRs and eight chronological commits. Stable IDs let identical replayed records collapse. Conflicting IDs and forward revert references stop processing before rendering.
2. Walk commits backwards. Each active revert disables an earlier target. Reverting a revert restores the original change. The audit maps disabled records to their active reversals.
3. Join merged PRs to public issues and live commits. A proposed sentence must match a linked commit's reviewer-supplied verified sentence exactly and pass a plain-text character check. A related live commit alone cannot restore a reverted claim.
4. Group by issue category. Combine identical sentences for the same issue and retain every supporting PR and commit link. Record one decision per distinct PR.

## Evaluation and recovery

The [tests](test_notes.py) check all nine decisions and all eleven citation targets. P73 disappears after C07 reverts C03. A test restores it by reversing C07. P77 contributes evidence to P71 without a second bullet.

To try the P74 recovery, copy snapshot.json to revised.json and replace the proposed P74 note with the verified wording from C04. Run `python3 notes.py --input revised.json --out revised`. Expect four draft entries. A reviewer still needs to confirm the actual behavior and rollout status.

## Trade-offs and license

This deterministic workflow uses curated evidence and no live model. Exact matching rejects valid paraphrases and cannot catch a false statement copied into both fields. It assumes complete ordered history, explicit full reversals, one claim per PR and trusted visibility labels. It cannot infer partial code rollbacks or deployment status. The fixture exercises policy decisions and provides no estimate of production accuracy.

The original code, tests, synthetic records and generated examples use the [root MIT license](../LICENSE). No external datasets, dependencies or model weights are bundled.
