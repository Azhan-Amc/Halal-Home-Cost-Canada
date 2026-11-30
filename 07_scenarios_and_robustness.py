"""
Step 7 - Full scenario grid, robustness checks and the two figures for the paper.

A. Scenario grid (5-year extra cost of the halal facility, same method as step 4)
   Province: ON, Toronto, BC, AB, SK      Price: $400k, $750k, $1.2M
   Buyer: first-time / repeat             Term: 3, 4, 5 years
   Manzil rates by term (rate sheet Nov 26 2026): 3y 6.75%, 4y 6.85%, 5y 6.85%.
   Conventional by term (Bank of Canada, uninsured, Sep 2026): 3-<5y 4.20% for 3y and 4y,
   5y+ 4.66% for 5y. The 2-year term is left out: no matching uninsured series was downloaded.
   Cost = profit minus interest over the term + admin fee + legal/title/appraisal difference
   + land transfer difference. Admin and legal are one-off, so shorter terms show them in full.

B. Robustness, base case (ON, $750k, first-time, 5y), one change at a time
   1. Benchmark = insured contract rate 4.15% (cheapest conventional borrower)
   2. Conventional rate +0.50 (weaker borrower)  and  -0.50 (stronger borrower)
   3. Halal rate +0.25 (6.85% is a "from" rate)
   4. Benchmark = bank posted rate 6.19% (upper bound few people pay)
   5. Conventional legal/title at the low and high ends of the published ranges
   6. Eqraz posted 5-year rate 7.55% instead of Manzil's 6.85%, rate only (its fees,
      down payment and compounding are not published; Manzil's fees are kept and the
      compounding is assumed monthly) - indicative only.

C. Figures (PNG, for the paper)
   fig1_rate_gap.png   halal 5-year rates and the BoC uninsured rate over time (step 6b data)
   fig2_breakdown.png  the base-case breakdown as horizontal bars (step 4 numbers)

Run:  python3 07_scenarios_and_robustness.py   (needs 02, 03; data/rate_gap_monthly.csv for fig 1)
Writes data/scenario_grid.csv, data/robustness.csv, paper/fig1_rate_gap.png, paper/fig2_breakdown.png
"""

import csv
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
PAPER = os.path.join(HERE, "paper")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pe = load("02_payment_engine")
ltt = load("03_land_transfer_tax")

HALAL_BY_TERM = {3: 0.0675, 4: 0.0685, 5: 0.0685}
CONV_BY_TERM = {3: 0.0420, 4: 0.0420, 5: 0.0466}
HALAL_FIXED = 5000 + 1500 + 700          # legal, title, appraisal (Manzil calculator)
CONV_FIXED = {"low": 1750, "mid": 2500, "high": 3300}   # legal + title


def extra_cost(province, price, fthb, term_y, halal_rate=None, conv_rate=None, conv_comp=2,
               conv_level="mid", halal_comp=12):
    fin = price * 0.8
    n = term_y * 12
    hr = HALAL_BY_TERM[term_y] if halal_rate is None else halal_rate
    cr = CONV_BY_TERM[term_y] if conv_rate is None else conv_rate
    h = pe.term_summary(fin, hr, halal_comp, 300, n)
    c = pe.term_summary(fin, cr, conv_comp, 300, n)
    _, _, t_c = ltt.net_transfer_cost(province, price, fin, fthb, 1.0)
    _, _, t_h = ltt.net_transfer_cost(province, price, fin, fthb, 0.20)
    pieces = {
        "rate_and_compounding": h["cost_over_term"] - c["cost_over_term"],
        "admin_fee": 0.02 * fin,
        "legal_title_appraisal": HALAL_FIXED - CONV_FIXED[conv_level],
        "land_transfer": t_h - t_c,
    }
    pieces["total"] = sum(pieces.values())
    return pieces


def grid():
    rows = []
    for prov in ["ON", "Toronto", "BC", "AB", "SK"]:
        for price in [400000, 750000, 1200000]:
            for fthb in [True, False]:
                for term in [3, 4, 5]:
                    p = extra_cost(prov, price, fthb, term)
                    rows.append({"province": prov, "price": price, "buyer": "first-time" if fthb else "repeat",
                                 "term_years": term, **{k: round(v) for k, v in p.items()},
                                 "per_100k_financed_per_year": round(p["total"] / (price * 0.8 / 100000) / term)})
    return rows


def robustness():
    base = extra_cost("ON", 750000, True, 5)["total"]
    checks = [
        ("Base case", {}),
        ("Benchmark = insured rate 4.15%", {"conv_rate": 0.0415}),
        ("Conventional rate +0.50 (weaker borrower)", {"conv_rate": 0.0516}),
        ("Conventional rate -0.50 (stronger borrower)", {"conv_rate": 0.0416}),
        ("Halal rate +0.25 ('from' rate)", {"halal_rate": 0.0710}),
        ("Benchmark = bank posted rate 6.19%", {"conv_rate": 0.0619}),
        ("Conventional legal/title low", {"conv_level": "low"}),
        ("Conventional legal/title high", {"conv_level": "high"}),
        ("Eqraz posted 7.55% (rate only, indicative)", {"halal_rate": 0.0755}),
    ]
    rows = []
    for label, kw in checks:
        t = extra_cost("ON", 750000, True, 5, **kw)["total"]
        rows.append({"check": label, "five_year_extra_cost": round(t), "change_vs_base": round(t - base)})
    return rows


