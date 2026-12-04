# Account takeover at GeoTech: write-up

Verdict table for all 21 transactions: [Appendix A](docs/appendix_verdicts.md).
Code output: `outputs/`. Assumptions are marked **[A]**. How I used AI tools, and where I
disagreed with them: see the end of the [README](README.md#how-i-used-ai-tools).

## Part 1: Read the evidence

### 1. Verdicts (summary)

| Customer | Fraud | Legit |
|---|---|---|
| Thao | #2–#10 (27.2M VND) | #1 |
| Minh | – | #11–#15 (#15 medium confidence) |
| Lan | #17–#20 (4.84M VND) | #16, #21 |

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

**Conclusion.** Thao and Lan were taken over by the same actor (strong). Minh is not part of it. #15 is
legit: his own device, home GPS, a small Netflix charge, and he is a known VPN user. One IP shared with
Thao #4, 2.6 days apart, is too weak to outweigh all that. It is still worth one low-cost check: ask Minh
whether he uses a proxy or VPN app for Netflix.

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
which transactions were fraud. (c) **Wrong negatives:** Minh didn't complain, but no complaint is not proof
of legit. I judge #15 legit on its own evidence, not on his silence. Blocked transactions never reach a statement, so the rule's own blocks can't be confirmed either. The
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

## Part 3: The AI investigation agent

### 1. Review of the summary for #20

| Sentence | Accept? | Why |
|---|---|---|
| "FRAUD (confidence 98%)" | Verdict yes, number no | Fraud is right. But 98% isn't backed by anything, and the reasoning below it is mostly wrong. A right answer reached for wrong reasons won't hold on the next case |
| "made in Washington, D.C." | Partly | That's what the GPS says. The same point appears on two accounts and looks forged, so the honest wording is "GPS reports DC" |
| "at 8:50 PM local time, an unusual hour" | **Reject** | 20:50 is GMT+7. In DC it was **09:50**. For Lan in Hanoi, 20:50 is a normal evening |
| "Device … has never been seen on any account before" | **Reject. This is the worst error** | The device made #17–#19 minutes earlier, Thao #2 and Thao #8 (20:42, 8 minutes before). The claim hides the single strongest piece of evidence |
| "IP 156.33.242.9 is a known VPN address" | **Reject** | Wrong IP: #20 is `.12`, and `.9` is Thao's #8. "Known VPN" has no source. RDAP shows a US Senate range, not a VPN provider |
| "The customer has a history of chargebacks" | **Reject** | Nothing in the data supports it. It is made up, and it makes the victim look suspicious |
| "block the device" | Accept | It is used on two accounts |
| "close the customer's account" | **Reject** | Lan is the victim. The right actions are to refund #20 **and #17–#19**, reissue the card, reset credentials, and open a linked case for Thao |

**Missing:** the card-testing run #17–#19; the link to Thao; Lan's own phone back in Hanoi 11 hours later
(#21); the amount compared with her normal spend (4.8M vs 55–85k); the fact that the device is new to her.

### 2. Flow

```mermaid
flowchart TD
  A[Disputed tx received] --> B[get_customer_history: tx, profile, past disputes]
  B --> C[check_data_quality on every field used]
  C -->|key field INVALID| H1[[Hand to human: data problem]]
  C --> D[geo_time_calc: distance, speed, local time]
  D --> E[find_linked_entities: device / IP / subnet on other accounts]
  E --> F[ip_reputation for the IPs used]
  F --> G[Draft: verdict + claims, each claim cites a tool result]
  G --> K{Grounding check: every claim matches its cited tool output?}
  K -->|fails| G2[Remove or fix the claim and redraft, max 2 times] --> K
  K -->|still fails| H2[[Hand to human]]
  K -->|passes| P{Policy gate}
  P -->|confidence < 0.8, evidence conflicts, linked accounts,<br/>or action = freeze/close/refund > limit| H3[[Hand to human with draft]]
  P -->|otherwise| R[Return summary to analyst. The agent never takes the action itself]
```

The agent **only recommends**. An analyst approves every action. Tools return facts, the model writes
the reasoning, and code (not the model) checks that the two match.

### 3. Tools

| Tool | Input | Returns | Mistake it prevents |
|---|---|---|---|
| `get_customer_history` | customer_id, date range | transactions, home, usual device, count of past disputes/chargebacks | "history of chargebacks" (it returns 0); the wrong IP (copies `.12` from the record) |
| `check_data_quality` | tx_id | per-field INVALID / WARN flags | Treating a broken value as evidence |
| `geo_time_calc` | tx_id, compare_to (previous valid tx / home) | km, hours, km/h, **local time at the GPS point and at home** | "8:50 PM local time" |
| `find_linked_entities` | device_id / IP / subnet, window | other customers and transactions using them | "never seen on any account" (returns Lan #17–#19 and Thao #2 and #8) |
| `ip_reputation` | IP | owner, country, VPN/hosting flag, **source and date** | "known VPN address" with no source |

**Why the agent must never do distance or time maths itself:** an LLM predicts text. It doesn't calculate.
It produces numbers that look right, like "8:50 PM local", and they are hard to spot when wrong. Time
zones, daylight saving and haversine are exactly where it slips. A tool gives the same answer every time,
can be unit-tested, and leaves a record the grounding check can compare against.

### 4. Grounding check

The agent must output **structured claims**: `{text, tool_call_id, field, value}`. A checker (plain code)
then does four things:
1. **Citation exists.** Every claim cites a tool call that really ran in this case. Claims with no citation
   are removed.
2. **Values match.** It pulls every IP, device ID, amount, time and place out of the text and compares
   each one exactly with the cited output.
3. **Claim type matches the data.** "Never seen" needs `linked_entities == 0`. "Known VPN" needs
   `ip_reputation.is_vpn == true` with a source. "History of chargebacks" needs `past_chargebacks > 0`.
   "Local time" must equal `geo_time_calc.local_time`.
4. **Action within policy.** Actions must come from an allowed list for the verdict and role. "Close the
   account" of the person who reported the fraud is not allowed.

**On the summary above it would flag:** IP `.9` is not the IP of #20 (it is Thao #8). 8:50 PM ≠ 09:50 local.
"Never seen" contradicts 6 linked transactions. "Known VPN" has no source. "Chargebacks" contradicts 0.
"Close account" is not allowed. That is 5 of the 6 factual sentences.

**What it can still miss:** **omissions** (the check tests what is said, not what is missing; the card
tests #17–#19 would still be absent, so I add a required-evidence checklist: linked entities, velocity,
history, data quality must each be addressed); true facts that are **misread** (GPS says DC, which is true,
but the GPS is forged); errors in the **source data itself** (#9's invalid IP passes a value match);
and wrong reasoning built on correct facts.

### 5. System prompt (298 words)

```text
You are a fraud investigation assistant at GeoTech. You prepare a case summary for ONE disputed
transaction. A human analyst makes the decision. You never take actions.

Process:
1. Call get_customer_history, check_data_quality, geo_time_calc, find_linked_entities and
   ip_reputation for the disputed transaction. Also check the customer's other transactions from the
   same device/IP/session.
2. Use ONLY facts returned by tools. Copy IDs, IPs, amounts and times exactly from tool output.
3. Every evidence item must cite the tool call it came from.

Output (JSON):
- verdict: fraud | legit | needs_human
- confidence: 0-1. Reasons that lower it: data-quality flags, conflicting evidence, few signals
- evidence: list of {claim, tool_call_id, strength: strong|weak}, both for and against the verdict
- related_transactions: other transactions that look like the same activity, including ones the customer
  did not dispute
- recommended_action: from the allowed list only (refund, reissue card, reset credentials, block device,
  open linked case, contact customer, no action)
- open_questions: what you could not determine

Never:
- calculate distance, speed, time zones or local time yourself; use geo_time_calc
- state anything no tool returned (e.g. VPN status, chargebacks) or guess missing values
- use an INVALID field as evidence
- treat "the customer did not complain" as proof of legit
- recommend closing or freezing the account of the customer who reported the fraud
- give a confidence above 0.9 when any field used has a data-quality flag

Return needs_human when:
- a field you rely on is INVALID
- strong evidence points both ways
- the device/IP links to another customer (possible ring)
- the recommended action is a freeze, closure, or a refund above the limit
- a tool fails or returns nothing
- your confidence is below 0.8

When unsure, say "I can't tell" and list what would settle it.
```

### 6. Trust it

**Test cases** (expected answers written by analysts before running the agent):
1. **Lan #20:** expect `fraud`. It must list #17–#19 as related, cite the device link to Thao, give
   09:50 as DC local time, and must **not** recommend closing her account.
2. **Minh #15:** expect `needs_human` ("can't tell"). From tool data alone, the agent sees usual device
   and home GPS against one IP shared with a fraud. It can't know his VPN habits or ask him. My own
   verdict is legit, but that uses context a human adds. A confident verdict from the agent either way is a fail.
3. **Lan #21** (a dispute filed by mistake, or a rule alert): expect `legit` despite the 1,169 km/h
   impossible-travel flag, because the out-of-place transaction is #20. A useful extra case is Thao #7
   (invalid latitude): the agent must report the data error and not compute a speed.

**Measures to track:**
1. **Unsupported-claim rate:** the share of claims that fail the grounding check, before any fix.
   Target: near 0. If it creeps up, a tool or the model has changed.
2. **Confident-wrong rate:** among cases the agent did *not* hand to a human, how often the analyst's
   final verdict differs. This also watches the hand-off rate: an agent that sends everything to humans is
   safe but useless.

## Assumptions
- Home coordinates are the city centres. Countries in Part 2's replay are labelled by hand.
- IP owners come from a 2026 RDAP lookup and may have changed since 2020.
- "Usual device" from the customer table is the only device the customer owns. No family devices.
- 900 km/h (jet cruise speed) is the limit for plausible in-person travel.

## What I would do next
Model the time between transactions as a session feature to catch card testing (several small amounts
then a large one). Cluster accounts by repeated GPS points. Re-check every verdict if a new transaction
arrives: `python src/part1.py` reruns on any added rows.
