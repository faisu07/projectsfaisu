# Search Ranking Lab

A local document search engine and a small benchmark for changing how it ranks matches. Try the same query with equal weights for titles and body text or give titles a higher weight. The index runs in memory using SQLite FTS5.

## Quick start

Use Python 3.10 or later with SQLite FTS5 available. Start from the top level of the GitHub checkout. The demo uses the bundled `data/documents.json` and `data/queries.json` files.

```sh
cd search-ranking-lab
python search_lab.py search "cache invalidation" --ranker standard
python search_lab.py search "cache invalidation" --ranker title
python search_lab.py evaluate --limit 3 --details
```

Both rankers match documents that contain any query token and use BM25 to order the matches. The standard ranker gives the title and body equal weight. The title ranker gives the title a weight of five and keeps the body weight at one. The detail view lists returned and relevant IDs for each query.

## Use your own documents

Copy the JSON structure in the `data` folder. Each document needs a unique `id`, a `title`, and a `body`. Each labeled query needs a `query` string and a list of relevant document IDs.

```bash
python search_lab.py --docs my_docs.json search "your search query"
python search_lab.py --docs my_docs.json evaluate --queries my_queries.json --limit 5
```

## Read the results

- **MRR@k** averages the reciprocal rank of the first relevant hit. Queries with zero relevant hits in the first k results score zero.
- **Recall@k** averages the fraction of known relevant hits found in the first k results.

The sample collection and judgments are synthetic and meant to illustrate the commands. For a larger study, collect more documents and queries, make the judgments before comparing scores, and keep a held-out query set for the final comparison.
