# CreditLens reporting guide

## Power BI

1. Keep the entire bi directory together. Open **CreditLens.pbip** in a recent version of Power BI Desktop with project support and the enhanced report format enabled.
2. Refresh the imported table and inspect the report. The Facts query reads an embedded CSV snapshot of [the source](../results/holdout.csv). It has no machine-specific paths or live connections.
3. Inspect the measures in [measures.dax](measures.dax). The source of truth for the report configuration is [report.json](report.json).
4. After regenerating the results, run `python build_bi.py` from the repository root. Reopen the project and refresh. Save manual changes separately before rebuilding the generated definitions.

The report and project definitions were checked against their published JSON schemas. Desktop rendering and DAX execution still need verification in Power BI Desktop.
