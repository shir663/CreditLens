# CreditLens engineering notes

## Data and time

The generator models 84 application months. SQLite computes payment behavior in [features.sql](../features.sql). Months 0–35 train CatBoost and XGBoost. Months 48–59 fit a logistic regression on their raw scores. Months 72–83 test the ensemble. Two unused twelve-month gaps let outcomes mature before the next stage. The sample assumes full follow-up through the final outcome window.

## Input fields

| Field | Meaning |
|---|---|
| application | Record identifier, excluded from learning |
| debt_ratio | Existing debt obligations as an income share |
| cash_buffer | Reserve coverage |
| income_volatility | Income variation indicator |
| requested_ratio | Requested loan relative to income |
| history_months | Observed credit history |
| late_rate | Late count divided by up to twelve observed months |
| utilization | Share of available credit used |
| recent_inquiries | Recent inquiry count |
| thin_file | One for fewer than six months of history |

An unavailable payment history and a measured zero late rate have different meanings. SQL leaves the short-history late rate missing. Both tree models handle missing values. Validation enforces coherent history flags and numeric ranges. The target and application identifier never enter the fitted feature matrix.

## Explanation check

The logistic combination has an intercept and two weights. CatBoost ShapValues and XGBoost pred_contribs decompose each margin. Scaling each decomposition by its learned weight and adding the intercept to the combined baseline yields a decomposition of the final log odds. Applying the sigmoid to the sum must reproduce the reported probability.

The tests reload both fitted models and compare 20 CSV predictions against the saved holdout. They also check explanation additivity, missing history, invalid ratios and the maturity gaps. The observed ROC AUC difference across groups warrants follow-up on larger, independently collected data. These synthetic results do not establish fairness, stability or suitability for lending.
