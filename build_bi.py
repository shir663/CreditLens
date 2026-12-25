"""Build a path-independent Power BI project from the published CSV extract."""

import base64
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "bi/report.json").read_text(encoding="utf8"))
brand = SPEC["brand"]
BASE = "https://developer.microsoft.com/json-schemas/fabric/"
pb = ROOT / "bi"
report = pb / (brand + ".Report")
definition = report / "definition"
model = pb / (brand + ".SemanticModel")


def write(path, content, schema=None):
    path.parent.mkdir(exist_ok=True, parents=True)
    if schema:
        content = {"$schema": BASE + schema + "/schema.json", **content}
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")


def model_file():
    path = ROOT / "results" / SPEC["file"]
    raw = path.read_bytes()
    names = next(csv.reader(raw.decode("utf-8-sig").splitlines()))
    fields = SPEC["fields"]
    assert set(fields).issubset(names)
    cols = [
        dict(name=k, dataType=v, sourceColumn=k, summarizeBy="none")
        for k, v in fields.items()
    ]
    formats = {"pct": "0.0%", "money": "$#,0.00", "int": "#,0", "float": "#,0.00"}
    measures = [
        dict(name=k, expression=expr, formatString=formats[fmt])
        for k, (expr, fmt) in SPEC["measures"].items()
    ]
    types = {"double": "type number", "int64": "Int64.Type", "string": "type text"}
    pairs = ", ".join(
        '{"' + key + '", ' + types[kind] + "}" for key, kind in fields.items()
    )
    select = ", ".join('"' + key + '"' for key in fields)
    # The snapshot travels with the report. Rebuild after changing the source CSV.
    encoded = base64.b64encode(raw).decode()
    literal = " & ".join(
        '"' + encoded[i : i + 12000] + '"' for i in range(0, len(encoded), 12000)
    )
    m = [
        "let",
        "    Bytes = Binary.FromText(" + literal + ", BinaryEncoding.Base64),",
        '    Source = Csv.Document(Bytes, [Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),',
        "    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),",
        "    Fields = Table.SelectColumns(Headers,{" + select + "}),",
        "    Typed = Table.TransformColumnTypes(Fields,{" + pairs + '},"en-US")',
        "in",
        "    Typed",
    ]
    table = dict(
        name="Facts",
        columns=cols,
        measures=measures,
        partitions=[
            dict(name="Facts", mode="import", source={"type": "m", "expression": m})
        ],
    )
    write(
        model / "model.bim",
        dict(
            name=brand,
            compatibilityLevel=1550,
            model=dict(
                culture="en-US",
                defaultPowerBIDataSourceVersion="powerBI_V3",
                tables=[table],
            ),
        ),
    )
    write(
        model / "definition.pbism",
        dict(version="1.0"),
        "item/semanticModel/definitionProperties/1.0.0",
    )
    (pb / "measures.dax").write_text(
        "\n\n".join(v["name"] + " = " + v["expression"] for v in measures) + "\n",
        encoding="utf8",
    )


def projection(prop):
    kind = "Measure" if prop in SPEC["measures"] else "Column"
    assert kind == "Measure" or prop in SPEC["fields"]
    return {
        "field": {
            kind: {"Expression": {"SourceRef": {"Entity": "Facts"}}, "Property": prop}
        },
        "queryRef": "Facts." + prop,
        "nativeQueryRef": prop,
    }


def chart(page, idx, typ, fields, position):
    vid = hashlib.sha1((brand + str(idx)).encode()).hexdigest()[:20]
    x, y, width, height = position
    state = {k: {"projections": [projection(x) for x in v]} for k, v in fields.items()}
    write(
        page / "visuals" / vid / "visual.json",
        {
            "name": vid,
            "position": dict(x=x, y=y, z=idx, width=width, height=height, tabOrder=idx),
            "visual": dict(
                visualType=typ,
                query={"queryState": state},
                drillFilterOtherVisuals=True,
            ),
        },
        "item/report/definition/visualContainer/2.1.0",
    )


def build():
    model_file()
    write(
        pb / (brand + ".pbip"),
        dict(
            version="1.0",
            artifacts=[{"report": {"path": report.name}}],
            settings={"enableAutoRecovery": True},
        ),
        "pbip/pbipProperties/1.0.0",
    )
    write(
        report / "definition.pbir",
        dict(version="4.0", datasetReference={"byPath": {"path": "../" + model.name}}),
        "item/report/definitionProperties/2.0.0",
    )
    write(
        definition / "version.json",
        dict(version="2.0.0"),
        "item/report/definition/versionMetadata/1.0.0",
    )
    write(
        definition / "report.json",
        dict(themeCollection={}),
        "item/report/definition/report/2.0.0",
    )
    name = "ReportSection" + brand
    page = definition / "pages" / name
    write(
        page.parent / "pages.json",
        dict(pageOrder=[name], activePageName=name),
        "item/report/definition/pagesMetadata/1.0.0",
    )
    write(
        page / "page.json",
        dict(
            name=name,
            displayName=SPEC["title"] + " (simulation)",
            displayOption="FitToPage",
            height=780,
            width=1280,
        ),
        "item/report/definition/page/2.0.0",
    )
    for i, key in enumerate(list(SPEC["measures"])[:4]):
        chart(page, i, "card", {"Data": [key]}, (16 + i * 316, 16, 302, 120))
    for j, (dim, metric) in enumerate(SPEC["charts"]):
        chart(
            page,
            4 + j,
            "clusteredColumnChart",
            {"Category": [dim], "Y": [metric]},
            (16 + j * 630, 155, 610, 295),
        )
    chart(
        page,
        6,
        "tableEx",
        {"Values": SPEC["dimensions"] + list(SPEC["measures"])},
        (16, 470, 1245, 285),
    )


if __name__ == "__main__":
    build()
