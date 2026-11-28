"""Amazon segment profitability: AWS vs retail. Builds SQL outputs, charts and the Excel model.

Run from the repository root:  python python/build.py
All amounts are US$ million as reported by Amazon.
"""
from pathlib import Path
import re

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT, SQL_OUT, CHARTS, XL = (ROOT / p for p in ("outputs", "outputs/sql", "charts", "excel"))
for d in (OUT, SQL_OUT, CHARTS, XL):
    d.mkdir(parents=True, exist_ok=True)

SEG = pd.read_csv(ROOT / "data/raw/segments.csv")
CF = pd.read_csv(ROOT / "data/raw/cash_flow.csv")
PL = pd.read_csv(ROOT / "data/raw/product_lines_q3.csv")
FY = ["FY2022", "FY2023", "FY2024", "FY2025"]
SEGS = ["North America", "International", "AWS"]
COL = {"North America": "#1f4e79", "International": "#7f9cbf", "AWS": "#e39b2d"}


def s(seg, metric, period):
    return float(SEG[(SEG.segment == seg) & (SEG.metric == metric)][period].iloc[0])


# ---------------------------------------------------------------- SQL
con = duckdb.connect()
con.register("seg_df", SEG.melt(id_vars=["segment", "metric"], var_name="period", value_name="value_musd"))
con.register("cf_df", CF.melt(id_vars=["metric"], var_name="period", value_name="value_musd").dropna())
con.register("pl_df", PL.melt(id_vars=["product_line"], var_name="period", value_name="value_musd"))
for t, src in (("segments", "seg_df"), ("cash_flow", "cf_df"), ("product_lines", "pl_df")):
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM {src}")
for block in re.split(r"(?m)^-- name: ", (ROOT / "sql/analysis.sql").read_text(encoding="utf-8"))[1:]:
    name, body = block.split("\n", 1)
    query = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
    con.execute(query).df().to_csv(SQL_OUT / f"{name.strip()}.csv", index=False)
tie = pd.read_csv(SQL_OUT / "q7_segment_tie_out.csv")
assert (tie.difference.abs() < 1).all(), "Segments do not add up to consolidated"

# ---------------------------------------------------------------- FY2026 estimate (same logic as Excel)
est = []
for g in SEGS:
    q4_25_s = s(g, "Net sales", "FY2025") - s(g, "Net sales", "9M_2025")
    q4_25_o = s(g, "Operating income", "FY2025") - s(g, "Operating income", "9M_2025")
    growth = s(g, "Net sales", "Q3_2026") / s(g, "Net sales", "Q3_2025") - 1
    margin = s(g, "Operating income", "Q3_2026") / s(g, "Net sales", "Q3_2026")
    q4_26_s = q4_25_s * (1 + growth)
    est.append(dict(segment=g, q4_2025_sales=q4_25_s, q4_2025_oi=q4_25_o, growth_used=growth, margin_used=margin,
                    fy2026e_sales=s(g, "Net sales", "9M_2026") + q4_26_s,
                    fy2026e_oi=s(g, "Operating income", "9M_2026") + q4_26_s * margin))
est = pd.DataFrame(est)
est.to_csv(OUT / "fy2026_run_rate_estimate.csv", index=False, float_format="%.1f")

# ---------------------------------------------------------------- charts
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 150})

