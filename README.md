# GeoTech account-takeover case study

Work in progress. Data copied from the assignment PDF into `data/`.

## Data notes
- `data/transactions.csv`: the 21 transactions exactly as given, **including the values that look wrong**
  (e.g. latitude -92.25 in #7, IP `156.33.341.9` in #9). I did not clean them by hand, so the
  data-quality code has to find them.
- Some cells were wrapped across lines in the PDF (e.g. `14.162.5.7` / `7`); I joined them
  (`14.162.5.77`).
- `data/customers.csv`: `home_lat` / `home_lon` are **my assumption** (city centre of Ho Chi Minh City
  and Hanoi). The case only gives the city name.
- `data/ip_owner_rdap.csv`: owners of the IPs from a public RDAP lookup (rdap.org), done in 2026.
  Ownership in September 2020 may have been different, so treat it as supporting evidence only.
