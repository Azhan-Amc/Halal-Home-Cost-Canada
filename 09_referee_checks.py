"""
Step 9 - Checks requested by the referee report (GPT review of draft 3, 30 Nov 2026).

Each block answers one referee point. Nothing here changes steps 1-7; it adds evidence.

  A. Decomposition order (points 1.4, 2.2, 4.3)
     Only the rate (a) and compounding (b) pieces interact; fees and tax are added in
     dollars and do not depend on order. So: (i) the pre-registered order a->b,
     (ii) the reverse order b->a, (iii) the Shapley value (average of both orders).
  B. Effective annual rate with and without land transfer tax (points 1.3, 2.3)
     Cash-flow timeline: month 0 the borrower receives the amount financed minus
     upfront charges; months 1..60 pays the instalment; month 60 repays the balance
     (balloon). Monthly IRR annualised as (1+i)^12 - 1.
       version 1: lender-side charges only (as in step 4)
       version 2: also the net land transfer tax each buyer pays (taxes included)
  C. Joint sensitivity (points 4.2, 4.4): conventional rate x halal rate, 5-year extra cost.
     Halal rate: advertised 6.85% and +0.25, +0.50, +1.00 (wider than draft 3).
  D. Lowest and highest of the 90 scenarios (point 2.7), from data/scenario_grid.csv.
  E. Closing-cost items side by side (point 2.5).
  F. Observation-level rate table for the appendix (points 1.5, 4.5): provider, month,
     rate type, rate, source, benchmark month, benchmark, gap.

Run:  python3 09_referee_checks.py   (needs 02, 03, data/scenario_grid.csv, data/rate_gap_monthly.csv,
                                       data/rate_history/snapshots.csv)
Writes data/referee_checks.txt and data/rate_observations.csv
"""

import csv
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pe = load("02_payment_engine")
ltt = load("03_land_transfer_tax")

FIN, PRICE, TERM = 600000, 750000, 60
CONV, HAL = 0.0466, 0.0685
ADMIN = 0.02 * FIN
HAL_LEGAL_TITLE, HAL_APPRAISAL = 6500, 700
CONV_LEGAL_TITLE = 2500


def cost(r, k):
    return pe.term_summary(FIN, r, k, 300, TERM)["cost_over_term"]


def irr_annual(cash_in, pay, bal, n):
    lo, hi = 0.0, 0.05
    for _ in range(200):
        mid = (lo + hi) / 2
        pv = sum(pay / (1 + mid) ** t for t in range(1, n + 1)) + bal / (1 + mid) ** n
        lo, hi = (mid, hi) if pv > cash_in else (lo, mid)
    return (1 + (lo + hi) / 2) ** 12 - 1


