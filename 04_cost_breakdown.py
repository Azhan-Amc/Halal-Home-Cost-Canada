"""
Step 4 - Break the extra cost of halal home financing into its parts.

Base case: Ontario, $750,000 purchase, 20% down ($600,000 financed), 25-year amortization,
5-year term, first-time buyer. Halal = Manzil Musharaka. Conventional = an uninsured fixed
5-year-plus loan at the Bank of Canada average contract rate (V122667786, Sep 2026).

Rules fixed before running
  Start from the conventional loan and add ONE difference at a time, in this order:
    (a) rate         conventional 4.66% -> 6.85%, both compounded semi-annually
    (b) compounding  6.85% semi-annual -> 6.85% monthly (Manzil's convention)
    (c) admin fee    2% of the amount financed (Manzil; conventional lenders: none)
    (d) legal/title  Manzil calculator: legal $5,000 (two lawyers), title insurance $1,500,
                     appraisal $700. Conventional: legal $2,000 and title $500 (middle of
                     published ranges $1,500-$2,500 and $250-$800), appraisal $0.
                     Low/high conventional values are shown as a range.
    (e) land transfer tax  first-time-buyer relief on 100% (conventional) vs on the buyer's
                     ownership share (20%) (from step 3)
  Each piece is in dollars over the 5-year term. Because the order matters a little for
  (a) and (b), each of those is also shown on its own ("alone").

  NOT added to the total, on purpose:
    - Principal repaid. The halal buyer repays less principal over the term; that is not a
      cost, it is debt still owed, and it is shown separately.
    - The $1,000 "investment portfolio" opened at closing (the buyer's own money).
    - Prepayment terms. Manzil's term is "open & renewable" and its rate sheet allows
      prepayments under "Prepayment Privileges" (amounts not published); paying off early
      means terminating the whole facility at an Early Termination Sale Price. A closed
      conventional loan allows 10-20% a year and charges a penalty for full payoff.
      Described in the paper, not priced, because the privileges are not published.
    - The 20% minimum down payment. It changes who can buy, not the cost of the same loan;
      it is treated separately in step 5.

Also reports the all-in effective annual cost of each loan: the monthly internal rate of
return of [amount financed minus lender charges, 60 payments, balance repaid at month 60],
annualised. Lender charges = admin fee + appraisal (+ for halal, legal costs above the
conventional level). Taxes are excluded from this rate.

Run:  python3 04_cost_breakdown.py      (needs 02 and 03 in the same folder)
Writes data/cost_breakdown.csv and prints the tables.
"""

import csv
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pe = load("02_payment_engine")
ltt = load("03_land_transfer_tax")

PRICE, DOWN_SHARE, AMORT, TERM = 750000, 0.20, 300, 60
FIN = PRICE * (1 - DOWN_SHARE)
CONV_RATE, HALAL_RATE = 0.0466, 0.0685
ADMIN = 0.02 * FIN
HALAL_LEGAL, HALAL_TITLE, HALAL_APPRAISAL = 5000, 1500, 700
CONV = {"low": (1500, 250), "mid": (2000, 500), "high": (2500, 800)}  # (legal, title)


def cost(rate, comp):
    return pe.term_summary(FIN, rate, comp, AMORT, TERM)


def irr_monthly(cash_in, payment, balance, months):
    """Solve i: cash_in = sum payment/(1+i)^t + balance/(1+i)^months (bisection)."""
    lo, hi = 0.0, 0.05
    for _ in range(200):
        mid = (lo + hi) / 2
        pv = sum(payment / (1 + mid) ** t for t in range(1, months + 1)) + balance / (1 + mid) ** months
        lo, hi = (mid, hi) if pv > cash_in else (lo, mid)
    return (1 + (lo + hi) / 2) ** 12 - 1


def breakdown(province="ON", fthb=True, conv_level="mid"):
    conv = cost(CONV_RATE, 2)
    step_a = cost(HALAL_RATE, 2)
    step_b = cost(HALAL_RATE, 12)
    conv_legal, conv_title = CONV[conv_level]
    _, _, ltt_conv = ltt.net_transfer_cost(province, PRICE, FIN, fthb, 1.0)
    _, _, ltt_hal = ltt.net_transfer_cost(province, PRICE, FIN, fthb, DOWN_SHARE)
    parts = [
        ("(a) Profit rate 6.85% vs 4.66%", step_a["cost_over_term"] - conv["cost_over_term"]),
        ("(b) Monthly vs semi-annual compounding", step_b["cost_over_term"] - step_a["cost_over_term"]),
        ("(c) Admin fee 2%", ADMIN),
        ("(d) Legal, title, appraisal", (HALAL_LEGAL + HALAL_TITLE + HALAL_APPRAISAL) - (conv_legal + conv_title)),
        ("(e) Land transfer tax (relief on 20% share)", ltt_hal - ltt_conv),
    ]
    alone_a = parts[0][1]
    alone_b = cost(CONV_RATE, 12)["cost_over_term"] - conv["cost_over_term"]
    return conv, step_b, parts, alone_a, alone_b, conv_legal + conv_title


