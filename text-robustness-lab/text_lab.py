import argparse
import csv
import io
import random
import re
import statistics
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline


DATA_DIR = Path(__file__).resolve().parent / "data"
ELIGIBLE_WORD = re.compile(r"\b[A-Za-z]{4,}\b")


def load_examples(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source, delimiter="\t")
        if not {"label", "text"}.issubset(rows.fieldnames or []):
            raise ValueError(f"{path} must have 'label' and 'text' columns.")
        labels, texts = [], []
        for row in rows:
            label = (row["label"] or "").strip()
            sample = (row["text"] or "").strip()
            if not label or not sample:
                raise ValueError(f"{path}, line {rows.line_num}, has an empty label or text.")
            labels.append(label)
            texts.append(sample)
    if not texts:
        raise ValueError(f"{path} has no examples.")
    return texts, labels


def add_typos(samples, rate, seed):
    rng = random.Random(seed)

    def transpose(match):
        word = match.group()
        swaps = [i for i in range(len(word) - 1) if word[i] != word[i + 1]]
        if not swaps or rng.random() >= rate:
            return word
        i = rng.choice(swaps)
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]

    return [ELIGIBLE_WORD.sub(transpose, sample) for sample in samples]


def run_benchmark(train_path, test_path, rates, trials, seed):
    train_texts, train_labels = load_examples(train_path)
    test_texts, test_labels = load_examples(test_path)
    labels = sorted(set(train_labels))
    if len(labels) < 2 or set(test_labels) != set(labels):
        raise ValueError("Use at least two labels and include each label in both splits.")

    feature_sets = {"word": ("word", (1, 2)), "character": ("char", (3, 5))}
    models = {}
    sizes = {}
    for name, (analyzer, ngram_range) in feature_sets.items():
        model = make_pipeline(
            TfidfVectorizer(analyzer=analyzer, ngram_range=ngram_range),
            LogisticRegression(max_iter=1000),
        )
        model.fit(train_texts, train_labels)
        models[name] = model
        with io.BytesIO() as buffer:
            joblib.dump(model, buffer, compress=3)
            sizes[name] = buffer.tell()

    results = []
    for rate in rates:
        scores = {name: [] for name in models}
        for trial in range(1 if rate == 0 else trials):
            inputs = test_texts if rate == 0 else add_typos(test_texts, rate, seed + trial)
            for name, model in models.items():
                prediction = model.predict(inputs)
                scores[name].append(
                    f1_score(test_labels, prediction, labels=labels, average="macro", zero_division=0)
                )
        for name, values in scores.items():
            results.append({
                "features": name,
                "typo_rate": rate,
                "mean_macro_f1": round(statistics.mean(values), 4),
                "trial_sd": round(statistics.pstdev(values), 4),
                "trials": len(values),
                "model_bytes": sizes[name],
            })
    return results


def main():
    parser = argparse.ArgumentParser(description="Benchmark word and character features under typos.")
    parser.add_argument("--train", type=Path, default=DATA_DIR / "train.tsv")
    parser.add_argument("--test", type=Path, default=DATA_DIR / "test.tsv")
    parser.add_argument("--rates", type=float, nargs="+", default=[0, 0.05, 0.15, 0.30])
    parser.add_argument("--trials", type=int, default=5, help="Number of trials per nonzero rate.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--csv", type=Path, help="Write a copy of the results as CSV.")
    args = parser.parse_args()
    if args.trials < 1 or any(not 0 <= rate <= 1 for rate in args.rates):
        parser.error("Use at least one trial and typo rates between 0 and 1.")
    try:
        results = run_benchmark(args.train, args.test, args.rates, args.trials, args.seed)
        if args.csv:
            with args.csv.open("w", encoding="utf-8", newline="") as destination:
                writer = csv.DictWriter(destination, fieldnames=list(results[0]))
                writer.writeheader()
                writer.writerows(results)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))

    print(f"{'Features':<12} {'Typo rate':>9} {'Macro-F1':>9} {'Trial SD':>9} {'Trials':>6} {'Bytes':>8}")
    for row in results:
        print(
            f"{row['features']:<12} {row['typo_rate']:>9.0%} {row['mean_macro_f1']:>9.4f} "
            f"{row['trial_sd']:>9.4f} {row['trials']:>6} {row['model_bytes']:>8,}"
        )


if __name__ == "__main__":
    main()
