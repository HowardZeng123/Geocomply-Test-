# Account takeover at GeoTech: write-up

Verdict table: [Appendix A](docs/appendix_verdicts.md). AI use: [README](README.md#how-i-used-ai-tools). Next steps: README.
**[A]** = assumption. Overall assumptions: homes at city centres, 900 km/h travel limit.

## Part 1: Read the evidence

**1. Verdicts.** Thao: #2–#10 fraud (27.2M VND), #1 legit. Lan: #17–#20 fraud (4.84M VND), #16 and #21
legit. Minh: #11–#15 legit (#15 at medium confidence).

**Data errors.** Two values are invalid: #7's latitude of -92.25 and #9's IP `156.33.341.9`. Several more are
suspicious: malformed UUIDs on #5 and #9, an IP ending in `.0` on #3, and GPS in the open Pacific on #6.
None of them changes a verdict, because each of these transactions also has a new device and a non-home IP.
They do lower my confidence on #7 and #9. A broken value is not evidence of fraud: a real customer's phone
could produce the same error.

**Traps.**
- **Impossible travel flags the pair, not the fake.** It fires on legit **#21** (Lan back home in Hanoi
  after #20), and misses the *first* fraud of each account (#2 and #17).
- **The attacker made GPS and IP agree:** the same DC point with US IPs on #3, #5, #8 and #17–#20.
- **Lan's dispute is incomplete.** She disputed only #20, but #17–#19 (10k/10k/20k on Steam, same device)
  are card testing.
- **Times are GMT+7,** so #20 happened at 09:50 in DC.

**2. Connections.**
- **Strong:** device `A8:20:66:58:8D:41` is on Thao #2/#8 and Lan #17–#20. Thao #8 (20:42) falls *inside*
  Lan's session (20:31–20:50): one actor was running both accounts at once.
- **Strong, together with the device:** IPs 156.33.241–242.x, registered to the US Senate and not a home
  ISP **[A: 2026 RDAP]**.
- **Medium:** the identical DC coordinates on both accounts, which look forged.
- **Weak:** IP `173.166.164.121` is shared by Thao #4 and Minh #15, 2.6 days apart.

So Thao and Lan were taken over by the same actor, and Minh was not. On #15, Minh used his own device at
home, paid 260k to Netflix, and is a known VPN user. One shared IP doesn't outweigh that.

**The freeze was wrong.** An IP/GPS mismatch is expected for a VPN user, and the rule let #12 and #13
through abroad even though they were more unusual. A step-up check (OTP or a call) would have been
proportionate.

**3. Code.** `src/quality.py` checks for invalid and suspicious values. `src/geo.py` measures speed from the
previous *valid* location, so #8 is compared with #6, not #7. `src/part1.py` runs the SQL for shared devices,
IPs and subnets.

## Part 2: Detection design

| Rule | Flagged/day | Precision | Recall | Caught with 300 reviews |
|---|---|---|---|---|
| A: IP country ≠ GPS country | 1,500 | 10% | 75% | ~30 |
| B: new device + new vendor + >3× avg | 250 | 36% | 45% | **~90** (50 slots spare) |

**1. Deploy B.** A's recall exists only on paper, because analysts can review just 300 of its 1,500
alerts. Queuing both rules would let A's alerts bury B's. Use A instead as an automatic OTP step-up and as a
ranking score, and spend B's 50 spare slots on the top A-only alerts.

**What could change this:** the overlap between A and B (the union's recall could be anywhere from 75% to
100%), the value of the fraud each rule catches rather than the count, the cost of a freeze compared with a
step-up, and whether one month of data is representative.

**Why labels from customer reports mislead.** Lan never reported #17–#19, so card tests never become
labels. Thao gave no list at all. Minh's silence does not prove #15 is legit; I judged it on its own
evidence. Transactions a rule blocks never reach a statement, so they are never confirmed. That makes the
"200 a day" uncertain, and every recall figure with it.

**Replaying the rules on this case** (countries hand-labelled **[A]**):
- **A** flags Minh's legit #13 and #15, and misses #3, #5, #8 and all of Lan's fraud.
- **B** flags **nothing**. Fraud raises Thao's own average, so no later fraud reaches 3×. Lan's card tests
  make the device "not new" before the 4.8M purchase.

**2. New signal: device seen on another customer in the last 30 days** (`cross_account_device()`, past data only).
- **It flags Thao #8 and Lan #17–#20.** It fires at #17, the first 10k test, so #20 could have been stopped.
- **False positives:** shared family devices, second-hand phones and non-unique IDs such as randomised MACs.
  On IPs it would flag Minh #15, so I apply it to devices only.
- **How a ring adapts:** one emulator per account and forged IDs. #5, #7 and #9 already use different ID
  formats. Next, I would key on the repeated fake GPS point, the IP range and overlapping session times.

## Part 3: The AI investigation agent

**1. Review of the agent's summary of #20.** The verdict is right, but the reasoning is not and the 98%
is unsupported.
- **"Washington DC":** partly accept. That is only what the GPS says, and the GPS looks forged.
- **"8:50 PM local, unusual hour":** **reject.** 20:50 is GMT+7, so it was 09:50 in DC.
- **"Device never seen on any account":** **reject.** This is the worst error. The device made #17–#19, and
  Thao #8 eight minutes earlier, so this sentence hides the strongest evidence.
- **"IP 156.33.242.9 is a known VPN":** **reject.** #20's IP is `.12`; `.9` belongs to Thao #8, and no source
  says VPN.
- **"History of chargebacks":** **reject.** It is invented, and it smears the victim.
- **"Block the device":** accept. **"Close the account":** **reject.** Lan is the victim. Refund #17–#20,
  reissue her card, and link the case to Thao's.
- **Missing:** the card tests, the link to Thao, Lan's own phone in Hanoi at #21, and 4.8M set against her
  usual 55–85k.

**2. Flow.** The agent only recommends. A person approves every action.

```mermaid
flowchart LR
  A[Disputed tx] --> T[Tools: history, data quality,<br/>geo/time, linked entities, IP] --> G[Draft claims,<br/>each cites a tool call]
  T -->|key field invalid| H[[Human]]
  G --> K{Grounding<br/>check}
  K -->|fails: redraft, max 2| G
  K -->|still fails| H
  K --> P{Policy gate: conf < 0.8, conflict,<br/>linked accounts, freeze/close?}
  P -->|yes| H
  P -->|no| R[Summary to analyst]
```

**3. Tools.** Each line gives the input, what the tool returns, and the mistake it would have prevented.
- `get_customer_history(customer)`: transactions, home, usual device, past disputes. Stops the invented
  chargebacks and the wrong IP.
- `check_data_quality(tx)`: an invalid/suspicious flag per field. Stops broken values being used as evidence.
- `geo_time_calc(tx, compare_to)`: km, km/h, and **local time** at the GPS point and at home. Stops
  "8:50 PM local".
- `find_linked_entities(device|IP|subnet)`: other customers using it. Stops "never seen".
- `ip_reputation(IP)`: owner, country and VPN flag, **with source and date**. Stops an unsourced "VPN" claim.

An LLM predicts text; it doesn't calculate. That is how it produces plausible but wrong numbers like
"8:50 PM local". A tool gives the same answer every time, can be tested, and leaves a record to check.

**4. Grounding check.** The agent emits each claim as `{text, tool_call_id, value}`. Plain code then
checks four things: (1) the cited tool call actually ran; (2) every IP, ID, amount and time exactly matches
that call's output; (3) the claim fits the data (for example, "never seen" needs 0 links, and "VPN" needs
`is_vpn` with a source); (4) the recommended action is on the allowed list.