def main():
    conv, hal, parts, alone_a, alone_b, conv_lt = breakdown()
    total = sum(v for _, v in parts)

    print("BASE CASE: Ontario, $750,000, 20% down, first-time buyer, 5-year term\n")
    print(f"{'':<46}{'Conventional':>14}{'Halal':>14}")
    print(f"{'Monthly payment':<46}{conv['instalment']:>14,.0f}{hal['instalment']:>14,.0f}")
    print(f"{'Interest / profit over 5 years':<46}{conv['cost_over_term']:>14,.0f}{hal['cost_over_term']:>14,.0f}")
    print(f"{'Principal repaid (not a cost)':<46}{conv['principal_repaid']:>14,.0f}{hal['principal_repaid']:>14,.0f}")
    print(f"{'Balance owed at renewal':<46}{conv['balance_end']:>14,.0f}{hal['balance_end']:>14,.0f}")

    print(f"\nEXTRA COST OF THE HALAL LOAN OVER 5 YEARS, PIECE BY PIECE")
    print(f"{'Piece':<46}{'Dollars':>12}{'Share':>9}")
    rows = []
    for label, v in parts:
        print(f"{label:<46}{v:>12,.0f}{100 * v / total:>8.1f}%")
        rows.append({"case": "ON_750k_FTHB_mid", "piece": label, "dollars": round(v, 2), "share_pct": round(100 * v / total, 2)})
    print(f"{'TOTAL':<46}{total:>12,.0f}{100:>8.1f}%")
    rows.append({"case": "ON_750k_FTHB_mid", "piece": "TOTAL", "dollars": round(total, 2), "share_pct": 100})
    print(f"\n  Order check: (a) alone = {alone_a:,.0f};  (b) alone, at the conventional rate = {alone_b:,.0f}")

    pricing = parts[0][1] + parts[1][1]
    structure = parts[2][1] + parts[3][1]
    policy = parts[4][1]
    print(f"\nGROUPED")
    for name, v in [("Pricing (a+b)", pricing), ("Structure (c+d)", structure), ("Public policy (e)", policy)]:
        print(f"  {name:<22}{v:>12,.0f}{100 * v / total:>8.1f}%")

    print(f"\nSENSITIVITY")
    print(f"{'Case':<52}{'Total extra':>14}")
    for prov in ["ON", "Toronto", "BC", "AB", "SK"]:
        for fthb in [True, False]:
            for lvl in ["low", "high"]:
                _, _, p, _, _, _ = breakdown(prov, fthb, lvl)
                t = sum(v for _, v in p)
                case = f"{prov}, {'first-time' if fthb else 'repeat'} buyer, conv. legal/title {lvl}"
                print(f"{case:<52}{t:>14,.0f}")
                rows.append({"case": f"{prov}_750k_{'FTHB' if fthb else 'repeat'}_{lvl}", "piece": "TOTAL",
                             "dollars": round(t, 2), "share_pct": ""})

    # All-in effective annual cost (lender charges included, taxes excluded).
    conv_irr = irr_monthly(FIN - 0, conv["instalment"], conv["balance_end"], TERM)
    hal_charges = ADMIN + HALAL_APPRAISAL + (HALAL_LEGAL + HALAL_TITLE - conv_lt)
    hal_irr = irr_monthly(FIN - hal_charges, hal["instalment"], hal["balance_end"], TERM)
    print(f"\nALL-IN EFFECTIVE ANNUAL COST (over the 5-year term, lender charges included)")
    print(f"  Conventional {100 * conv_irr:.2f}%   Halal {100 * hal_irr:.2f}%   gap {100 * (hal_irr - conv_irr):.2f} points")
    print(f"  (advertised rates 4.66% vs 6.85%: gap 2.19 points)")
    rows.append({"case": "ON_750k_FTHB_mid", "piece": "effective_rate_conv_pct", "dollars": round(100 * conv_irr, 3), "share_pct": ""})
    rows.append({"case": "ON_750k_FTHB_mid", "piece": "effective_rate_halal_pct", "dollars": round(100 * hal_irr, 3), "share_pct": ""})

    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "cost_breakdown.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["case", "piece", "dollars", "share_pct"])
        w.writeheader()
        w.writerows(rows)
    print("\nSaved data/cost_breakdown.csv")

    # Self-checks: pieces add up to the direct comparison.
    direct = (hal["cost_over_term"] - conv["cost_over_term"]) + ADMIN + parts[3][1] + parts[4][1]
    assert abs(direct - total) < 0.01, "pieces do not add up"
    assert abs(hal["instalment"] - 4183.44) < 0.01, "halal payment no longer matches Manzil's calculator"


if __name__ == "__main__":
    sys.exit(main())
