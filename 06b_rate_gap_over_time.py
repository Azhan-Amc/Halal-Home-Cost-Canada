"""
Step 6b - The halal-conventional rate gap over time.

Reads data/rate_history/ (made by step 6a) and writes
  data/rate_gap_monthly.csv   one row per month: Eqraz 5-year rate, Manzil 5-year rate (on the
                              months a dated rate sheet exists), Bank of Canada uninsured and
                              insured 5y+ contract rates, and the gaps.
  data/rate_gap_summary.txt   the tables for the paper.

Rules fixed before reading any number
  - The 5-year fixed term is compared, because it is the term in steps 4 and 5.
  - Eqraz: its rate page published a table of monthly POSTED rates. Three table layouts were
    used over time ("MM-01-YYYY" with 2-5 year columns; "Mon-01-YYYY" and "Mon-YYYY" with 1-5
    year columns); the last number in each row is the 5-year rate. The 2026 page shows a
    "Posted Profit Rate" and a lower "Special Offer"; the posted rate is used for consistency,
    and the special offer is reported beside it. Nov 2026 = 7.55% posted (step 1).
    If two snapshots give a different rate for the same month, the LATER snapshot is used
    (the provider's own later record of that month) and every conflict is listed.
    [Rule changed on 28 Nov 2026 after the first run stopped on Feb 2025 (8.19% in a snapshot
    taken Feb 17, 8.29% in the May snapshot): a rate set mid-month. The original rule was
    "stop on any conflict".]
  - Manzil: dated rate sheets only (effective dates May 29 2025, Jul 24 2025, Nov 27 2025,
    Nov 26 2026). A rate applies to the month of its effective date. The June 2026 web
    calculator default (6.99%) is not used, because its term is not stated.
  - Conventional: Bank of Canada funds-advanced contract rates, fixed 5 years and over,
    uninsured (V122667786) and insured (V122667780), monthly.
  - Gap = halal rate minus conventional uninsured rate, in percentage points. No compounding
    adjustment here (step 4 showed it adds about 0.1 point for Manzil).

Run:  python3 06b_rate_gap_over_time.py
Standard library only.
"""

import csv
import glob
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RH = os.path.join(HERE, "data", "rate_history")
CONFLICTS = []  # (month, earlier rate, earlier file, later rate, later file)
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}

MANZIL = {  # month -> 5-year rate, from dated rate sheets
    "2025-05": 6.80,   # effective May 29 2025 (archived sheet)
    "2025-07": 7.10,   # effective Jul 24 2025 (archived sheet)
    "2025-11": 6.70,   # effective Nov 27 2025 (archived sheet)
    "2026-11": 6.85,   # effective Nov 26 2026 (current sheet, step 1)
}


def read_boc(series):
    path = os.path.join(RH, f"boc_{series}.csv")
    out, started = {}, False
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if row[:1] == ["date"]:
                started = True
                continue
            if started and len(row) == 2 and row[1]:
                out[row[0][:7]] = float(row[1])
    return out


def parse_eqraz():
    rates, sources = {}, {}
    special = {}
    pat_a = re.compile(r"\b(\d{2})-01-(20\d{2})((?: \d{1,2}\.\d{2}){4})\b")              # MM-01-YYYY, 2-5 y
    pat_b = re.compile(r"\b([A-Z][a-z]{2})-(?:01-)?(20\d{2})((?: \d{1,2}\.\d{2}){5})\b")  # Mon-(01-)YYYY, 1-5 y
    pat_d = re.compile(r"5 Year (\d{1,2}\.\d{2})% (\d{1,2}\.\d{2})%")
    pat_eff = re.compile(r"Effective date: ([A-Z][a-z]+) \d{1,2}, (20\d{2})")
    full = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7,
            "August": 8, "September": 9, "October": 10, "November": 11, "December": 12}

    def add(month, rate, src):
        # Files are read oldest first, so a later snapshot overwrites an earlier one.
        if month in rates and abs(rates[month] - rate) > 1e-9:
            CONFLICTS.append((month, rates[month], sources[month], rate, src))
        rates[month], sources[month] = rate, src

    for path in sorted(glob.glob(os.path.join(RH, "eqraz_*.txt"))):
        src = os.path.basename(path)
        text = open(path, encoding="utf-8").read()
        for mm, yyyy, nums in pat_a.findall(text):
            add(f"{yyyy}-{mm}", float(nums.split()[-1]), src)
        for mon, yyyy, nums in pat_b.findall(text):
            if mon in MONTHS:
                add(f"{yyyy}-{MONTHS[mon]:02d}", float(nums.split()[-1]), src)
        d, e = pat_d.search(text), pat_eff.search(text)
        if d and e:
            month = f"{e.group(2)}-{full[e.group(1)]:02d}"
            add(month, float(d.group(1)), src)
            special[month] = float(d.group(2))
    add("2026-11", 7.55, "eqraz.com/rates, effective 2026-11-13 (step 1)")
    return rates, sources, special


