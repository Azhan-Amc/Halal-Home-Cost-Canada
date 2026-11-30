"""
Step 3 - Land transfer tax and registration fees by province, for a conventional buyer
and for a co-ownership (Musharaka) buyer whose first-time-buyer relief is limited to
their ownership share.

Rules (verified 27 Nov 2026; sources in data/rates_and_fees.csv notes and the paper):
  Ontario LTT       0.5% to $55k, 1% to $250k, 1.5% to $400k, 2% to $2M, 2.5% above (ontario.ca)
  Ontario FTHB      refund up to $4,000
  Toronto MLTT      mirrors Ontario brackets up to $3M (higher tiers above $3M are NOT modelled:
                    the scenarios stop at $1.2M; the function raises an error above $3M)
  Toronto FTHB      rebate up to $4,475
  BC PTT            1% to $200k, 2% to $2M, 3% to $3M, +2% above $3M (residential)
  BC FTHB           full exemption up to $500k; $8,000 from $500k to $835k; phased out to $0 at $860k;
                    "only the percentage of interest that the first time home buyer(s) have is eligible"
  Alberta           no tax; land title fee $50 + $5 per $5,000 of value (rounded up),
                    mortgage registration $50 + $5 per $5,000 of the amount financed
  Saskatchewan      no tax; title fee $0 to $500, $25 to $6,300, 0.4% of value above

How co-ownership changes the bill (the study's policy question)
  - The tax is charged on the full price either way.
  - First-time-buyer relief is multiplied by the buyer's ownership share at purchase.
    In a Musharaka with 20% down, the buyer owns 20%, so the relief is 20% of the full amount.
    Ontario/Toronto proration follows Manzil's published calculator; BC proration is in the
    BC government's own rule above.
  - Alberta's mortgage registration fee is applied to the amount financed for both buyers.
    Whether a co-ownership facility registers a mortgage or a caveat in Alberta is to be confirmed.

Run:  python3 03_land_transfer_tax.py   (runs tests, then prints a comparison table)
Standard library only.
"""

import math
import sys


def marginal(value, brackets):
    """brackets: list of (upper_limit or None, rate). Tax on value by marginal brackets."""
    tax, lower = 0.0, 0.0
    for upper, rate in brackets:
        top = value if upper is None else min(value, upper)
        if top > lower:
            tax += (top - lower) * rate
        if upper is None or value <= upper:
            break
        lower = upper
    return tax


ON = [(55000, 0.005), (250000, 0.01), (400000, 0.015), (2000000, 0.02), (None, 0.025)]
BC = [(200000, 0.01), (2000000, 0.02), (3000000, 0.03), (None, 0.05)]  # 3% + 2% above $3M


def ontario(price, fthb, share):
    tax = marginal(price, ON)
    relief = min(tax, 4000) * share if fthb else 0.0
    return tax, relief


def toronto(price, fthb, share):
    if price > 3000000:
        raise ValueError("Toronto tiers above $3M are not modelled")
    tax = marginal(price, ON)
    relief = min(tax, 4475) * share if fthb else 0.0
    return tax, relief


def bc(price, fthb, share):
    tax = marginal(price, BC)
    if not fthb or price >= 860000:
        exempt = 0.0
    elif price <= 500000:
        exempt = tax
    elif price <= 835000:
        exempt = 8000.0
    else:
        exempt = 8000.0 * (860000 - price) / 25000
    return tax, exempt * share


def alberta(price, financed):
    title = 50 + 5 * math.ceil(price / 5000)
    mortgage = 50 + 5 * math.ceil(financed / 5000) if financed > 0 else 0
    return title + mortgage, 0.0


def saskatchewan(price):
    if price <= 500:
        fee = 0.0
    elif price <= 6300:
        fee = 25.0
    else:
        fee = 0.004 * price
    return fee, 0.0


def net_transfer_cost(province, price, financed, fthb, share):
    """Returns (gross tax or fees, first-time relief, net). share = buyer's ownership at purchase."""
    if province == "ON":
        gross, relief = ontario(price, fthb, share)
    elif province == "Toronto":
        g1, r1 = ontario(price, fthb, share)
        g2, r2 = toronto(price, fthb, share)
        gross, relief = g1 + g2, r1 + r2
    elif province == "BC":
        gross, relief = bc(price, fthb, share)
    elif province == "AB":
        gross, relief = alberta(price, financed)
    elif province == "SK":
        gross, relief = saskatchewan(price)
    else:
        raise ValueError(province)
    return gross, relief, gross - relief


def _check(label, got, expected, tol=0.5):
    ok = abs(got - expected) <= tol
    print(f"  {'OK  ' if ok else 'FAIL'} {label:<52} got {got:>10,.2f}  expected {expected:>10,.2f}")
    return ok


def run_tests():
    print("Tests against published figures:")
    r = []
    # Ontario quick formula on ontario.ca: VOC x 0.02 - 3,525 for $400k-$2M.
    r.append(_check("ON tax, $750,000 (ontario.ca formula)", ontario(750000, False, 1)[0], 750000 * 0.02 - 3525))
    # Manzil calculator, Ontario $750k, FTHB, 20% share: LTT $11,475, refund $800, net $10,675.
    g, rel, net = net_transfer_cost("ON", 750000, 600000, True, 0.20)
    r.append(_check("ON FTHB refund at 20% share (Manzil calculator)", rel, 800))
    r.append(_check("ON net LTT at 20% share (Manzil calculator)", net, 10675))
    # Ratehub example: $300,000 in Ontario -> $2,975.
    r.append(_check("ON tax, $300,000 (Ratehub example)", ontario(300000, False, 1)[0], 2975))
    # BC: $3,000,000 -> $68,000; above $3M the rate is 3% + 2% = 5%, so $3,500,000 -> $93,000
    # (Pax Law 2026 table: $68,000 + 5% of $500,000).
    r.append(_check("BC tax, $3,000,000", bc(3000000, False, 1)[0], 68000))
    r.append(_check("BC tax, $3,500,000 (Pax Law 2026 table)", bc(3500000, False, 1)[0], 93000))
    # BC FTHB: $847,500 is halfway through the phase-out -> $4,000 exemption at 100% share.
    r.append(_check("BC FTHB exemption, $847,500, 100% share", bc(847500, True, 1)[1], 4000))
    # Alberta (CBC/Alberta Title Talk): $450,000 property with $405,000 mortgage -> $955.
    r.append(_check("AB fees, $450,000 with $405,000 financed (CBC)", alberta(450000, 405000)[0], 955))
    # Saskatchewan: 0.4% of $700,000 -> $2,800.
    r.append(_check("SK title fee, $700,000", saskatchewan(700000)[0], 2800))
    if not all(r):
        print("\nTests failed. Fix before using.")
        sys.exit(1)
    print("All tests passed.\n")


def main():
    run_tests()
    print("First-time buyer, 20% down: conventional (relief on 100%) vs co-ownership (relief on 20% share)")
    print(f"{'Province':<9}{'Price':>11}{'Gross':>10}{'Conv. net':>12}{'Halal net':>12}{'Extra cost':>12}")
    for prov in ["ON", "Toronto", "BC", "AB", "SK"]:
        for price in [400000, 750000, 1200000]:
            fin = price * 0.8
            g, _, conv = net_transfer_cost(prov, price, fin, True, 1.0)
            _, _, hal = net_transfer_cost(prov, price, fin, True, 0.20)
            print(f"{prov:<9}{price:>11,.0f}{g:>10,.0f}{conv:>12,.0f}{hal:>12,.0f}{hal - conv:>12,.0f}")


if __name__ == "__main__":
    main()
