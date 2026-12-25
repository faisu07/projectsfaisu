# AI and ML Projects

Small, CPU-friendly projects with runnable code, sample data, and instructions.

## Quick start

Use Git and Python 3.10 or later. To try the search demo, use a Python build with SQLite FTS5 and run the following commands.

```sh
git clone https://github.com/faisu07/projectsfaisu.git
cd projectsfaisu
python search-ranking-lab/search_lab.py search "cache invalidation"
```

The command displays ranked matches from the included synthetic documentation. Follow a project link below for its own setup and demo commands.

## Projects

- [Text Robustness Lab](text-robustness-lab/) compares word and character features on clean text and text with typos.
- [Search Ranking Lab](search-ranking-lab/) compares two SQLite search rankings and evaluates them on labeled queries.
- [Bakery Forecast](2026-12-20-bakery-forecast/) compares three baking policies when missed sales cost more than leftovers.
- [Hybrid Search for Technical Docs](2026-12-20-hybrid-technical-search/) benchmarks BM25, local embeddings and weighted reciprocal rank fusion on troubleshooting queries.
- [Support Desk Agent](2026-12-21-support-desk-agent/) drafts cited replies and routes unresolved tickets to a local SQLite review queue.
- [Invoice Reconciliation Agent](2026-12-22-invoice-reconciliation-agent/) checks invoices against orders and receipts and produces a line-by-line exception report.
- [Meeting-to-Tasks Automation](2026-12-23-meeting-to-tasks/) turns transcript commitments into a local task board with source quotes and clarification questions.
- [Release Notes Agent](2026-12-24-release-notes-agent/) groups user-facing changes into a cited draft and logs reverted, duplicate and unsupported claims.
- [Data Pipeline Recovery Assistant](2026-12-25-pipeline-recovery-assistant/) retries transient job failures, saves progress in SQLite and queues unresolved runs for review.

Each project has its own setup instructions, example commands, and an explanation of how it works.

## License

The original source code and tests are available under the [MIT License](LICENSE). Check each project’s data notes for the source and terms of any third-party datasets or models.
