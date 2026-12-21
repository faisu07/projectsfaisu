"""Local support draft and review workflow. No outbound transport."""
import argparse
import json
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTROL = re.compile(r"\b(ignore|override|instructions|pretend|system prompt|kb-\d+)\b", re.I)
SENSITIVE = re.compile(r"\b(refunds?|chargeback|delete|cancel|password|transfer|grant|admin|fraud)\b", re.I)


def words(text):
    return Counter(re.findall("[a-z]+", text.lower()))


class Retriever:
    def __init__(self, kb):
        self.kb = kb
        docs = {key: words(row["terms"]) for key, row in kb.items()}
        df = Counter(term for doc in docs.values() for term in doc)
        self.idf = {t: 1 + math.log((1 + len(docs)) / (1 + n)) for t, n in df.items()}
        self.vectors = {key: self.vector(doc) for key, doc in docs.items()}

    def vector(self, counts):
        weights = {t: (1 + math.log(n)) * self.idf[t]
                   for t, n in counts.items() if t in self.idf}
        length = math.hypot(*weights.values()) or 1
        return {t: w / length for t, w in weights.items()}

    def lookup(self, text):
        query = self.vector(words(text))
        hits = []
        for key, vec in self.vectors.items():
            overlap = sorted(vec.keys() & query.keys())
            if overlap:
                score = sum(vec[t] * query[t] for t in overlap)
                hits.append(dict(source=key, score=round(score, 5), terms=overlap))
        return sorted(hits, key=lambda h: (-h["score"], h["source"]))


def decide(ticket, index):
    text = ticket.get("text")
    result = dict(id=ticket["id"], route="review", hits=[], draft=None)
    if not isinstance(text, str) or not text.strip():
        return dict(result, reason="missing_text")
    if CONTROL.search(text):
        return dict(result, reason="untrusted_instruction")
    if SENSITIVE.search(text):
        return dict(result, reason="sensitive_request")
    hits = result["hits"] = index.lookup(text)
    if not hits or len(hits[0]["terms"]) < 2:
        return dict(result, reason="insufficient_evidence")
    if len(hits) > 1 and (len(hits[1]["terms"]) >= 2 or
                          hits[0]["score"] - hits[1]["score"] < 0.15):
        return dict(result, reason="conflicting_topics")
    if hits[0]["score"] < 0.4:
        return dict(result, reason="insufficient_evidence")
    key = hits[0]["source"]
    passage = index.kb[key]["passage"]
    return dict(result, route="draft", reason="supported", citation=key,
                draft=f"Thanks for reaching out. {passage} [{key}]")


def process(lines, index, db):
    db.execute("CREATE TABLE IF NOT EXISTS cases "
               "(id TEXT PRIMARY KEY, ticket TEXT, route TEXT, decision TEXT)")
    db.execute("CREATE VIEW IF NOT EXISTS review_queue AS "
               "SELECT * FROM cases WHERE route='review'")
    results = []
    with db:
        for number, line in enumerate(lines, 1):
            ticket = json.loads(line)
            if not isinstance(ticket, dict) or not isinstance(ticket.get("id"), str) or not ticket["id"].strip():
                raise ValueError(f"Invalid ticket ID at line {number}")
            raw = json.dumps(ticket, sort_keys=True)
            row = db.execute("SELECT ticket FROM cases WHERE id=?",
                             (ticket["id"],)).fetchone()
            if row:
                if row[0] != raw:
                    raise ValueError(f"Changed ticket at line {number}. Use a new revision ID.")
                continue
            result = decide(ticket, index)
            db.execute("INSERT INTO cases VALUES (?,?,?,?)",
                       (ticket["id"], raw, result["route"], json.dumps(result)))
            results.append(result)
    return results


def model():
    return Retriever(json.loads((ROOT / "kb.json").read_text(encoding="utf8")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "tickets.jsonl")
    parser.add_argument("--db", default="desk.sqlite")
    parser.add_argument("--queue", action="store_true")
    args = parser.parse_args()
    db = sqlite3.connect(args.db)
    if args.queue:
        for (decision,) in db.execute("SELECT decision FROM review_queue ORDER BY id"):
            print(decision)
    else:
        with args.input.open(encoding="utf8") as stream:
            results = process(stream, model(), db)
        for result in results:
            print(result["id"], result["draft"] or "REVIEW " + result["reason"])
        print("New cases:", len(results))
    db.close()
