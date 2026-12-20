# Hybrid Search for Technical Docs

A support engineer has an error code. A customer describes the same problem in everyday language. Can both find the same troubleshooting steps without an external search service?

## Quick start

From a clean repository checkout, use Python 3.12 with its standard library. No model downloads, accounts or GPU required.

```sh
cd 2026-12-20-hybrid-technical-search
python3 search.py
python3 -m unittest -v
python3 search.py --benchmark
```

The demo prints these two JSON lines. The tests should report six passes. The final command prints the full report stored in [benchmark.json](benchmark.json), including individual target ranks.

```jsonl
{"query": "EXPORT_TIMEOUT", "status": "candidate", "guide": "EXPORT_TIMEOUT", "title": "Export deadline exceeded", "advice": "Reduce the date range and retry the report export in smaller batches."}
{"query": "Why does my report download keep timing out?", "status": "candidate", "guide": "EXPORT_TIMEOUT", "title": "Export deadline exceeded", "advice": "Reduce the date range and retry the report export in smaller batches."}
```

Try a failed lookup followed by a more specific query with `python3 search.py "xyzzy" "DISK_FULL"`. The first response requests clarification and the second cites the storage guide. Results are suggestions for human review. The program never executes troubleshooting steps.

## Retrieval

All three paths use the same 20 guides, including their IDs, titles and bodies. Shared preprocessing lowercases text, keeps complete error codes alongside their components and removes common words. Each ranker returns only positive scores, breaking ties by guide ID.

- BM25 uses k1 = 1.2 and b = 0.75 with distinct query tokens.
- The local encoder builds a binary word-by-context matrix from [contexts.txt](contexts.txt). Each line groups related terms. Sum normalized word vectors and normalize again for cosine retrieval. This is a small, hand-curated distributional embedding baseline with no pretrained weights. Unknown tokens contribute zero.
- Weighted reciprocal rank fusion adds 1/(60 + BM25 rank) and 2/(60 + embedding rank), counting absent hits as zero. Ranks start at one. For the download question BM25 ranked the export guide fourth and embeddings ranked it first. Equal weighting favored DOWNLOAD_FAILED. The semantic weight was chosen after inspecting this example, so these are development results.

## Measured benchmark

[Queries](queries.tsv) pair eight exact codes with eight paraphrases targeting the same eight guides in the frozen [corpus](guides.tsv). Each query has one relevant guide. Recall is the fraction with that guide in the first ten. MRR averages reciprocal rank, assigning zero for missing or lower-ranked targets. A null rank means the target received no positive score.

| Query type | Count | Method | MRR@10 | Recall@10 |
|---|---:|---|---:|---:|
| Exact | 8 | BM25 | 1.0000 | 1.0000 |
| Exact | 8 | Embeddings | 1.0000 | 1.0000 |
| Exact | 8 | Weighted RRF | 1.0000 | 1.0000 |
| Paraphrase | 8 | BM25 | 0.1562 | 0.2500 |
| Paraphrase | 8 | Embeddings | 0.8750 | 0.8750 |
| Paraphrase | 8 | Weighted RRF | 0.8125 | 0.8750 |

Fusion lost ground to embeddings on “Each callback arrives twice”, moving the duplicate webhook guide from first to second. All three missed “There is no room for another snapshot” because the vocabulary misses the storage sense of room and the tokenizer does not match singular snapshot to snapshots. A positive score alone cannot establish relevance.

The synthetic vocabulary and examples share a domain and were designed together. Scores measure this fixture only. A larger deployment would need independent queries, relevance judgments, confidence calibration and an index to avoid scanning every guide.

## Sources and license

The guides, vocabulary and labeled cases are original synthetic examples written for this demo. The [root MIT license](../LICENSE) covers the original code, tests and sample text. Only Python standard library modules are used. The supplied LinkedIn cover is a separate promotional asset and is unused by the benchmark.
