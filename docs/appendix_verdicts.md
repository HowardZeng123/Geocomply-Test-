# Appendix A: Part 1 verdict table

Numbers (km, km/h, data-quality flags) come from `python src/part1.py` (saved in
`outputs/part1_report.txt`). Times are GMT+7 as given. "Attacker device" = `A8:20:66:58:8D:41`,
seen on both Thao and Lan. "156.33.x" = range registered to the US Senate (RDAP), never a home ISP for
these customers.

| # | Cust. | Verdict | Conf. | Evidence I rely on most | Data error? Does it change the verdict? |
|---|---|---|---|---|---|
| 1 | Thao | Legit | High | Usual device, HCMC GPS, FPT (VN) IP, small amount | – |
| 2 | Thao | Fraud | Med-High | Attacker device (same one used on Lan's account); 156.33.x IP while GPS says Hai Phong. Travel speed (15 km/h) is normal, so speed does **not** catch it | – |
| 3 | Thao | Fraud | High | New device, Amazon CloudFront IP (hosting, not a home), GPS = Washington DC 8.8 h after Hai Phong → 1,524 km/h | IP ends in `.0` (network address) – warning only. Same verdict |
| 4 | Thao | Fraud | High | New device, GPS Ukraine, US business IP; same IP later on Minh #15 | – |
| 5 | Thao | Fraud | High | New device, 156.33.x IP, DC GPS (same spot as #3, #8, #17–20) | Device ID is a malformed UUID (8-4-4-16). Same verdict, but I cannot match this device to others reliably |
| 6 | Thao | Fraud | High | New device, US business IP, rising amounts | GPS is in the open South Pacific (valid range, but no land): spoofed or broken. Same verdict |
| 7 | Thao | Fraud | Med-High | New device, Yahoo (US hosting) IP, 3.5M at Chanel, fits the pattern | **Latitude -92.25 is impossible.** No distance/speed possible; verdict rests on device + IP only, so confidence drops one step |
| 8 | Thao | Fraud | High | Attacker device, used on Lan's account **in the same 20 minutes** (Lan 20:31–20:50, Thao 20:42); 156.33.242.x like Lan | – |
| 9 | Thao | Fraud | Medium | New device, highest amount (5M), 1,091 km/h from #8. GPS = 80 m from #1 (her home): looks spoofed to home, not real | **IP `156.33.341.9` is invalid** (octet > 255); probably a typo of 156.33.**2**41.9, the attacker range, but I can't confirm. Device ID also malformed. Verdict stays fraud, confidence medium |
| 10 | Thao | Fraud | High | Same device as #3, 156.33.x IP, GPS Melbourne | – |
| 11 | Minh | Legit | High | Usual device, HCMC, VNPT IP | – |
| 12 | Minh | Legit | High | Usual device, Changi airport, Singapore ISP; HCMC→SG in 12 h = 91 km/h | – |
| 13 | Minh | Legit | Med-High | Usual device; Tokyo GPS with the **same SG IP** as #12 = company VPN as described; 509 km/h overnight = a flight | – |
| 14 | Minh | Legit | High | Usual device, home, VNPT | – |
| 15 | Minh | Legit | Medium | Usual device, home GPS, 260k Netflix (a small, everyday charge), no complaint, and he is a known VPN user. Against it there is only one thing: IP `173.166.164.121` was used 2.6 days earlier for Thao's fraud #4. One shared IP, days apart, can be a proxy both used. It is too weak to outweigh everything else, so it lowers the confidence but does not change the verdict | – |
| 16 | Lan | Legit | High | Usual device, Hanoi, VNPT | – |
| 17 | Lan | Fraud | High | Attacker device; 10k Steam = card test. **Not disputed by Lan** | – |
| 18 | Lan | Fraud | High | Same session, 2 min later, 10k | – |
| 19 | Lan | Fraud | High | Same session, 20k (testing goes up) | – |
| 20 | Lan | Fraud | High | Same device and session as #17–19; 4.8M ≈ 56–87× her normal spend; Thao #8 used the same device 8 min earlier | – |
| 21 | Lan | Legit | High | Usual device, Hanoi, VNPT. **Impossible-travel fires (1,169 km/h from #20)** – but it's the fraud (#20) that is out of place, not this one | – |

**Totals.** Thao: 9 fraud (#2–#10) = 27.2M VND, 1 legit. Lan: 4 fraud (#17–#20) = 4.84M VND, though she
disputed only #20. Minh: 5 legit.
