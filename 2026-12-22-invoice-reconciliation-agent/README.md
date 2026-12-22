# Invoice Reconciliation Agent

Two invoices each bill for one desk. Purchasing ordered two, but receiving logged just one. Checking each invoice in isolation would miss the conflict. This local workflow checks the whole batch and sends both documents to a human reviewer.

## Quick start

From a clean repository checkout use Python 3.10+ with the standard library. No downloads, credentials or network access are needed.

```sh
cd 2026-12-22-invoice-reconciliation-agent
python3 reconcile.py
python3 -m unittest -v
```

Expected demo output followed by eight passing tests

```text
1 A101 matched
2 A102 price_mismatch
3 A103 missing_receipt
4 A104 missing_order_line
5 A105 duplicate_invoice, over_order, over_received_qty
6 A105 duplicate_invoice, over_order, over_received_qty
7 A106 total_mismatch
8 A107 over_received_qty
9 A108 over_received_qty
10 A109 parse_error
9 for review | report.json
```

Open the generated `report.json` or inspect the [verified sample report](example-report.json). Each entry carries the document position, parsed identifiers, decision and reasons. For A102, line 2 charges 900 cents per case against 850 on P11. Receipt R4 confirms two units, so the price difference is 100 cents even though the invoice adds up.

## Workflow and data contract

1. **Extract** from [invoices.txt](invoices.txt). A line containing three hyphens separates documents. Each header identifies the invoice, vendor and purchase order. Item rows contain SKU, positive whole quantity, x and USD unit price. A declared total closes each document. Source positions start at one within the batch and within each document. Malformed items produce a review record and skip arithmetic for that document.
2. **Validate** [ledger.json](ledger.json). Order tuples contain PO, vendor, SKU, quantity and unit cents. Receipt tuples contain unique receipt line ID, PO, SKU and accepted quantity. Duplicate receipt IDs, unknown receipt lines and conflicting order keys stop the run. Check the exit code because a failed run leaves any previous report in place.
3. **Match** on PO and SKU, check vendor, sum split receipts and compare all parsed demand with both ordered and received quantities. Duplicate detection uses vendor and invoice ID. Both copies stay visible and count toward demand, so excess flags can be secondary effects. The report includes receipt IDs, billed and expected prices, signed variance and recomputed totals in integer cents.
4. **Review** every flagged record before acting. The workflow writes a local JSON snapshot and has no payment or ledger write tools. A match means the tested checks passed. It grants no payment authorization.

## Evaluation and recovery

The tests specify the exact reason lists for all ten synthetic documents. One matched and nine needed investigation. The suite also checks replayed receipts, vendor boundaries, repeated SKUs and a one-cent discrepancy. It simulates a late second desk receipt, which clears A107 and A108. Correcting the unreadable quantity in A109 to one clears its extraction error.

To replay a correction, copy the inputs, confirm the missing value against a trusted source, edit the copy and run `python3 reconcile.py --invoices corrected.txt --ledger ledger.json` from this directory. Reruns replace the local report. Preserve prior snapshots separately if needed.

## Scope and license

This is deterministic automation for a fixed text layout. It uses no OCR or language model. Exact IDs and cents make the decisions reproducible but exclude fuzzy vendor names, taxes, credits, tolerances and currency conversion. Each run assumes a complete batch with no previously consumed receipts. Unparseable quantities cannot contribute to aggregate demand. The examples are deliberately exception-heavy and do not estimate production error rates.

The original Python code, tests, fictional invoice documents, ledger and example output were created for this demo and use the [root MIT license](../LICENSE). No third-party data or weights are bundled.
