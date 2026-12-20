"""Offline troubleshooting search with inspectable term-context embeddings."""
import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf8") as stream:
        yield from csv.reader(stream, delimiter="\t")


STOP = set("a an the is are in to for of from my i can does why out and after no".split())


def tokens(text):
    words = re.findall(r"[a-z0-9_]+", text.lower())
    parts = [piece for word in words if "_" in word for piece in word.split("_")]
    return [t for t in words + parts if t not in STOP]


def unit(vector):
    norm = math.hypot(*vector) or 1
    return tuple(x / norm for x in vector)


class Encoder:
    """Fit one coordinate per vocabulary context, then pool word vectors."""
    def __init__(self, lines):
        groups = [set(tokens(line)) for line in lines]
        self.words = {word: unit([int(word in group) for group in groups])
                      for word in set().union(*groups)}
        self.zero = (0,) * len(groups)

    def encode(self, terms):
        vectors = [self.words.get(t, self.zero) for t in terms]
        return unit(list(map(sum, zip(*vectors)))) if vectors else self.zero


def rank(scores):
    return sorted((key for key in scores if scores[key] > 0),
                  key=lambda key: (-scores[key], key))


def fuse(lexical, semantic):
    totals = Counter()
    for weight, items in [(1, lexical), (2, semantic)]:
        for position, key in enumerate(items, 1):
            totals[key] += weight / (60 + position)
    return rank(totals)


class Index:
    def __init__(self):
        self.docs = {key: (title, body) for key, title, body in rows("guides.tsv")}
        self.encoder = Encoder((ROOT / "contexts.txt").read_text().splitlines())
        self.counts, self.vectors = {}, {}
        df = Counter()
        for key, (title, body) in self.docs.items():
            terms = tokens(f"{key} {title} {body}")
            self.counts[key] = Counter(terms)
            df.update(set(terms))
            self.vectors[key] = self.encoder.encode(terms)
        n = len(self.docs)
        self.avg = sum(c.total() for c in self.counts.values()) / n
        self.idf = {t: math.log((n + 1) / (freq + 0.5)) for t, freq in df.items()}

    def search(self, query):
        terms = tokens(query)
        vector = self.encoder.encode(terms)
        lexical, semantic = {}, {}
        for key, counts in self.counts.items():
            length_factor = 1.2 * (0.25 + 0.75 * counts.total() / self.avg)
            lexical[key] = sum(self.idf.get(t, 0) * counts[t] * 2.2 /
                               (counts[t] + length_factor) for t in set(terms))
            semantic[key] = sum(a*b for a, b in zip(vector, self.vectors[key]))
        bm, emb = rank(lexical), rank(semantic)
        return {"bm25": bm, "embedding": emb, "rrf": fuse(bm, emb)}

    def answer(self, query):
        hits = self.search(query)["rrf"]
        if not hits:
            return {"status": "clarify", "prompt": "Provide the error code or feature."}
        key = hits[0]
        title, body = self.docs[key]
        return {"status": "candidate", "guide": key, "title": title, "advice": body}


def metrics(positions):
    top = [p for p in positions if p and p <= 10]
    return {"MRR@10": round(sum(1/p for p in top) / len(positions), 4),
            "Recall@10": round(len(top) / len(positions), 4)}


def evaluate(index):
    cases = []
    for kind, query, gold in rows("queries.tsv"):
        if gold not in index.docs:
            raise ValueError(f"Unknown guide {gold}")
        ranks = {name: hits.index(gold)+1 if gold in hits else None
                 for name, hits in index.search(query).items()}
        cases.append(dict(kind=kind, query=query, gold=gold, ranks=ranks))
    summary = {}
    for kind in sorted({case["kind"] for case in cases}):
        group = [case["ranks"] for case in cases if case["kind"] == kind]
        summary[kind] = {"count": len(group), **{
            name: metrics([row[name] for row in group]) for name in group[0]}}
    return dict(source="Original synthetic guides.tsv, contexts.txt and queries.tsv",
                documents=len(index.docs), summary=summary, cases=cases)


if __name__ == "__main__":
    index = Index()
    if sys.argv[1:] == ["--benchmark"]:
        print(json.dumps(evaluate(index), indent=2))
    else:
        for q in sys.argv[1:] or ["EXPORT_TIMEOUT", "Why does my report download keep timing out?"]:
            print(json.dumps({"query": q, **index.answer(q)}))
