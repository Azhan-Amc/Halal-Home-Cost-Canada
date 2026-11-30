"""
Step 6a - Download the history of halal and conventional rates.

What it downloads (into data/rate_history/)
  1. Every archived snapshot of the halal providers' rate pages in the Internet Archive
     (one per month at most), saved as raw HTML/PDF plus a plain-text copy:
        eqraz.com/rates, manzil rate pages and the Manzil rate sheet PDF.
     The list of snapshots found is saved in snapshots.csv.
  2. Bank of Canada monthly series, full history, as CSV:
        V122667786  new uninsured fixed 5y+ mortgages, funds advanced (contract rate)
        V122667780  new insured fixed 5y+ mortgages, funds advanced
        V80691335   conventional 5-year posted rate (weekly)

Nothing is parsed here. Step 6b reads the saved pages, so the raw evidence is kept.

Run (from this folder, needs internet):
  python3 06_download_rate_history.py
It is polite to the Internet Archive: one request every 2 seconds. Expect a few minutes.
Standard library only.
"""

import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "rate_history")
UA = {"User-Agent": "IIR research (azhan.amc@gmail.com)"}

ARCHIVE_TARGETS = [
    ("eqraz", "eqraz.com/rates", "exact"),
    ("eqraz", "eqraz.com/rates/", "exact"),
    ("manzil", "manzil.ca/en/homes", "prefix"),
    ("manzil", "manzil.ca/en/halal-mortgage", "prefix"),
    ("manzil", "manzil.co/ca/halal-homes", "prefix"),
    ("manzil", "manzil.ca/home-financing", "prefix"),
    ("manzil_sheet", "salaam.manzil.ca/hubfs/Manzil CA Website - Documents/Manzil Mortgage Rate Sheet.pdf", "exact"),
]

BOC_SERIES = ["V122667786", "V122667780", "V80691335"]


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                print(f"    failed: {url[:90]} ({e})")
                return None
            time.sleep(5 * (i + 1))


def html_to_text(raw):
    t = raw.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    os.makedirs(OUT, exist_ok=True)
    found = []

    print("1. Internet Archive snapshots")
    for provider, url, match in ARCHIVE_TARGETS:
        q = {"url": url, "output": "json", "fl": "timestamp,original,statuscode,mimetype",
             "filter": "statuscode:200", "collapse": "timestamp:6"}
        if match == "prefix":
            q["matchType"] = "prefix"
        raw = get("https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q))
        time.sleep(2)
        if not raw:
            continue
        try:
            rows = json.loads(raw)[1:]
        except json.JSONDecodeError:
            print(f"  {url}: unreadable index")
            continue
        print(f"  {url}: {len(rows)} snapshots")
        for ts, original, status, mime in rows:
            found.append((provider, ts, original, mime))

    with open(os.path.join(OUT, "snapshots.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["provider", "timestamp", "original", "mimetype", "saved_as"])
        for provider, ts, original, mime in found:
            ext = "pdf" if "pdf" in mime else "html"
            name = f"{provider}_{ts}.{ext}"
            path = os.path.join(OUT, name)
            if not os.path.exists(path):
                raw = get(f"https://web.archive.org/web/{ts}id_/{original}")
                time.sleep(2)
                if raw is None:
                    name = "FAILED"
                else:
                    with open(path, "wb") as g:
                        g.write(raw)
                    if ext == "html":
                        with open(path[:-5] + ".txt", "w", encoding="utf-8") as g:
                            g.write(html_to_text(raw))
            w.writerow([provider, ts, original, mime, name])
    print(f"  saved {len(found)} snapshots")

    print("2. Bank of Canada series")
    for s in BOC_SERIES:
        raw = get(f"https://www.bankofcanada.ca/valet/observations/{s}/csv")
        if raw:
            with open(os.path.join(OUT, f"boc_{s}.csv"), "wb") as g:
                g.write(raw)
            print(f"  {s}: saved")

    print("\nDone. Tell Claude 'downloaded' so it can read data/rate_history/.")


if __name__ == "__main__":
    main()
