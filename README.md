# CreditLens | Loan default prediction and repayment risk

**Author**  ·  B Mubashshir Alam Khan

[Download the dashboard](https://github.com/shir663/CreditLens/raw/refs/heads/main/Dashboard.html) · [Engineering notes](docs/engineering.md) · [Results](results) · [Reporting guide](bi/README.md)

CreditLens estimates the chance of a default within 12 months. It checks how well a calibrated ensemble ranks applicants with fewer than six months of history, then explains each score with feature contributions. All 18,000 applications are synthetic. This is an educational model with no approval or denial policy.

![Benchmark summary](docs/results.svg)

## Findings from the simulated data

| Application group | Records | Observed defaults | Mean estimate | ROC AUC | Brier score |
|---|---:|---:|---:|---:|---:|
| All files | 2,491 | 18.43% | 17.83% | 0.786 | 0.124 |
| Limited history | 587 | 17.55% | 17.44% | 0.743 | 0.125 |
| Established | 1,904 | 18.70% | 17.95% | 0.796 | 0.123 |

Average precision was 0.471. The mean prediction for limited-history applications was close to the observed rate, yet ranking was weaker than for established files. Group averages alone can hide individual errors.

## Explore the dashboard

Download Dashboard.html and open it in a modern browser with JavaScript enabled. All data and charts are embedded, so the file works offline. Switch credit history groups and select an application. Read each contribution relative to the baseline and examine how estimated risk compares with observed defaults. The Power BI project and DAX measures are in [bi](bi).

## Reproduce the analysis

Use Python 3.11–3.13 in a fresh virtual environment. The reference run used Python 3.13. From the repository root, run the following commands.

```sh
python -m pip install -r requirements.txt
python pipeline.py
python -m unittest -v
python build.py
python pipeline.py --score example.csv --out scores.csv
python build_bi.py
```

The pipeline regenerates the synthetic inputs and result files. The dashboard build embeds results/data.json into the layout and scripts in dashboard/. Use [example.csv](example.csv) as the scoring schema. The saved files under results contain the two tree models, calibration coefficients and [held-out predictions](results/holdout.csv). The repayment_proxy field equals one minus probability of default. A loan can stay current while carrying an outstanding balance, so this proxy cannot measure full repayment.