fig, ax = plt.subplots(figsize=(8, 4.6))
cols = [("Share of net sales", "Net sales"), ("Share of operating income", "Operating income")]
for i, (label, metric) in enumerate(cols):
    total = sum(s(g, metric, "FY2025") for g in SEGS); bottom = 0
    for g in SEGS:
        share = s(g, metric, "FY2025") / total * 100
        ax.bar(i, share, bottom=bottom, color=COL[g], width=0.55, label=g if i == 0 else None)
        if share >= 10:
            ax.text(i, bottom + share / 2, f"{g}\n{share:.0f}%", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        else:
            ax.text(i + 0.31, bottom + share / 2, f"{g} {share:.0f}%", ha="left", va="center", color="#333", fontsize=9, fontweight="bold")
        bottom += share
ax.set_xticks([0, 1]); ax.set_xticklabels([c[0] for c in cols]); ax.set_ylim(0, 100); ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.set_title("FY2025: AWS is 18% of sales but 57% of operating income")
fig.tight_layout(); fig.savefig(CHARTS / "01_sales_vs_profit_mix.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.6))
xl = FY + ["Q3_2026"]
for g in SEGS:
    ax.plot(["FY22", "FY23", "FY24", "FY25", "Q3 FY26"], [s(g, "Operating income", p) / s(g, "Net sales", p) * 100 for p in xl],
            marker="o", lw=2, color=COL[g], label=g)
ax.axhline(0, color="#999", lw=0.8)
ax.set_title("Operating margin by segment (%)"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(CHARTS / "02_segment_margins.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.6))
periods = FY + ["TTM_Sep2026"]; labels = ["FY22", "FY23", "FY24", "FY25", "TTM Sep-26"]
cfv = lambda m, p: float(CF[CF.metric == m][p].iloc[0]) / 1000
x = range(len(periods)); w = 0.27
ax.bar([i - w for i in x], [cfv("Operating cash flow", p) for p in periods], w, color="#1f4e79", label="Operating cash flow")
ax.bar(list(x), [cfv("Purchases of property and equipment", p) for p in periods], w, color="#e39b2d", label="Capex")
fcf = [cfv("Free cash flow (as reported)", p) for p in periods]
ax.bar([i + w for i in x], fcf, w, color=["#4f8a3c" if v >= 0 else "#c0504d" for v in fcf], label="Free cash flow")
ax.axhline(0, color="#999", lw=0.8)
ax.set_xticks(list(x)); ax.set_xticklabels(labels); ax.set_ylabel("US$ billion")
ax.set_title("AI build-out: capex now exceeds operating cash flow"); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(CHARTS / "03_cash_flow_vs_capex.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.6))
pl = PL.assign(growth=PL.Q3_2026 / PL.Q3_2025 - 1).sort_values("Q3_2026")
ax.barh(pl.product_line, pl.Q3_2026 / 1000, color=["#e39b2d" if p == "AWS" else "#1f4e79" for p in pl.product_line])
for i, (v, g) in enumerate(zip(pl.Q3_2026 / 1000, pl.growth)):
    ax.text(v + 0.8, i, f"${v:.1f}bn  ({g:+.0%} YoY)", va="center", fontsize=8.5)
ax.set_xlim(0, 85); ax.set_xlabel("US$ billion")
ax.set_title("Q3 2026 net sales by product line")
fig.tight_layout(); fig.savefig(CHARTS / "04_q3_2026_product_lines.png"); plt.close(fig)

# ---------------------------------------------------------------- Excel model
hf, hfill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E79")
inp = PatternFill("solid", fgColor="FFF2CC"); thin = Side(style="thin", color="BFBFBF")
box = Border(top=thin, bottom=thin, left=thin, right=thin)
PCT, NUM = "0.0%", "#,##0;[Red]-#,##0"


def header(ws, row, vals):
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=row, column=j, value=v); c.font, c.fill, c.border = hf, hfill, box
        c.alignment = Alignment(horizontal="center", wrap_text=True)


wb = Workbook()
rd = wb.active; rd.title = "README"
for i, t in enumerate([
        "Amazon segment profitability: AWS vs retail (North America, International)",
        "Source: Amazon quarterly results releases (ir.aboutamazon.com) for Q4 2023, Q4 2025 and Q3 2026. US$ million. FY = calendar year.",
        "Sheets: Segments + Cash Flow (hard-coded, blue) -> Margins & Mix (formulas) -> FY2026 Estimate (yellow inputs).",
        "Independent analysis of public data by Ritik Srivastava for learning and portfolio use. Not investment advice. Not affiliated with Amazon."], 1):
    rd.cell(row=i, column=1, value=t).font = Font(bold=(i == 1), size=13 if i == 1 else 11)
rd.column_dimensions["A"].width = 130

sg = wb.create_sheet("Segments")
periods_all = list(SEG.columns[2:])
header(sg, 1, ["Segment", "Metric"] + periods_all)
ref = {}
for r, rec in enumerate(SEG.itertuples(index=False), 2):
    for j, v in enumerate(list(rec), 1):
        c = sg.cell(row=r, column=j, value=v); c.border = box
        if j > 2:
            c.number_format, c.font = NUM, Font(color="0000FF")
    ref[(rec.segment, rec.metric)] = r
sg.column_dimensions["A"].width = 16; sg.column_dimensions["B"].width = 18
PC = {p: get_column_letter(3 + i) for i, p in enumerate(periods_all)}
R = lambda g, m, p: f"Segments!{PC[p]}{ref[(g, m)]}"

cf = wb.create_sheet("Cash Flow")
header(cf, 1, list(CF.columns))
cref = {}
for r, rec in enumerate(CF.itertuples(index=False), 2):
    for j, v in enumerate(list(rec), 1):
        c = cf.cell(row=r, column=j, value=None if (isinstance(v, float) and pd.isna(v)) else v); c.border = box
        if j > 1:
            c.number_format, c.font = NUM, Font(color="0000FF")
    cref[rec.metric] = r
r = len(CF) + 3
cf.cell(row=r, column=1, value="Capex / operating cash flow").font = Font(bold=True)
for j in range(2, len(CF.columns) + 1):
    col = get_column_letter(j)
    c = cf.cell(row=r, column=j, value=f"={col}{cref['Purchases of property and equipment']}/{col}{cref['Operating cash flow']}"); c.number_format = PCT
cf.column_dimensions["A"].width = 36

mm = wb.create_sheet("Margins & Mix")
header(mm, 1, ["Segment", "Measure"] + FY + ["Q3_2025", "Q3_2026"])
row = 2
for g in SEGS + ["Consolidated"]:
    for label, f, fmt in [
        ("Operating margin", lambda p: f"={R(g,'Operating income',p)}/{R(g,'Net sales',p)}", PCT),
        ("Sales growth YoY", lambda p: (f"={R(g,'Net sales',p)}/{R(g,'Net sales',FY[FY.index(p)-1])}-1" if p in FY[1:] else
                                        f"={R(g,'Net sales','Q3_2026')}/{R(g,'Net sales','Q3_2025')}-1" if p == "Q3_2026" else None), PCT),
        ("Share of total sales", lambda p: f"={R(g,'Net sales',p)}/{R('Consolidated','Net sales',p)}", PCT),
        ("Share of total operating income", lambda p: f"={R(g,'Operating income',p)}/{R('Consolidated','Operating income',p)}", PCT),
    ]:
        mm.cell(row=row, column=1, value=g).border = box
        mm.cell(row=row, column=2, value=label).border = box
        for i, p in enumerate(FY + ["Q3_2025", "Q3_2026"]):
            c = mm.cell(row=row, column=3 + i, value=f(p)); c.number_format, c.border = fmt, box
        row += 1
    row += 1
mm.column_dimensions["A"].width = 16; mm.column_dimensions["B"].width = 30

es = wb.create_sheet("FY2026 Estimate")
es["A1"] = "FY2026 estimate = 9 months actual + Q4 estimate. Q4 2026 = Q4 2025 x (1 + growth). Edit the yellow cells."
es["A1"].font = Font(bold=True, size=12)
header(es, 3, ["Segment", "Q4 2025 sales (FY - 9M)", "Q4 2025 op. income", "Q4 growth (default: Q3 YoY)", "Q4 margin (default: Q3 2026)",
               "Q4 2026 sales", "Q4 2026 op. income", "FY2026E sales", "FY2026E op. income", "FY2026E margin", "FY2025 op. income", "Op. income growth"])
for i, g in enumerate(SEGS, 4):
    vals = [g, f"={R(g,'Net sales','FY2025')}-{R(g,'Net sales','9M_2025')}", f"={R(g,'Operating income','FY2025')}-{R(g,'Operating income','9M_2025')}",
            f"={R(g,'Net sales','Q3_2026')}/{R(g,'Net sales','Q3_2025')}-1", f"={R(g,'Operating income','Q3_2026')}/{R(g,'Net sales','Q3_2026')}",
            f"=B{i}*(1+D{i})", f"=F{i}*E{i}", f"={R(g,'Net sales','9M_2026')}+F{i}", f"={R(g,'Operating income','9M_2026')}+G{i}",
            f"=I{i}/H{i}", f"={R(g,'Operating income','FY2025')}", f"=I{i}/K{i}-1"]
    for j, (v, fmt) in enumerate(zip(vals, [None, NUM, NUM, PCT, PCT, NUM, NUM, NUM, NUM, PCT, NUM, PCT]), 1):
        c = es.cell(row=i, column=j, value=v); c.border = box
        if fmt:
            c.number_format = fmt
        if j in (4, 5):
            c.fill, c.font = inp, Font(color="0000FF")
t = 4 + len(SEGS)
es.cell(row=t, column=1, value="Total").font = Font(bold=True)
for col in "BCFGHIK":
    c = es[f"{col}{t}"]; c.value = f"=SUM({col}4:{col}{t-1})"; c.number_format = NUM; c.font = Font(bold=True)
es[f"J{t}"] = f"=I{t}/H{t}"; es[f"J{t}"].number_format = PCT
es[f"L{t}"] = f"=I{t}/K{t}-1"; es[f"L{t}"].number_format = PCT
es.column_dimensions["A"].width = 16
for j in range(2, 13):
    es.column_dimensions[get_column_letter(j)].width = 15
es.row_dimensions[3].height = 45
wb.move_sheet("FY2026 Estimate", offset=-3)
wb.save(XL / "Amazon_Segment_Profitability.xlsx")

tot = est[["fy2026e_sales", "fy2026e_oi"]].sum()
print(est.round(3).to_string(index=False))
print(f"FY2026E total sales {tot.fy2026e_sales:,.0f}, op income {tot.fy2026e_oi:,.0f}, margin {tot.fy2026e_oi / tot.fy2026e_sales:.1%}")
