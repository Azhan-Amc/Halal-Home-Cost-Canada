"""
Step 5 - The 20% minimum down payment: how much cash a buyer needs to close, and how
much home a given amount of savings can buy, halal vs conventional insured.

This is about ACCESS, not the cost of the same loan (that was step 4). A halal buyer must
put 20% down (Manzil: maximum finance-to-value 80%). A conventional buyer can use CMHC-insured
financing with the federal minimum down payment.

Rules (verified 28 Nov 2026)
  Federal minimum down payment (insured): 5% of the first $500,000, 10% of the part above,
    up to $1,499,999. From $1.5M: 20% and no insurance. (FCAC, CMHC)
  CMHC premium on the loan, by loan-to-value: <=80% none needed (uninsured),
    80.01-85% 2.80%, 85.01-90% 3.10%, 90.01-95% 4.00%. Added to the loan. (CMHC)
  Provincial sales tax on the premium, paid in cash at closing: Ontario 8%, Saskatchewan 6%,
    others 0% in this study. (CMHC: ON, QC and SK apply PST; it can't be added to the loan)
  Halal closing cash (Manzil calculator lines): appraisal $700, admin fee 2% of financing,
    legal $5,000, title $1,500, investment portfolio $1,000 (buyer's own money, but cash needed),
    land transfer tax with first-time relief on the buyer's 20% share.
  Conventional closing cash: legal $2,000, title $500 (middle of published ranges),
    land transfer tax with full first-time relief, PST on the CMHC premium.
  Home inspection is optional and left out of both.

Outputs
  Table 1: cash needed to close at $400k, $750k, $1.2M (Ontario, first-time buyer).
  Table 2: the most expensive home that $50k, $100k, $150k of savings can close on
           (cash only; income qualification is NOT modelled, which favours neither side
           in the same way, so read it as an upper bound for both).
  Table 3: 5-year cost of the insured conventional loan at the minimum down payment, for
           reference (insured contract rate 4.15%, BoC V122667780, Sep 2026).

Run:  python3 05_cash_to_close.py   (needs 02 and 03)
Writes data/cash_to_close.csv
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

PST_ON_PREMIUM = {"ON": 0.08, "Toronto": 0.08, "SK": 0.06, "BC": 0.0, "AB": 0.0}
INSURED_RATE = 0.0415


def min_down(price):
    if price >= 1500000:
        return 0.20 * price
    if price <= 500000:
        return 0.05 * price
    return 0.05 * 500000 + 0.10 * (price - 500000)


def cmhc_rate(ltv):
    if ltv <= 0.80:
        return 0.0
    if ltv <= 0.85:
        return 0.028
    if ltv <= 0.90:
        return 0.031
    return 0.040


def halal_cash(price, province="ON", fthb=True):
    down = 0.20 * price
    fin = price - down
    _, _, tax = ltt.net_transfer_cost(province, price, fin, fthb, 0.20)
    closing = 700 + 0.02 * fin + 5000 + 1500 + 1000 + tax
    return down + closing, down, closing


def conventional_cash(price, province="ON", fthb=True):
    down = min_down(price)
    loan = price - down
    ltv = loan / price
    premium = cmhc_rate(ltv) * loan
    pst = PST_ON_PREMIUM.get(province, 0.0) * premium
    _, _, tax = ltt.net_transfer_cost(province, price, loan + premium, fthb, 1.0)
    closing = 2000 + 500 + tax + pst
    return down + closing, down, closing, premium, loan + premium


def max_price(cash, fn, lo=50000, hi=3000000):
    """Largest price whose cash-to-close is <= cash (bisection; cash need rises with price)."""
    if fn(lo)[0] > cash:
        return 0.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid)[0] <= cash else (lo, mid)
    return lo


def main():
    rows = []
    print("TABLE 1. Cash needed to close, Ontario, first-time buyer")
    print(f"{'Price':>10}{'Halal down':>13}{'Halal closing':>15}{'Halal TOTAL':>13}"
          f"{'Conv. down':>12}{'Conv. closing':>15}{'Conv. TOTAL':>13}{'Extra cash':>12}")
    for price in [400000, 750000, 1200000]:
        h, hd, hc = halal_cash(price)
        c, cd, cc, prem, _ = conventional_cash(price)
        print(f"{price:>10,.0f}{hd:>13,.0f}{hc:>15,.0f}{h:>13,.0f}{cd:>12,.0f}{cc:>15,.0f}{c:>13,.0f}{h - c:>12,.0f}")
        rows.append({"table": "cash_to_close_ON_FTHB", "price_or_cash": price, "halal": round(h), "conventional": round(c),
                     "difference": round(h - c), "note": f"CMHC premium added to loan {prem:,.0f}"})

    print("\nTABLE 2. Most expensive home your savings can close on (cash only, Ontario, first-time buyer)")
    print(f"{'Savings':>10}{'Halal':>14}{'Conventional':>15}{'Halal as % of conv.':>21}")
    for cash in [50000, 100000, 150000]:
        h = max_price(cash, lambda p: halal_cash(p))
        c = max_price(cash, lambda p: conventional_cash(p))
        print(f"{cash:>10,.0f}{h:>14,.0f}{c:>15,.0f}{100 * h / c:>20.0f}%")
        rows.append({"table": "max_price_ON_FTHB", "price_or_cash": cash, "halal": round(h), "conventional": round(c),
                     "difference": round(h - c), "note": "income qualification not modelled"})

    print("\nTABLE 3. Reference: insured conventional loan at the minimum down payment, 5-year term")
    print(f"{'Price':>10}{'Loan incl. premium':>20}{'Premium':>10}{'Payment':>10}{'Interest 5 y':>14}")
    for price in [400000, 750000, 1200000]:
        _, _, _, prem, loan = conventional_cash(price)
        s = pe.term_summary(loan, INSURED_RATE, 2, 300, 60)
        print(f"{price:>10,.0f}{loan:>20,.0f}{prem:>10,.0f}{s['instalment']:>10,.0f}{s['cost_over_term']:>14,.0f}")
        rows.append({"table": "insured_reference", "price_or_cash": price, "halal": "", "conventional": round(s["cost_over_term"]),
                     "difference": "", "note": f"loan {loan:,.0f} incl. premium {prem:,.0f} at 4.15%"})

    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "cash_to_close.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["table", "price_or_cash", "halal", "conventional", "difference", "note"])
        w.writeheader()
        w.writerows(rows)
    print("\nSaved data/cash_to_close.csv")

    # Checks against published examples.
    assert min_down(750000) == 50000, "CMHC example: $750,000 needs $50,000"
    assert min_down(400000) == 20000 and min_down(600000) == 35000
    # Manzil calculator: closing costs $31,575 at $750k, which includes a $700 home inspection.
    # Inspection is optional and left out of both sides here, so the match is $31,575 - $700.
    assert abs(halal_cash(750000)[2] - (31575 - 700)) < 1, "no longer matches Manzil's calculator"


if __name__ == "__main__":
    main()
