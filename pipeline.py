"""Estimate a simulated 12-month default probability from application-time history."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from catboost import CatBoostClassifier, Pool
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
FIELDS = [
    "debt_ratio",
    "cash_buffer",
    "income_volatility",
    "requested_ratio",
    "history_months",
    "late_rate",
    "utilization",
    "recent_inquiries",
    "thin_file",
]


def applications(n=18000):
    rng = np.random.default_rng(98)
    month = rng.integers(0, 84, n)
    debt = rng.beta(2, 4, n)
    buffer = rng.gamma(2, 1.2, n)
    vol = rng.beta(2, 6, n)
    ratio = rng.uniform(0.15, 2.1, n)
    thin = rng.random(n) < 0.24
    history = np.where(thin, rng.integers(0, 6, n), rng.integers(6, 98, n))
    utilization = rng.beta(2, 2, n)
    inquiries = rng.poisson(1.3, n)
    stress = 1.7 * debt + vol - 0.2 * buffer + rng.normal(0, 0.75, n)
    late = rng.binomial(history.clip(max=12), expit(-3.2 + stress))
    # Simulate a future event. Recent payment records are unavailable for new files.
    rate = late / np.maximum(history.clip(max=12), 1)
    logit = (
        -4.3
        + 1.6 * debt
        + 0.68 * ratio
        + 1.7 * vol
        - 0.37 * buffer
        + 1.55 * utilization
        + 0.15 * inquiries
        + 2.5 * rate
        + 0.35 * stress
        + 0.65 * (debt > 0.53) * (ratio > 1.1)
        + 0.003 * month
    )
    y = rng.binomial(1, expit(logit))
    raw = pd.DataFrame(
        dict(
            application=np.arange(1, n + 1),
            month=month,
            debt_ratio=debt,
            cash_buffer=buffer,
            income_volatility=vol,
            requested_ratio=ratio,
            history_months=history,
            late_count=late,
            utilization=np.where(thin, np.nan, utilization),
            recent_inquiries=inquiries,
            default_12m=y,
        )
    )
    with closing(sqlite3.connect(":memory:")) as db:
        raw.to_sql("applications", db, index=False)
        return pd.read_sql_query((ROOT / "features.sql").read_text(), db)


def check(df):
    x = df[FIELDS].apply(pd.to_numeric, errors="raise")
    mandatory = [k for k in FIELDS if k not in ("late_rate", "utilization")]
    if (
        x.empty
        or x[mandatory].isna().any().any()
        or np.isinf(x).any().any()
        or (x < 0).any().any()
    ):
        raise ValueError("Missing or invalid application measurements")
    if (
        (x[["debt_ratio", "income_volatility", "late_rate", "utilization"]] > 1)
        .any()
        .any()
    ):
        raise ValueError("Fraction fields must lie in [0,1]")
    if not (x.thin_file == (x.history_months < 6).astype(int)).all():
        raise ValueError("History and thin-file flag disagree")
    if x.loc[x.thin_file == 0, ["utilization", "late_rate"]].isna().any().any():
        raise ValueError("Established accounts need payment history")
    if x.loc[x.thin_file == 1, ["utilization", "late_rate"]].notna().any().any():
        raise ValueError("Thin files require blank payment fields")
    if (x[["recent_inquiries", "history_months"]] % 1 != 0).any().any():
        raise ValueError("Counts must be integers")
    return x


def margins(models, x):
    cat, boost = models
    return np.column_stack(
        [
            cat.predict(x, prediction_type="RawFormulaVal"),
            boost.predict(x, output_margin=True),
        ]
    )


def evaluate(y, p):
    return dict(
        n=len(y),
        default_rate=float(np.mean(y)),
        mean_prediction=float(p.mean()),
        auc=float(roc_auc_score(y, p)),
        ap=float(average_precision_score(y, p)),
        brier=float(brier_score_loss(y, p)),
    )


def explain(models, cal, x):
    # Both libraries return exact additive TreeSHAP contributions on their margins.
    a = models[0].get_feature_importance(Pool(x), type="ShapValues", thread_count=2)
    b = models[1].get_booster().predict(xgb.DMatrix(x), pred_contribs=True)
    terms = a * cal["weights"][0] + b * cal["weights"][1]
    terms[:, -1] += cal["intercept"]
    p = expit(margins(models, x) @ cal["weights"] + cal["intercept"])
    np.testing.assert_allclose(expit(terms.sum(1)), p, atol=1e-5)
    return p, terms


def score(models, cal, df):
    x = check(df)
    p, terms = explain(models, cal, x)
    result = x.copy()
    result.insert(
        0,
        "application",
        df["application"] if "application" in df else np.arange(len(df)),
    )
    result["pd_12m"] = p
    result["repayment_proxy"] = 1 - p
    for j, k in enumerate(FIELDS + ["baseline"]):
        result["shap_" + k] = terms[:, j]
    return result


def run():
    OUT.mkdir(exist_ok=True)
    df = applications()
    # Outcomes must have matured before the next evaluation window starts.
    train = df[df.month < 36]
    val = df[df.month.between(48, 59)]
    test = df[df.month >= 72]
    models = [
        CatBoostClassifier(
            iterations=145,
            depth=5,
            learning_rate=0.055,
            l2_leaf_reg=5,
            random_seed=14,
            thread_count=2,
            allow_writing_files=False,
            verbose=False,
        ),
        xgb.XGBClassifier(
            n_estimators=135,
            max_depth=4,
            learning_rate=0.048,
            min_child_weight=10,
            reg_lambda=4,
            random_state=14,
            n_jobs=2,
        ),
    ]
    for model in models:
        model.fit(check(train), train.default_12m)
    lr = LogisticRegression(C=0.3).fit(margins(models, check(val)), val.default_12m)
    cal = {"weights": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0])}
    models[0].save_model(str(OUT / "cat.cbm"))
    models[1].save_model(OUT / "boost.ubj")
    (OUT / "calibration.json").write_text(json.dumps(cal))
    results = score(models, cal, test)
    results["actual"] = test.default_12m
    y = test.default_12m.to_numpy()
    p = results.pd_12m.to_numpy()
    metrics = {
        label: evaluate(y[mask], p[mask])
        for label, mask in {
            "All files": np.ones(len(y), bool),
            "Limited history": test.thin_file.to_numpy() == 1,
            "Established": test.thin_file.to_numpy() == 0,
        }.items()
    }
    for i, name in enumerate(["CatBoost", "XGBoost"]):
        metrics[name] = evaluate(y, expit(margins(models, check(test))[:, i]))
    metrics["constant_brier"] = float(
        brier_score_loss(y, np.full(len(y), train.default_12m.mean()))
    )
    data = dict(
        metrics=metrics,
        fields=FIELDS,
        calibration=cal,
        partitions=list(map(len, [train, val, test])),
        rows=json.loads(results.round(7).to_json(orient="records")),
    )
    results.to_csv(OUT / "holdout.csv", index=False)
    test[["application"] + FIELDS].head(20).to_csv(ROOT / "example.csv", index=False)
    (OUT / "data.json").write_text(json.dumps(data, allow_nan=False))
    print(metrics)


def predict(path):
    cat = CatBoostClassifier()
    cat.load_model(str(OUT / "cat.cbm"))
    boost = xgb.XGBClassifier(n_jobs=2)
    boost.load_model(OUT / "boost.ubj")
    return score(
        [cat, boost],
        json.loads((OUT / "calibration.json").read_text()),
        pd.read_csv(path),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", type=Path)
    parser.add_argument("--out", type=Path, default=Path("predictions.csv"))
    args = parser.parse_args()
    if args.score:
        if args.out.resolve() == args.score.resolve():
            parser.error("Use a separate output file")
        predict(args.score).to_csv(args.out, index=False)
    else:
        run()