def main():
    unins, ins = read_boc("V122667786"), read_boc("V122667780")
    eq, eq_src, eq_special = parse_eqraz()
    months = sorted(set(eq) | set(MANZIL))

    rows = []
    for m in months:
        c = unins.get(m)
        r = {"month": m, "eqraz_5y_posted": eq.get(m, ""), "eqraz_special": eq_special.get(m, ""),
             "manzil_5y": MANZIL.get(m, ""), "boc_uninsured_5y": c if c is not None else "",
             "boc_insured_5y": ins.get(m, ""),
             "gap_eqraz": round(eq[m] - c, 2) if (m in eq and c is not None) else "",
             "gap_manzil": round(MANZIL[m] - c, 2) if (m in MANZIL and c is not None) else "",
             "eqraz_source": eq_src.get(m, "")}
        rows.append(r)

    with open(os.path.join(HERE, "data", "rate_gap_monthly.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    lines = []
    p = lines.append
    p("HALAL 5-YEAR RATE vs BANK OF CANADA UNINSURED 5y+ CONTRACT RATE (percentage points)\n")
    p(f"{'Month':<9}{'Eqraz':>8}{'Manzil':>8}{'BoC unins.':>12}{'Gap Eqraz':>11}{'Gap Manzil':>12}")
    for r in rows:
        def fmt(v, w):
            return f"{v:>{w}.2f}" if v != "" else f"{'':>{w}}"
        p(f"{r['month']:<9}{fmt(r['eqraz_5y_posted'], 8)}{fmt(r['manzil_5y'], 8)}{fmt(r['boc_uninsured_5y'], 12)}"
          f"{fmt(r['gap_eqraz'], 11)}{fmt(r['gap_manzil'], 12)}")
    if not unins.get("2026-11"):
        p("\nNote: BoC data end in 2026-09; Nov 2026 gaps are left blank (see step 4 for Sep 2026 rate).")

    ge = [r["gap_eqraz"] for r in rows if r["gap_eqraz"] != ""]
    gm = [r["gap_manzil"] for r in rows if r["gap_manzil"] != ""]
    p("\nSUMMARY")
    if ge:
        p(f"  Eqraz : {len(ge)} months, gap mean {statistics.mean(ge):.2f}, min {min(ge):.2f}, max {max(ge):.2f}")
        by_year = {}
        for r in rows:
            if r["gap_eqraz"] != "":
                by_year.setdefault(r["month"][:4], []).append(r["gap_eqraz"])
        for y, v in sorted(by_year.items()):
            p(f"          {y}: mean gap {statistics.mean(v):.2f} ({len(v)} months)")
    if gm:
        p(f"  Manzil: {len(gm)} dated sheets with BoC data, gap mean {statistics.mean(gm):.2f}, min {min(gm):.2f}, max {max(gm):.2f}")
    # Does the halal rate move with the conventional rate? Correlation of monthly changes.
    pairs = [(eq[m], unins[m]) for m in sorted(eq) if m in unins]
    if len(pairs) > 3:
        x = [a for a, _ in pairs]
        y = [b for _, b in pairs]
        p(f"  Level correlation, Eqraz vs BoC uninsured over {len(pairs)} months: {statistics.correlation(x, y):.2f}")
    p(f"\n  Conflicts between snapshots (later one used): {len(CONFLICTS)}")
    for m, r1, f1, r2, f2 in CONFLICTS:
        p(f"    {m}: {r1:.2f} in {f1} -> {r2:.2f} in {f2}")
    if eq_special:
        for m, v in sorted(eq_special.items()):
            p(f"  Eqraz special offer {m}: {v:.2f}% (posted {eq[m]:.2f}%)")

    out = "\n".join(lines)
    print(out)
    with open(os.path.join(HERE, "data", "rate_gap_summary.txt"), "w", encoding="utf-8") as f:
        f.write(out + "\n")


if __name__ == "__main__":
    main()
