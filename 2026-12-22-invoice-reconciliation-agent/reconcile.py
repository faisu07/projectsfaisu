"""Read-only three-way matching for a batch of USD invoices."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def extract(text):
    for number, block in enumerate(text.strip().split("\n---\n"), 1):
        rows = block.splitlines()
        doc = dict(document=number, lines=[], issues=[])
        try:
            header = re.fullmatch(r"Invoice ([\w-]+) \| Vendor ([\w-]+) \| PO ([\w-]+)", rows[0])
            if not header:
                raise ValueError("invalid header")
            doc["invoice"], doc["vendor"], doc["po"] = header.groups()
            if len(rows) < 3:
                raise ValueError("incomplete document")
            for line, raw in enumerate(rows[1:-1], 2):
                item = re.fullmatch(r"([\w-]+) ([1-9][0-9]*) x ([0-9]+\.[0-9]{2})", raw)
                if not item:
                    raise ValueError(f"invalid item at line {line}")
                sku, qty, price = item.groups()
                doc["lines"].append(dict(line=line, sku=sku, qty=int(qty),
                                         cents=int(price.replace(".", ""))))
            total = re.fullmatch(r"Total USD ([0-9]+\.[0-9]{2})", rows[-1])
            if not total:
                raise ValueError("invalid total")
            doc["total"] = int(total[1].replace(".", ""))
        except ValueError as error:
            doc["issues"].append("parse_error")
            doc["detail"] = str(error)
        yield doc


def index(ledger):
    orders, receipts, seen, vendors = {}, defaultdict(dict), set(), {}
    for po, vendor, sku, qty, price in ledger["orders"]:
        if ((po, sku) in orders or vendors.setdefault(po, vendor) != vendor
                or type(qty) is not int or qty <= 0 or type(price) is not int or price < 0):
            raise ValueError(f"invalid order {po}/{sku}")
        orders[po, sku] = dict(vendor=vendor, qty=qty, cents=price)
    for rid, po, sku, qty in ledger["receipts"]:
        if rid in seen or type(qty) is not int or qty <= 0 or (po, sku) not in orders:
            raise ValueError(f"invalid receipt {rid}")
        seen.add(rid)
        receipts[po, sku][rid] = qty
    return orders, receipts


def reconcile(text, ledger):
    orders, receipts = index(ledger)
    docs = list(extract(text))
    groups = defaultdict(list)
    demand = Counter()
    for doc in docs:
        if "invoice" in doc:
            groups[doc["vendor"], doc["invoice"]].append(doc["document"])
        if not doc["issues"]:
            for item in doc["lines"]:
                demand[doc["po"], item["sku"]] += item["qty"]

    for doc in docs:
        flags = doc["issues"]
        peers = groups.get((doc.get("vendor"), doc.get("invoice")), [])
        if len(peers) > 1:
            flags.append("duplicate_invoice")
            doc["related_documents"] = peers
        if "parse_error" not in flags:
            doc["computed"] = sum(i["qty"] * i["cents"] for i in doc["lines"])
            if doc["computed"] != doc["total"]:
                flags.append("total_mismatch")
            for item in doc["lines"]:
                key = doc["po"], item["sku"]
                order = orders.get(key)
                evidence = receipts[key]
                errors = []
                item.update(order=order, receipts=evidence, batch_qty=demand[key], issues=errors)
                if not order:
                    errors.append("missing_order_line")
                else:
                    if doc["vendor"] != order["vendor"]:
                        errors.append("wrong_vendor")
                    item["variance_cents"] = (item["cents"] - order["cents"]) * item["qty"]
                    if item["variance_cents"]:
                        errors.append("price_mismatch")
                    if demand[key] > order["qty"]:
                        errors.append("over_order")
                    if not evidence:
                        errors.append("missing_receipt")
                    elif demand[key] > sum(evidence.values()):
                        errors.append("over_received_qty")
                flags.extend(e for e in errors if e not in flags)
        doc["status"] = "review" if flags else "matched"
    return docs


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--invoices", type=Path, default=ROOT / "invoices.txt")
    parser.add_argument("--ledger", type=Path, default=ROOT / "ledger.json")
    args = parser.parse_args()
    try:
        report = reconcile(args.invoices.read_text(encoding="utf8"),
                           json.loads(args.ledger.read_text(encoding="utf8")))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    target = Path("report.json")
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    tmp.replace(target)
    for row in report:
        print(row["document"], row.get("invoice", "?"), ", ".join(row["issues"]) or "matched")
    print(sum(r["status"] == "review" for r in report), "for review | report.json")
