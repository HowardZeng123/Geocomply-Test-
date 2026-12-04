# Account takeover at GeoTech: write-up

Verdict table for all 21 transactions: [Appendix A](docs/appendix_verdicts.md).
Code output: `outputs/`. Assumptions are marked **[A]**.

## Part 1: Read the evidence

### 1. Verdicts (summary)

| Customer | Fraud | Legit | Can't tell |
|---|---|---|---|
| Thao | #2–#10 (27.2M VND) | #1 | – |
| Minh | – | #11–#14 | #15 |
| Lan | #17–#20 (4.84M VND) | #16, #21 | – |

**Data errors, not fraud signals:** #7 latitude -92.25 (impossible), #9 IP `156.33.341.9` (octet > 255),
#5 and #9 malformed device UUIDs, #3 IP ending in `.0`, #6 GPS in the open Pacific. None of them changes a
verdict, because each of those transactions also has a new device and a non-home IP. They do lower
confidence for #7 and #9: those verdicts rest on fewer signals. I did not treat a broken value as
evidence of fraud. A broken GPS reading on a real customer's phone would look the same.

**Traps I found:**
- **Impossible travel points at the wrong transaction.** It fires on #3, #9 and also on **#21**, which is
  Lan back on her own phone in Hanoi. The flag says two transactions can't both be in person. It doesn't
  say which one is fake. It also misses the **first** fraud of each account (#2: Hai Phong at a normal 15 km/h;
  #17: 12 days after #16).
- **The attacker's GPS and IP agree.** #3, #5, #8, #17–#20 all show the same Washington DC point
  (38.8973, -77.0375) with US IPs. Rules that compare GPS with IP see nothing wrong there.
- **The customer reports are incomplete.** Lan disputed only #20, but #17–#19 (10k, 10k, 20k on Steam,
  same device, minutes before) are classic card testing. Thao gave no list, so "which ones" is my call,
  not a label.
- **Time zone.** All times are GMT+7. #20 at 20:50 GMT+7 is **09:50 in Washington DC**, not an evening
  purchase.

### 2. Connections

| Link | Evidence | Strength |
|---|---|---|
| Device `A8:20:66:58:8D:41` on Thao (#2, #8) and Lan (#17–#20) | Thao #8 at 20:42 sits **inside** Lan's session (20:31–20:50). One actor using both accounts at the same time | **Strong** |
| IP range 156.33.241–242.x on Thao (#2, #5, #8, #10, likely #9) and Lan (#17–#20) | Consecutive addresses (.9 / .11 / .12) that evening. RDAP: registered to the US Senate, not a home ISP **[A: 2026 lookup, may differ from 2020]** | Strong when combined with the device. Weaker alone, since a range can be shared |
| Same DC coordinates on both accounts | Identical point down to ~10 m, repeated. Looks like a default or forged location | Medium. Popular fake locations get reused by unrelated people |
| IP `173.166.164.121` on Thao #4 and Minh #15 | One IP, 2.6 days apart. It is a small static business block, not a known VPN exit | **Weak.** One match, everything else on #15 is Minh's normal pattern |
| Round amounts, resellable brands (Apple, Nike, Chanel) | Behaviour, not identity | Weak |

**Conclusion.** Thao and Lan were taken over by the same actor (strong). Minh is probably not part of it,
but the shared IP is worth one check: ask Minh whether he uses a proxy or VPN app for Netflix, and scan his
device. I can't rule it out with this data.

**Was the freeze on Minh right?** No, not as a freeze. Everything on #15 except the IP is normal: his own
device, home GPS, 260k Netflix. The case says he travels and uses a company VPN, so an IP/GPS mismatch is
expected for him. The bank did not freeze #12 or #13 abroad, which were more unusual, so the rule looks
inconsistent. A step-up check (OTP or a call) would have cost him little. If the bank knew about the IP
shared with Thao's fraud, that justifies a review, not a freeze.

### 3. Code

`src/quality.py` checks each value at two levels. INVALID means it cannot be true and is excluded from
maths. WARN means it is possible but suspicious, and it is reported. `src/geo.py` computes haversine
distance and implied speed from the previous transaction **with a valid location**, so #8 is compared with
#6 and not with #7's impossible point. `src/part1.py` runs the SQL in SQLite: devices, IPs and /24 subnets
used by more than one customer. The only shared device is `A8:20:66:58:8D:41` (Thao, Lan, 6 transactions).
Tests are in `tests/`.

## Part 2: Detection design

### 1. Choose a rule

| | Flagged/day | Precision | Recall | Caught with 300 reviews/day |
|---|---|---|---|---|
| A (IP country ≠ GPS country) | 1,500 | 10% | 75% | ~30 (300 random alerts × 10%) |
| B (new device + new vendor + >3× avg) | 250 | 36% | 45% | **~90**, with 50 reviews spare |

**Deploy B to the review queue.** A's recall is only on paper: analysts can't review 1,500 alerts a day, so
it catches about a third of what B catches. Deploying both as a queue is worse than B alone, because A's
alerts swamp B's. Instead, I would use A as a **cheap automatic step** (OTP or 3-D Secure challenge),
not a human review, and add A as a score to rank alerts. The 50 spare slots go to the highest-scored
A-only alerts.

**Missing information that could change this:** (1) the overlap between A and B (the union's recall is
anywhere from 75% to 100%); (2) the **value** of the fraud each rule catches, not only the count; (3) the
cost of a false positive (a freeze like Minh's) versus a step-up; (4) whether the numbers are stable from
day to day, since this is one month of data; (5) how long a review takes per alert type.

**How customer reports mislead.** "Confirmed fraud" here means "a customer complained". Part 1 shows three
ways that goes wrong. (a) **Undercount:** Lan didn't dispute #17–#19, so small card tests never become
labels, and any rule that catches card testing looks worse than it is. (b) **No label:** Thao didn't say
which transactions were fraud. (c) **Wrong negatives:** Minh didn't complain, but that doesn't make #15
legit. Blocked transactions never reach a statement, so the rule's own blocks can't be confirmed either. The
true count of 200 frauds a day is uncertain, so recall is uncertain too.

**Replaying the rules on our 21 transactions** (`outputs/part2_report.txt`, with countries hand-labelled
in `data/geo_labels_manual.csv` **[A]**). A flags 7 of 13 frauds and both of Minh's VPN transactions,
#13 and #15. It misses #3, #5, #8 and all of Lan's fraud, because the attacker made GPS and IP agree.
B flags **nothing**. Fraud raises Thao's own average, so later frauds are never "3× the average". Lan's
card tests make the device "not new" by the time of the 4.8M purchase.

### 2. New signal: one device, several customers

`cross_account_device()` in `src/part2.py` flags a transaction if the same device was used by a
**different customer** in the past 30 days. It looks only at the past, so it can run in real time. On the
case data it flags Thao #8 and Lan #17–#20. **It fires on #17, the first 10k test, so #20 (4.8M) could have
been stopped.** Neither rule looks across accounts.

- **Innocent customers it would flag:** family members sharing a phone or tablet, second-hand phones,
  shop or internet-café devices. Also IDs that aren't unique: modern phones randomise MAC addresses, and a
  buggy SDK can send a constant ID. The same signal on IPs flags Minh #15. That is why I keep it on devices
  and treat IP matches as weak.
- **How a fraud ring adapts:** one device or emulator per account, and random or forged device IDs. #5,
  #7 and #9 already use different ID formats, which suggests the IDs are already being changed. Then the
  signal has to move to things that are harder to change: the repeated fake GPS point, the IP range,
  timing (two accounts active in the same minutes), and payout details such as the delivery address.
