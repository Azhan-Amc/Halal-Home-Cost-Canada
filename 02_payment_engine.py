"""
Step 2 - Payment engine: monthly instalment, profit/interest paid, principal repaid and
balance at the end of the term, for any rate, compounding, amortization and term.

Used by every later step, so it is tested first against numbers published by Manzil's
own calculator (Ontario, $750,000 price, $150,000 down, 6.85%, 25-year amortization, 5-year term):
    monthly instalment   $4,183
    profit over term     $196,918
    shares acquired      $54,088
    outstanding at end   $545,912
If any of these is off by more than $1, the script stops with an error.

Compounding conventions
  - Manzil: monthly (the published figures are only reproduced with monthly compounding).
  - Conventional Canadian fixed mortgages: semi-annual, not in advance.
  The monthly rate for semi-annual compounding is (1 + r/2)^(1/6) - 1.

Run:  python3 02_payment_engine.py      (runs the tests and prints an example)
Standard library only.
"""

import sys


def monthly_rate(annual_rate, times_per_year):
    """Annual nominal rate (0.0685 = 6.85%) -> effective monthly rate."""
    if times_per_year == 12:
        return annual_rate / 12
    return (1 + annual_rate / times_per_year) ** (times_per_year / 12) - 1


def instalment(principal, annual_rate, times_per_year, amort_months):
    i = monthly_rate(annual_rate, times_per_year)
    if i == 0:
        return principal / amort_months
    return principal * i / (1 - (1 + i) ** -amort_months)


def term_summary(principal, annual_rate, times_per_year, amort_months, term_months):
    """Exact month-by-month schedule over the term (payments not rounded)."""
    i = monthly_rate(annual_rate, times_per_year)
    pay = instalment(principal, annual_rate, times_per_year, amort_months)
    bal, cost, repaid = principal, 0.0, 0.0
    for _ in range(term_months):
        charge = bal * i
        cost += charge
        repaid += pay - charge
        bal -= pay - charge
    return {
        "instalment": pay,
        "cost_over_term": cost,          # profit (halal) or interest (conventional)
        "principal_repaid": repaid,      # shares acquired (musharaka) or principal
        "balance_end": bal,
        "effective_annual_rate": (1 + i) ** 12 - 1,
    }


def full_amortization_cost(principal, annual_rate, times_per_year, amort_months):
    pay = instalment(principal, annual_rate, times_per_year, amort_months)
    return pay * amort_months - principal


def _check(label, got, expected, tol=1.0):
    ok = abs(got - expected) <= tol
    print(f"  {'OK  ' if ok else 'FAIL'} {label:<28} got {got:>12,.2f}   expected {expected:>12,.0f}")
    return ok


def run_tests():
    print("Test against Manzil's calculator (ON, $600,000 financed, 6.85%, 25 y, 5-y term):")
    s = term_summary(600000, 0.0685, 12, 300, 60)
    full = full_amortization_cost(600000, 0.0685, 12, 300)
    results = [
        _check("monthly instalment", s["instalment"], 4183),
        _check("profit over term", s["cost_over_term"], 196918),
        _check("shares acquired", s["principal_repaid"], 54088),
        _check("outstanding at renewal", s["balance_end"], 545912),
        _check("total profit, full amort.", full, 655031),
    ]
    # Internal consistency: payments = cost + principal over the term.
    s2 = term_summary(400000, 0.0466, 2, 300, 60)
    lhs = s2["instalment"] * 60
    results.append(_check("payments = cost + principal", lhs, s2["cost_over_term"] + s2["principal_repaid"], 0.01))
    # Zero-rate edge case.
    s3 = term_summary(300000, 0.0, 12, 300, 60)
    results.append(_check("zero rate: balance", s3["balance_end"], 240000, 0.01))
    if not all(results):
        print("\nTests failed. Do not use the engine until this is fixed.")
        sys.exit(1)
    print("All tests passed.\n")


def main():
    run_tests()
    print("Example, same home, 5-year term:")
    print(f"  {'':<38}{'instalment':>12}{'cost 5 y':>12}{'balance':>12}{'eff. rate':>11}")
    for label, r, comp in [("Manzil Musharaka 6.85% (monthly)", 0.0685, 12),
                           ("Conventional uninsured 4.66% (semi)", 0.0466, 2)]:
        s = term_summary(600000, r, comp, 300, 60)
        print(f"  {label:<38}{s['instalment']:>12,.0f}{s['cost_over_term']:>12,.0f}"
              f"{s['balance_end']:>12,.0f}{100 * s['effective_annual_rate']:>10.2f}%")


if __name__ == "__main__":
    main()