**On this summary it flags** the wrong IP, 8:50 PM instead of 09:50, "never seen" against 6 links, "VPN"
with no source, chargebacks where the history shows 0, and closing the victim's account. **It still misses**
omissions such as the card tests (a required-evidence checklist covers these), true facts misread (forged
GPS), errors in the source data, and bad reasoning.

**5. System prompt** (203 words)

```text
You are GeoTech's fraud investigation assistant. You summarise ONE disputed transaction for a human
analyst, who decides. You never take actions.
Call get_customer_history, check_data_quality, geo_time_calc, find_linked_entities and ip_reputation.
Review the customer's other transactions on the same device/IP/session. Use ONLY tool facts; copy IDs,
IPs, amounts and times exactly; every evidence item cites its tool call.
Output JSON:
  verdict: fraud | legit | needs_human
  confidence: 0-1 (lower it for data-quality flags, conflicting or few signals)
  evidence: [{claim, tool_call_id, strength: strong|weak}], for AND against
  related_transactions: same activity, including undisputed ones
  recommended_action: one of refund, reissue card, reset credentials, block device,
    open linked case, contact customer, no action
  open_questions: what you could not determine
Never: calculate distance, speed or local time yourself; state anything no tool returned; use an
INVALID field as evidence; treat "no complaint" as proof of legit; recommend closing or freezing
the reporting customer's account; give confidence > 0.9 when a used field has a data-quality flag.
Return needs_human if: a relied-on field is INVALID; strong evidence points both ways; the device/IP
links to another customer; the action is a freeze, closure or large refund; a tool fails; or
confidence < 0.8. When unsure, say "I can't tell" and what would settle it.
```

**6. Trust it.**

**Test cases:** (1) **Lan #20 → fraud.** The summary must list #17–#19 and the link to Thao, give 09:50
as the DC time, and must not close her account. (2) **Minh #15 → needs_human** (the "can't tell" case).
From the tools alone, only a human knows he uses a VPN.
(3) **Lan #21 → legit,** despite the impossible-travel flag.

**Measures:** (1) the unsupported-claim rate, meaning claims that fail the grounding check; (2) the
confident-wrong rate, meaning cases the agent did *not* hand off where the analyst disagrees with it.