def figures(break_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    os.makedirs(PAPER, exist_ok=True)

    # Figure 1: real dates on the x-axis; the Eqraz line is broken wherever months are missing.
    import datetime as dt
    path = os.path.join(DATA, "rate_gap_monthly.csv")
    if os.path.exists(path):
        rows = list(csv.DictReader(open(path, encoding="utf-8")))

        def series(col):
            pts = [(dt.date(int(r["month"][:4]), int(r["month"][5:7]), 15), float(r[col])) for r in rows if r[col] not in ("", None)]
            return sorted(pts)

        def segments(pts, max_gap_days=62):
            seg, out = [], []
            for p in pts:
                if seg and (p[0] - seg[-1][0]).days > max_gap_days:
                    out.append(seg); seg = []
                seg.append(p)
            if seg:
                out.append(seg)
            return out

        fig, ax = plt.subplots(figsize=(7.5, 3.6))
        # Provider rates are sparse observations: markers only, no connecting lines (referee point 6.6).
        e = series("eqraz_5y_posted")
        ax.plot([p[0] for p in e], [p[1] for p in e], "o", ms=3.5, color="#1f77b4", label="Eqraz, posted 5-year (archived)")
        m = series("manzil_5y")
        ax.plot([p[0] for p in m], [p[1] for p in m], "s", ms=5, color="#ff7f0e", label="Manzil, 5-year 'from' rate (dated rate sheets)")
        boc = series("boc_uninsured_5y")
        boc_file = os.path.join(DATA, "rate_history", "boc_V122667786.csv")
        if os.path.exists(boc_file):  # full monthly series, so the line has no artificial gaps
            first = min(p[0] for p in series("eqraz_5y_posted"))
            boc, started = [], False
            for row in csv.reader(open(boc_file, encoding="utf-8-sig")):
                if row[:1] == ["date"]:
                    started = True
                    continue
                if started and len(row) == 2 and row[1]:
                    d = dt.date(int(row[0][:4]), int(row[0][5:7]), 15)
                    if d >= first:
                        boc.append((d, float(row[1])))
        for i, seg in enumerate(segments(boc)):
            ax.plot([p[0] for p in seg], [p[1] for p in seg], lw=1.6, color="#2ca02c",
                    label="Conventional, uninsured 5y+ (Bank of Canada)" if i == 0 else None)
        ax.set_ylabel("Rate (%)")
        ax.set_ylim(3, 11)
        ax.grid(axis="y", alpha=0.3)
        ax.legend(fontsize=8, frameon=False, loc="lower left", ncol=1)
        ax.spines[["top", "right"]].set_visible(False)
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(os.path.join(PAPER, "fig1_rate_gap.png"), dpi=200)
        plt.close(fig)

    # Figure 2
    labels = [r[0] for r in break_rows]
    vals = [r[1] for r in break_rows]
    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    y = list(range(len(labels)))[::-1]
    ax.barh(y, vals, color="#4C6A92")
    for yi, v in zip(y, vals):
        ax.text(v + 600, yi, f"${v:,.0f}", va="center", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("Extra cost over the 5-year term (CAD)")
    ax.set_xlim(0, max(vals) * 1.18)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(PAPER, "fig2_breakdown.png"), dpi=200)
    plt.close(fig)


def main():
    g = grid()
    with open(os.path.join(DATA, "scenario_grid.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(g[0].keys()))
        w.writeheader()
        w.writerows(g)
    print("A. SCENARIO GRID, 5-year term (full grid with 3- and 4-year terms in data/scenario_grid.csv)")
    print(f"{'Province':<9}{'Price':>11}{'Buyer':>12}{'Rate':>10}{'Admin':>8}{'Legal':>8}{'LTT':>8}{'TOTAL':>10}{'/100k/yr':>10}")
    for r in g:
        if r["term_years"] == 5:
            print(f"{r['province']:<9}{r['price']:>11,}{r['buyer']:>12}{r['rate_and_compounding']:>10,}{r['admin_fee']:>8,}"
                  f"{r['legal_title_appraisal']:>8,}{r['land_transfer']:>8,}{r['total']:>10,}{r['per_100k_financed_per_year']:>10,}")
    tots = [r["total"] for r in g if r["term_years"] == 5]
    print(f"  5-year term: min {min(tots):,}  max {max(tots):,}")
    per = [r["per_100k_financed_per_year"] for r in g]
    print(f"  Per $100k financed per year, all terms: min {min(per):,}  max {max(per):,}")

    rb = robustness()
    with open(os.path.join(DATA, "robustness.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rb[0].keys()))
        w.writeheader()
        w.writerows(rb)
    print("\nB. ROBUSTNESS, base case ON $750k first-time 5y")
    for r in rb:
        print(f"  {r['check']:<48}{r['five_year_extra_cost']:>10,}{r['change_vs_base']:>+10,}")

    # Check: base case equals step 4's total.
    assert abs(rb[0]["five_year_extra_cost"] - 86189) <= 1, "base case no longer matches step 4"

    b = extra_cost("ON", 750000, True, 5)
    s4 = pe.term_summary(600000, 0.0685, 2, 300, 60)["cost_over_term"] - pe.term_summary(600000, 0.0466, 2, 300, 60)["cost_over_term"]
    break_rows = [("Profit rate 6.85% vs 4.66%", s4),
                  ("Monthly compounding", b["rate_and_compounding"] - s4),
                  ("Admin fee 2%", b["admin_fee"]),
                  ("Legal, title, appraisal", b["legal_title_appraisal"]),
                  ("Land transfer tax", b["land_transfer"])]
    figures(break_rows)
    print("\nSaved data/scenario_grid.csv, data/robustness.csv, paper/fig1_rate_gap.png, paper/fig2_breakdown.png")


if __name__ == "__main__":
    main()
