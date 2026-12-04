# GeoTech account-takeover case study

The answers to all three parts are in **[WRITEUP.md](WRITEUP.md)**. The per-transaction verdict table is in
[docs/appendix_verdicts.md](docs/appendix_verdicts.md).

## How to run

You need Python 3.10+ and pandas. The SQL runs in SQLite from the Python standard library, so there is
no database to install.

```bash
pip install -r requirements.txt
python src/part1.py                    # data-quality flags, distance/speed, shared devices/IPs (SQL)
python src/part2.py                    # rule metrics, rules replayed on case data, new signal
python -m unittest discover -s tests -v
```

The scripts print their tables and also save them to `outputs/`. To test a new transaction, add a row to
`data/transactions.csv` and run the scripts again. Part 2's replay also needs a row in
`data/geo_labels_manual.csv`.

## Layout

| Path | What |
|---|---|
| `data/transactions.csv`, `data/customers.csv` | The case tables, copied as given (errors kept) |
| `data/ip_owner_rdap.csv` | Who owns each IP (public RDAP lookup) |
| `data/geo_labels_manual.csv` | Hand-labelled GPS/IP country, used to replay Rule A |
| `src/quality.py` | Data-quality checks (INVALID vs WARN) |
| `src/geo.py` | Haversine distance, implied speed from the previous **valid** location |
| `src/part1.py` | Part 1 report + SQL: devices / IPs / subnets used by more than one customer |
| `src/part2.py` | Rule precision/recall under review capacity, rule replay, `cross_account_device()` signal |
| `tests/` | Unit tests (data quality, geo, rules/signal) |
| `outputs/` | Saved script output |

## Data notes
- `data/transactions.csv` has the 21 transactions exactly as given, **including the values that look
  wrong**, e.g. latitude -92.25 in #7 and IP `156.33.341.9` in #9. I didn't clean them by hand, so the
  data-quality code has to find them.
- Some cells were wrapped across lines in the PDF, e.g. `14.162.5.7` / `7`. I joined them into
  `14.162.5.77`.
- `home_lat` / `home_lon` in `data/customers.csv` are **my assumption** (city centres of Ho Chi Minh City
  and Hanoi). The case gives only the city name.
- The IP owners in `data/ip_owner_rdap.csv` come from a public RDAP lookup (rdap.org) done in 2026.
  Ownership in September 2020 may have been different, so they are supporting evidence only.

## What I would do next
- Add a session feature for card testing: several small amounts followed by a large one.
- Cluster accounts by their repeated GPS points.
- Watch the confident-wrong rate together with the hand-off rate, so that safety is not bought by handing
  every case to a human.

## How I used AI tools

I used Claude Code, an AI coding assistant, to set up the repo, draft the Python and SQL, draft the
tests and the write-up, and run the IP ownership lookups. I checked every verdict myself against the
script output and changed some of them, for example Minh #15 from "can't tell" to legit.

**Where I disagreed:** the first version of the Part 2 replay looked right but its numbers were wrong.
The code mapped rule results by row position instead of transaction id. Because the rules sort the data
internally, the flags shifted onto other rows. For example, Minh #14 and Lan #16 were marked as "device
used on another account", although both were on their own usual phones. The script ran with no error,
so the output looked fine. I only noticed because I compared the flags with what I knew from Part 1: a
customer's own phone cannot be a shared device. It was fixed to map by `tx_id`. A test now pins the
expected result (`test_on_case_data_flags_lan_before_the_big_purchase`: only #8 and #17–#20). To me this
is the clearest example of AI code that runs but produces wrong data. It is also why I check output
against the data, not just against "no errors".
