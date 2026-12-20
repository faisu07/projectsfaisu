import argparse
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import mean


DATA_DIR = Path(__file__).resolve().parent / "data"
TITLE_WEIGHTS = {"standard": 1.0, "title": 5.0}
TOKEN = re.compile(r"[^\W_]+", flags=re.UNICODE)


def load_rows(path, fields):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{path} must contain a nonempty JSON array.")
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or any(
            not isinstance(row.get(field), str) or not row[field].strip() for field in fields
        ):
            raise ValueError(f"Item {index} in {path} needs nonempty strings for {', '.join(fields)}.")
    return rows


def build_index(db, documents):
    ids = {document["id"] for document in documents}
    if len(ids) != len(documents):
        raise ValueError("Document IDs must be unique.")
    db.execute("CREATE VIRTUAL TABLE documents USING fts5(doc_id UNINDEXED, title, body)")
    db.executemany(
        "INSERT INTO documents (doc_id, title, body) VALUES (:id, :title, :body)",
        documents,
    )
    return ids


def search(db, query, ranker, limit):
    tokens = TOKEN.findall(query.lower())
    expression = " OR ".join(f'"{token}"' for token in dict.fromkeys(tokens))
    if not expression:
        return []
    return db.execute(
        """
        SELECT doc_id, title, snippet(documents, 2, '', '', ' ... ', 18) AS excerpt
        FROM documents
        WHERE documents MATCH ?
        ORDER BY bm25(documents, 0.0, ?, 1.0), doc_id
        LIMIT ?
        """,
        (expression, TITLE_WEIGHTS[ranker], limit),
    ).fetchall()


def evaluate(db, queries, document_ids, limit, details):
    queries_with_judgments = []
    for row in queries:
        ids = row.get("relevant")
        if not isinstance(ids, list) or not ids or any(
            not isinstance(doc_id, str) or doc_id not in document_ids for doc_id in ids
        ):
            raise ValueError(f"Query {row['query']!r} needs a list of known relevant document IDs.")
        queries_with_judgments.append((row["query"], set(ids)))

    print(f"{'Ranker':<10}  {'MRR@' + str(limit):>8}  {'Recall@' + str(limit):>8}")
    detail_rows = []
    for ranker in TITLE_WEIGHTS:
        reciprocal_ranks, recalls = [], []
        for query, relevant in queries_with_judgments:
            matches = search(db, query, ranker, limit)
            ranks = [i for i, match in enumerate(matches, start=1) if match["doc_id"] in relevant]
            reciprocal_ranks.append(1 / ranks[0] if ranks else 0)
            recalls.append(len(ranks) / len(relevant))
            if details:
                result_ids = ", ".join(match["doc_id"] for match in matches) or "(none)"
                detail_rows.append(
                    f"{ranker:<10}  {query} -> {result_ids} | relevant: {', '.join(sorted(relevant))}"
                )
        print(f"{ranker:<10}  {mean(reciprocal_ranks):>8.3f}  {mean(recalls):>8.3f}")
    if detail_rows:
        print()
        print("\n".join(detail_rows))


def main():
    parser = argparse.ArgumentParser(description="Search a local document collection and compare rankers.")
    parser.add_argument("--docs", type=Path, default=DATA_DIR / "documents.json")
    commands = parser.add_subparsers(dest="command", required=True)
    search_command = commands.add_parser("search", help="Find documents for a query.")
    search_command.add_argument("query")
    search_command.add_argument("--ranker", choices=TITLE_WEIGHTS, default="standard")
    search_command.add_argument("--limit", type=int, default=5)
    evaluate_command = commands.add_parser("evaluate", help="Score both rankers on labeled queries.")
    evaluate_command.add_argument("--queries", type=Path, default=DATA_DIR / "queries.json")
    evaluate_command.add_argument("--limit", type=int, default=3)
    evaluate_command.add_argument("--details", action="store_true")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1.")

    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.row_factory = sqlite3.Row
            documents = load_rows(args.docs, ("id", "title", "body"))
            document_ids = build_index(db, documents)
            if args.command == "search":
                matches = search(db, args.query, args.ranker, args.limit)
                for position, match in enumerate(matches, start=1):
                    print(f"{position}. {match['title']} [{match['doc_id']}]")
                    print(f"   {match['excerpt']}")
                if not matches:
                    print("No matching documents.")
            else:
                queries = load_rows(args.queries, ("query",))
                evaluate(db, queries, document_ids, args.limit, args.details)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
