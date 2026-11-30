"""
Step 1 - One table of every rate and fee the study uses, each with its source and date.

Writes data/rates_and_fees.csv

Why a script and not a spreadsheet: every number in the paper must trace back to a
dated public source. When a provider changes its rates, edit the lines below (keep the
old line, change "status" to "superseded") and rerun; nothing else in the study is typed by hand.

Run:  python3 01_rates_and_fees.py
Standard library only.
"""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

# provider, product, item, term_years, value, unit, effective_date, source, status, note
ROWS = [
    # ---- Manzil: rate sheet PDF "Manzil Mortgage Rate Sheet", effective Nov 26 2026
    ("Manzil", "Musharaka", "profit_rate", 2, 6.70, "% per year", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", "'from' rate, subject to underwriting"),
    ("Manzil", "Musharaka", "profit_rate", 3, 6.75, "% per year", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", "'from' rate"),
    ("Manzil", "Musharaka", "profit_rate", 4, 6.85, "% per year", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", "'from' rate"),
    ("Manzil", "Musharaka", "profit_rate", 5, 6.85, "% per year", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", "'from' rate"),
    ("Manzil", "Musharaka", "max_finance_to_value", "", 80, "%", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", "i.e. 20% minimum down payment"),
    ("Manzil", "Musharaka", "max_financing", "", 1500000, "CAD", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", ""),
    ("Manzil", "Musharaka", "max_amortization", "", 25, "years", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", ""),
    ("Manzil", "Musharaka", "min_credit_score", "", 680, "score", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current", ""),
    ("Manzil", "Musharaka", "prepayment", "", "", "text", "2026-11-26", "manzil.co/ca/rates (rate sheet PDF)", "current",
     "prepayments allowed per 'Prepayment Privileges'; paying off early = terminate the whole facility at the Early Termination Sale Price (rate sheet)"),
    ("Manzil", "Musharaka", "compounding", "", 12, "times per year", "2026-11-27", "manzil.co calculator (reproduced to the dollar)", "current", "monthly"),
    ("Manzil", "Musharaka", "admin_fee", "", 2.0, "% of financing", "2026-11-27", "manzil.co/ca/halal-homes/calculator, Closing costs tab", "current", ""),
    ("Manzil", "Musharaka", "legal_fees", "", 5000, "CAD", "2026-11-27", "manzil.co calculator, Closing costs tab", "current", "Manzil's and buyer's lawyer, all-in estimate"),
    ("Manzil", "Musharaka", "title_insurance", "", 1500, "CAD", "2026-11-27", "manzil.co calculator, Closing costs tab", "current", ""),
    ("Manzil", "Musharaka", "appraisal", "", 700, "CAD", "2026-11-27", "manzil.co calculator, Closing costs tab", "current", "required by Manzil"),
    ("Manzil", "Musharaka", "investment_portfolio_at_closing", "", 1000, "CAD", "2026-11-27", "manzil.co calculator, Closing costs tab", "current",
     "opened in buyer's name; to confirm whether it is a cost or the buyer's own money"),
    ("Manzil", "Musharaka", "fthb_ltt_refund_basis", "", "", "text", "2026-11-27", "manzil.co calculator, Closing costs tab", "current",
     "first-time-buyer LTT refund prorated to buyer's ownership share"),

    # ---- Eqraz: eqraz.com/rates, effective Nov 13 2026 (posted rates; fees and down payment not published)
    ("Eqraz", "Murabaha", "profit_rate", 1, 7.05, "% per year", "2026-11-13", "eqraz.com/rates", "current", "posted rate"),
    ("Eqraz", "Murabaha", "profit_rate", 2, 7.30, "% per year", "2026-11-13", "eqraz.com/rates", "current", "posted rate"),
    ("Eqraz", "Murabaha", "profit_rate", 3, 7.35, "% per year", "2026-11-13", "eqraz.com/rates", "current", "posted rate"),
    ("Eqraz", "Murabaha", "profit_rate", 4, 7.45, "% per year", "2026-11-13", "eqraz.com/rates", "current", "posted rate"),
    ("Eqraz", "Murabaha", "profit_rate", 5, 7.55, "% per year", "2026-11-13", "eqraz.com/rates", "current", "posted rate; fees/down payment asked by email"),

    # ---- Conventional: Bank of Canada
    ("Bank of Canada", "Conventional uninsured", "contract_rate", "5+", 4.66, "% per year", "2026-09", "BoC funds advanced, V122667786", "current", "volume-weighted average, new uninsured fixed 5y and over"),
    ("Bank of Canada", "Conventional uninsured", "contract_rate", "3-<5", 4.20, "% per year", "2026-09", "BoC funds advanced, V122667785", "current", ""),
    ("Bank of Canada", "Conventional insured", "contract_rate", "5+", 4.15, "% per year", "2026-09", "BoC funds advanced, V122667780", "current", ""),
    ("Bank of Canada", "Conventional posted", "posted_rate", 5, 6.19, "% per year", "2026-11-25", "BoC posted rates, V80691335", "current", "upper bound; few borrowers pay it"),
    ("Canada (Interest Act s.6)", "Conventional", "compounding", "", 2, "times per year", "", "Interest Act, R.S.C. 1985, c. I-15, s. 6", "current", "semi-annual, not in advance"),
]

FIELDS = ["provider", "product", "item", "term_years", "value", "unit", "effective_date", "source", "status", "note"]


def main():
    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, "rates_and_fees.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(ROWS)
    print(f"Saved {path} ({len(ROWS)} rows)")


if __name__ == "__main__":
    main()
