# What Does a Halal Home Cost in Canada?

Code and data for IIR Working Paper 2026-06, *What Does a Halal Home Cost in Canada? The Published Price of a Shariah-Compliant Home Financing Product, and Where It Comes From*, by Mohammad Azhan Chowdhry (ORCID [0009-0002-6599-5574](https://orcid.org/0009-0002-6599-5574)), Islamic Investment Research.

The paper compares a Musharaka (co-ownership) home financing product with a conventional uninsured mortgage on the same home and the same amount financed, using only published prices. Every number in the paper is produced by the scripts below from dated public sources. Each rate and fee is listed with its source and date in `data/rates_and_fees.csv`.

**Main results (base case: Ontario, \$750,000 home, 20% down, first-time buyer, 5-year term)**

| | Conventional | Halal product |
| --- | ---: | ---: |
| Rate | 4.66% (Bank of Canada average, Sep 2026) | 6.85% ("from" rate, Nov 2026) |
| Monthly payment | \$3,374 | \$4,183 |
| Effective annual financing cost, excluding taxes | 4.71% | 7.81% |
| Effective annual cost, including net land transfer tax | 5.03% | 8.31% |
| Extra cost over 5 years | | \$86,189 |
| Cash needed to close (conventional: insured, minimum down) | \$62,215 | \$180,875 |

Where the extra \$86,189 comes from: profit rate and monthly compounding 77%, provider administration fee 14%, extra legal, title and appraisal 5%, first-time-buyer tax relief limited to the buyer's 20% share 4%.

## How to run

Python 3, standard library only, except step 7, which needs `matplotlib` for the figures.

```
python3 01_rates_and_fees.py
python3 02_payment_engine.py
python3 03_land_transfer_tax.py
python3 04_cost_breakdown.py
python3 05_cash_to_close.py
python3 06_download_rate_history.py      # optional: re-downloads the archived rate pages (needs internet)
python3 06b_rate_gap_over_time.py
python3 07_scenarios_and_robustness.py
python3 08_cost_of_20pct_down.py
python3 09_referee_checks.py
```

The archived pages that step 6 downloads are already in `data/rate_history/`, so step 6 can be skipped. Each script stops if one of its checks against a published figure fails.

## Files

| Step | File | What it does |
| --- | --- | --- |
| 1 | `01_rates_and_fees.py` | One table of every rate and fee used, with source and date |
| 2 | `02_payment_engine.py` | Payments, profit or interest, and balances; tested against the provider's own calculator to the dollar |
| 3 | `03_land_transfer_tax.py` | Land transfer tax and registration fees (Ontario, Toronto, BC, Alberta, Saskatchewan), with first-time-buyer relief limited to the co-owner's share; tested against published examples |
| 4 | `04_cost_breakdown.py` | Splits the extra 5-year cost into rate, compounding, admin fee, legal and title, and land transfer tax |
| 5 | `05_cash_to_close.py` | Cash needed to close, halal vs insured conventional, and the highest price a given amount of savings covers at closing (cash only; income qualification not modelled) |
| 6 | `06_download_rate_history.py` | Downloads archived halal rate pages (Internet Archive) and Bank of Canada series |
| 6b | `06b_rate_gap_over_time.py` | Gap between published halal rates and the conventional rate in every archived observation |
| 7 | `07_scenarios_and_robustness.py` | 90 scenarios (jurisdiction, price, buyer type, term), robustness checks, figures |
| 8 | `08_cost_of_20pct_down.py` | Whether the 20% minimum down payment costs money, not just access: the break-even return on kept cash (7.6% to 8.2%) |
| 9 | `09_referee_checks.py` | Checks requested in review: decomposition in every order, effective annual cost with and without tax, joint sensitivity, scenario extremes, closing-cost items, observation-level rate table |

Outputs are in `data/` (CSV tables and the printed output of each step) and `paper/` (figures).

## Data sources

- Halal product: Manzil Musharaka rate sheet (26 Nov 2026) and online calculator (27 Nov 2026); archived rate sheets (2025).
- Second provider: Eqraz rate page, current and archived monthly tables (Dec 2022 to Feb 2026).
- Conventional: Bank of Canada series V122667786 (uninsured fixed 5 years and over), V122667780 (insured), V80691335 (posted rate).
- Down payment and insurance: Financial Consumer Agency of Canada, CMHC.
- Land transfer tax: Ontario Ministry of Finance, City of Toronto, British Columbia, Alberta and Saskatchewan land titles.

Archived provider pages are kept as downloaded so the evidence for every historical rate can be checked; `data/rate_observations.csv` gives the archive address of each observation.

## Notes

- Published prices only: the halal rate is an advertised "from" rate and the conventional rate is an average across borrowers. Neither is a quote for a particular household.
- This is research. It is not financial, legal or religious advice, and it does not recommend any product.
- Disclosure: the author is on the waiting list for an account with Manzil and holds a personal position in the Wahed FTSE USA Shariah ETF (HLAL). No other relationship with any provider named here; no funding.

## Use of AI

The author chose the question, set the rules and made all decisions. Code and text were drafted with the assistance of an AI model (Claude, Anthropic) and reviewed by the author, who takes responsibility for them. An earlier draft of the paper was reviewed by a second AI model (ChatGPT, OpenAI) acting as a referee.

## License

Code: MIT (see `LICENSE`). Archived third-party pages in `data/rate_history/` remain the property of their publishers and are included only so the results can be checked.
