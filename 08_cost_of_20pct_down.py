"""
Step 8 - Piece (g): what the 20% minimum down payment costs in dollars, not just in access.

Question
  Step 5 showed the 20% rule limits WHICH home a halal buyer can afford. This step asks a
  different question: for a household that COULD close either way, what does being forced
  to put 20% down cost over the 5-year term, compared with an insured conventional buyer
  who puts the federal minimum down and keeps the rest of the cash?

Method (fixed before running)
  Three buyers, same home, same starting cash W (= the halal buyer's cash to close):
    H  halal Musharaka, 20% down, 6.85% monthly compounding (Manzil)
    U  conventional uninsured, 20% down, 4.66% semi-annual (BoC V122667786, Sep 2026)
    I  conventional insured, minimum down, 4.15% semi-annual (BoC V122667780, Sep 2026),
       CMHC premium added to the loan, PST on the premium paid in cash
  Each buyer invests whatever cash it does not need at closing, and every month invests the
  difference between the highest payment of the three and its own payment. After 60 months:
      net position = investment account - balance owed      (the home is the same for all)
  The gap between two buyers' net positions is the full 5-year cost of one path vs the other.
  Check: at a 0% return, H vs U must reproduce step 4's $86,189 (same inputs, other method).

  The one free input is the return r earned on the cash a buyer keeps. Instead of picking one,
  the main result is the BREAK-EVEN return: the r at which U and I end in the same place.
    - below break-even, putting 20% down is cheaper than going insured (the rule costs nothing
      in dollars; it is only an access barrier);
    - above it, the 20% rule has a real dollar cost.
  For illustration, a grid fixed in advance: r = 0%, 3%, 5% a year (monthly compounding).
  0% is a halal household holding cash, which has no T-bill equivalent (see the CEM paper).

  Piece (g) = net position of I minus net position of U (insured vs uninsured, both
  conventional), so it isolates the down-payment rule and leaves the halal pricing out.

Run:  python3 08_cost_of_20pct_down.py   (needs 02, 03, 05)
Writes data/cost_of_20pct_down.csv and data/step8_output.txt
"""

import csv
import importlib.util
import io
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
cc = load("05_cash_to_close")

HALAL_RATE, UNINS_RATE, INS_RATE = 0.0685, 0.0466, 0.0415
AMORT, TERM = 300, 60
GRID = [0.00, 0.03, 0.05]
# Manzil's closing lines include a $1,000 "investment portfolio": cash needed at closing but
# still the buyer's money (step 5), so it stays in the halal buyer's net position, at face value.
PORTFOLIO_HELD = 1000


def paths(price, province="ON", fthb=True):
    """Cash at closing, monthly payment and balance at renewal for H, U, I."""
    # Halal: same cash-to-close as step 5 (down + Manzil closing lines)
    h_cash, h_down, _ = cc.halal_cash(price, province, fthb)
    h = pe.term_summary(price - h_down, HALAL_RATE, 12, AMORT, TERM)
    # Uninsured conventional, 20% down
    u_down = 0.20 * price
    _, _, u_tax = ltt.net_transfer_cost(province, price, price - u_down, fthb, 1.0)
    u_cash = u_down + 2000 + 500 + u_tax
    u = pe.term_summary(price - u_down, UNINS_RATE, 2, AMORT, TERM)
    # Insured conventional, minimum down (step 5's function)
    i_cash, _, _, _, i_loan = cc.conventional_cash(price, province, fthb)
    i = pe.term_summary(i_loan, INS_RATE, 2, AMORT, TERM)
    return {"H": (h_cash, h["instalment"], h["balance_end"]),  # see PORTFOLIO_HELD below
            "U": (u_cash, u["instalment"], u["balance_end"]),
            "I": (i_cash, i["instalment"], i["balance_end"])}


def net_positions(p, r):
    W = max(v[0] for v in p.values())
    pmax = max(v[1] for v in p.values())
    m = r / 12
    out = {}
    for k, (cash, pay, bal) in p.items():
        acct = W - cash
        for _ in range(TERM):
            acct = acct * (1 + m) + (pmax - pay)
        out[k] = acct - bal + (PORTFOLIO_HELD if k == "H" else 0)
    return out


def break_even(p, a="I", b="U", lo=-0.05, hi=0.30):
    f = lambda r: net_positions(p, r)[a] - net_positions(p, r)[b]
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def main():
    buf = io.StringIO()
    def say(s=""):
        print(s)
        buf.write(s + "\n")

    # Validation against step 4
    p750 = paths(750000)
    n0 = net_positions(p750, 0.0)
    gap_hu = n0["U"] - n0["H"]
    say(f"Check: halal vs uninsured at r=0, $750k ON FTHB = {gap_hu:,.0f}  (step 4: 86,189)")
    if abs(gap_hu - 86189) > 2:
        say("FAIL: does not reproduce step 4. Stop.")
        sys.exit(1)
    say("OK\n")

    rows = []
    say("TABLE A. Inputs, Ontario, first-time buyer")
    say(f"{'Price':>10}{'Buyer':>8}{'Cash at close':>15}{'Payment':>10}{'Balance at renewal':>20}")
    for price in [400000, 750000, 1200000]:
        p = paths(price)
        for k, name in [("H", "halal"), ("U", "unins."), ("I", "insured")]:
            c, pay, bal = p[k]
            say(f"{price:>10,.0f}{name:>8}{c:>15,.0f}{pay:>10,.0f}{bal:>20,.0f}")

    say("\nTABLE B. 5-year cost of the first path vs the second, by return on kept cash (+ = first costs more)")
    say(f"{'Price':>10}{'r':>6}{'Halal vs unins.':>17}{'Halal vs insured':>18}{'(g) Unins. vs insured':>23}")
    for price in [400000, 750000, 1200000]:
        p = paths(price)
        for r in GRID:
            n = net_positions(p, r)
            hu, hi_, g = n["U"] - n["H"], n["I"] - n["H"], n["I"] - n["U"]
            say(f"{price:>10,.0f}{100*r:>5.0f}%{hu:>17,.0f}{hi_:>18,.0f}{g:>23,.0f}")
            rows.append({"price": price, "return": r, "halal_vs_uninsured": round(hu),
                         "halal_vs_insured": round(hi_), "g_uninsured_vs_insured": round(g)})

    say("\nTABLE C. Break-even return on kept cash (insured and 20%-down conventional end equal)")
    say(f"{'Price':>10}{'Break-even r':>15}")
    for price in [400000, 750000, 1200000]:
        be = break_even(paths(price))
        say(f"{price:>10,.0f}{('none in range' if be is None else f'{100*be:.2f}%'):>15}")
        rows.append({"price": price, "return": "break_even", "halal_vs_uninsured": "",
                     "halal_vs_insured": "", "g_uninsured_vs_insured": "" if be is None else round(be, 5)})

    say("\nReading: (g) > 0 means the insured buyer ends richer, so the 20% rule costs the halal")
    say("buyer that much on top of step 4. (g) < 0 means putting 20% down is cheaper in dollars.")

    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "cost_of_20pct_down.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(DATA, "step8_output.txt"), "w", encoding="utf-8") as f:
        f.write(buf.getvalue())
    print("\nSaved data/cost_of_20pct_down.csv and data/step8_output.txt")


if __name__ == "__main__":
    main()
