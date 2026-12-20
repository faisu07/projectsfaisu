# Text Robustness Lab

How does a small text classifier handle typos? This CPU-only benchmark compares word and character TF-IDF features using the same logistic regression classifier. It reports macro-F1 on clean and corrupted text alongside the compressed size of each trained pipeline.

## Quick start

Use Python 3.10 or later. From the top level of the GitHub checkout, run these commands with the bundled sample data.

```sh
cd text-robustness-lab
python -m pip install -r requirements.txt
python text_lab.py
python text_lab.py --rates 0 0.05 0.15 0.30 --trials 10 --seed 42 --csv results.csv
```

The included TSV files contain 32 training examples and 24 test examples across four topics. They are synthetic examples for trying the program. Use a larger held-out dataset to draw conclusions.

## Use your own data

Create two UTF-8 TSV files with a header row and columns named `label` and `text`. Include every class in both files and keep the same text out of both splits.

```bash
python text_lab.py --train my_train.tsv --test my_test.tsv --csv results.csv
```

## Read the results

Each eligible ASCII word of at least four characters has the specified probability of receiving one adjacent-letter swap. Both models see the same corrupted copy in each trial. The clean row uses one run, and the noisy rows report the mean and standard deviation across corrupted copies of the same test set. Macro-F1 gives every class equal weight. The byte count measures the compressed serialized pipeline. To investigate whether the difference comes from feature type or model size, repeat the comparison with the same feature budget for both models.