def main():
    out = []
    p = out.append

    # A. Decomposition order
    base = cost(CONV, 2)
    a_first = cost(HAL, 2) - base
    b_after_a = cost(HAL, 12) - cost(HAL, 2)
    b_first = cost(CONV, 12) - base
    a_after_b = cost(HAL, 12) - cost(CONV, 12)
    shap_a, shap_b = (a_first + a_after_b) / 2, (b_after_a + b_first) / 2
    fixed = ADMIN + (HAL_LEGAL_TITLE + HAL_APPRAISAL - CONV_LEGAL_TITLE) + 3200
    total = a_first + b_after_a + fixed
    p("A. DECOMPOSITION ORDER (base case, 5-year term)")
    p(f"{'':<34}{'a then b':>12}{'b then a':>12}{'Shapley':>12}")
    p(f"{'(a) profit rate':<34}{a_first:>12,.0f}{a_after_b:>12,.0f}{shap_a:>12,.0f}")
    p(f"{'(b) monthly compounding':<34}{b_after_a:>12,.0f}{b_first:>12,.0f}{shap_b:>12,.0f}")
    for lab, v in [("(c) admin fee", ADMIN), ("(d) legal, title, appraisal", HAL_LEGAL_TITLE + HAL_APPRAISAL - CONV_LEGAL_TITLE), ("(e) land transfer", 3200)]:
        p(f"{lab:<34}{v:>12,.0f}{v:>12,.0f}{v:>12,.0f}")
    for lab, pr in [("Pricing share (a+b)", a_first + b_after_a), ("", 0)]:
        if lab:
            p(f"{'Pricing share (a+b)':<34}{100 * pr / total:>11.1f}%{100 * (a_after_b + b_first) / total:>11.1f}%{100 * (shap_a + shap_b) / total:>11.1f}%")
    p(f"Total {total:,.0f} in every order (pieces add up).\n")

    # B. Effective rates
    conv = pe.term_summary(FIN, CONV, 2, 300, TERM)
    hal = pe.term_summary(FIN, HAL, 12, 300, TERM)
    _, _, ltt_conv = ltt.net_transfer_cost("ON", PRICE, FIN, True, 1.0)
    _, _, ltt_hal = ltt.net_transfer_cost("ON", PRICE, FIN, True, 0.20)
    hal_charges = ADMIN + HAL_APPRAISAL + (HAL_LEGAL_TITLE - CONV_LEGAL_TITLE)
    r_conv1 = irr_annual(FIN, conv["instalment"], conv["balance_end"], TERM)
    r_hal1 = irr_annual(FIN - hal_charges, hal["instalment"], hal["balance_end"], TERM)
    r_conv2 = irr_annual(FIN - ltt_conv, conv["instalment"], conv["balance_end"], TERM)
    r_hal2 = irr_annual(FIN - hal_charges - ltt_hal, hal["instalment"], hal["balance_end"], TERM)
    p("B. EFFECTIVE ANNUAL COST OF FINANCING (5-year term)")
    p("  Cash flows, halal: month 0 receive 600,000 - charges; months 1-60 pay instalment; month 60 repay balance.")
    p(f"  Halal month 0: 600,000 - admin {ADMIN:,.0f} - appraisal {HAL_APPRAISAL} - extra legal/title {HAL_LEGAL_TITLE - CONV_LEGAL_TITLE:,} = {FIN - hal_charges:,.0f}")
    p(f"  Halal months 1-60: {hal['instalment']:,.2f};  month 60 balance {hal['balance_end']:,.2f}")
    p(f"  Conventional month 0: 600,000; months 1-60: {conv['instalment']:,.2f}; month 60 balance {conv['balance_end']:,.2f}")
    p(f"  {'':<40}{'Conventional':>14}{'Halal':>10}{'Gap':>8}")
    p(f"  {'Financing charges only (draft 3)':<40}{100 * r_conv1:>13.2f}%{100 * r_hal1:>9.2f}%{100 * (r_hal1 - r_conv1):>8.2f}")
    p(f"  {'Including net land transfer tax':<40}{100 * r_conv2:>13.2f}%{100 * r_hal2:>9.2f}%{100 * (r_hal2 - r_conv2):>8.2f}")
    p("  Note: land transfer tax is a cost of buying the home, not of the loan; version 2 spreads it over the term.\n")

    # C. Joint sensitivity
    p("C. JOINT SENSITIVITY: 5-year extra cost, ON $750k first-time")
    hal_rates = [0.0685, 0.0710, 0.0735, 0.0785]
    conv_rates = [0.0416, 0.0466, 0.0516]
    head = "Conventional / Halal"
    p(f"  {head:<24}" + "".join(f"{100 * h:>11.2f}%" for h in hal_rates))
    for c in conv_rates:
        row = []
        for h in hal_rates:
            row.append(cost(h, 12) - cost(c, 2) + fixed)
        p(f"  {100 * c:>22.2f}% " + "".join(f"{v:>12,.0f}" for v in row))
    p("")

    # D. Min / max scenarios
    g = list(csv.DictReader(open(os.path.join(DATA, "scenario_grid.csv"), encoding="utf-8")))
    key = lambda r: int(r["per_100k_financed_per_year"])
    lo, hi = min(g, key=key), max(g, key=key)
    p("D. LOWEST AND HIGHEST OF THE 90 SCENARIOS (per $100k financed per year)")
    for lab, r in [("Lowest", lo), ("Highest", hi)]:
        p(f"  {lab}: {r['province']}, ${int(r['price']):,}, {r['buyer']}, {r['term_years']}-year term, "
          f"financed ${int(r['price']) * 0.8:,.0f}: total {int(r['total']):,}, per $100k/yr {int(r['per_100k_financed_per_year']):,}")
    p("")

    # E. Closing costs side by side
    p("E. CLOSING-COST ITEMS, ON $750k, first-time buyer (CAD)")
    items = [("Administration fee (provider)", ADMIN, 0, "provider-set, 2% of financing"),
             ("Legal fees", 5000, 2000, "estimates; halal = two lawyers"),
             ("Title insurance", 1500, 500, "estimates"),
             ("Appraisal", 700, 0, "required by provider; often lender-paid in conventional"),
             ("Land transfer tax, net", ltt_hal, ltt_conv, "law; relief prorated to 20% share"),
             ("Investment account (buyer's own money)", 1000, 0, "not a cost"),
             ("Home inspection (optional)", 700, 700, "excluded from both")]
    p(f"  {'Item':<42}{'Halal':>10}{'Conv.':>10}{'Increment':>11}  Note")
    for lab, h, c, note in items:
        p(f"  {lab:<42}{h:>10,.0f}{c:>10,.0f}{h - c:>11,.0f}  {note}")
    p("")

    # F. Observation table
    snaps = {}
    sp = os.path.join(DATA, "rate_history", "snapshots.csv")
    if os.path.exists(sp):
        for r in csv.DictReader(open(sp, encoding="utf-8")):
            snaps[r["saved_as"].replace(".html", ".txt")] = f"web.archive.org/web/{r['timestamp']}/{r['original']}"
    rg = list(csv.DictReader(open(os.path.join(DATA, "rate_gap_monthly.csv"), encoding="utf-8")))
    obs = []
    manzil_src = {"2025-05": "Manzil rate sheet eff. 29 May 2025 (archived 2025-06-12)",
                  "2025-07": "Manzil rate sheet eff. 24 Jul 2025 (archived 2025-08-04)",
                  "2025-11": "Manzil rate sheet eff. 27 Nov 2025 (archived 2025-12-10)",
                  "2026-11": "Manzil rate sheet eff. 26 Nov 2026 (current)"}
    for r in rg:
        bm = r["boc_uninsured_5y"]
        if r["eqraz_5y_posted"]:
            src = snaps.get(r["eqraz_source"], r["eqraz_source"])
            obs.append(["Eqraz", r["month"], "posted", r["eqraz_5y_posted"], src,
                        r["month"] if bm else "2026-09", bm or "4.66",
                        r["gap_eqraz"] or f"{float(r['eqraz_5y_posted']) - 4.66:.2f}"])
        if r["manzil_5y"]:
            obs.append(["Manzil", r["month"], "'from' rate", r["manzil_5y"], manzil_src[r["month"]],
                        r["month"] if bm else "2026-09", bm or "4.66",
                        r["gap_manzil"] or f"{float(r['manzil_5y']) - 4.66:.2f}"])
        if r["eqraz_special"]:
            obs.append(["Eqraz", r["month"], "special offer", r["eqraz_special"], "same page as posted rate",
                        r["month"], bm, f"{float(r['eqraz_special']) - float(bm):.2f}" if bm else ""])
    with open(os.path.join(DATA, "rate_observations.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["provider", "month", "rate_type", "rate", "source", "benchmark_month", "benchmark_rate", "gap"])
        w.writerows(obs)
    p(f"F. RATE OBSERVATIONS: {len(obs)} rows written to data/rate_observations.csv")
    p("   (Nov 2026 rows use the latest Bank of Canada month, Sep 2026, and say so.)")

    text = "\n".join(out)
    print(text)
    with open(os.path.join(DATA, "referee_checks.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")

    assert abs(total - 86189) < 1, "total no longer matches step 4"


if __name__ == "__main__":
    main()
