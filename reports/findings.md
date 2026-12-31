# Findings (from the full dataset, filters reset)

*Dataset: Brazilian E-Commerce Public Dataset by Olist (`2016-09-15` to `2018-08-29`, 99,441 raw orders → 96,470 eligible delivered orders).*

| Measure | Value |
|---|---|
| Eligible orders | 96,470 |
| On-time % | 93.2% (89,936 orders) |
| Late % | 6.8% (6,534 orders) |
| Average / median delay of late orders | 10.6 days / 7.0 days |
| Order value affected (R$, items) | R$985,924.34 (freight: R$164,967.79) |
| Review score (On-time vs Late) | 4.29 / 5 vs 2.27 / 5 (−2.02★ gap) |
| Repeat purchases after 1st order | 3.0% on-time vs 2.4% late (within dataset) |
| Peak complete month | 2018-03 (19.0% late) |
| Worst seller state / customer state | MA (19.0% late, 389 orders) / AL (21.4% late, 397 orders) |
| Worst category / major route | `furniture_mattress_and_upholstery` (13.5%, 37 orders) / PR → AL (30.6%, 36 orders) |

## Three findings
1. **Carrier transit — not unrealistic promises — drives delays:** On-time orders averaged `24.5` promised days vs `10.9` actual days (`+13.5d` early). Late orders had almost the same promised window (`23.3` days) yet took `33.9` days — spending **27.9 days in carrier transit** vs **8.0 days** for on-time orders (`+19.9` day gap), while seller handover added `+2.9` days (`5.6d` vs `2.7d`) and payment approval differed by only `+0.1` days.
2. **Tight promised windows carry double the late rate:** Orders promised in `0–10` days arrived late **10.5%** of the time (`413 / 3,945`), compared with **5.0%** (`985 / 19,872`) for `31+` day promises.
3. **Late deliveries strongly correlate with lower ratings and fewer repeat buyers:** Reviewed late orders averaged **2.27/5** (`6,381` reviews) vs **4.29/5** (`89,443` reviews) for on-time orders. Customers whose first order arrived on time ordered again at **3.0%** (`2,646 / 87,000`), vs **2.4%** (`155 / 6,350`) after a late first order.

## Three recommendations
1. **Audit carrier transit lanes first (+19.9 day gap):** Prioritize carrier SLAs and hub handoffs on long-distance routes such as **PR → AL** (`30.6%` late) and peak-disruption periods (e.g., March 2018 hit `19.0%` late).
2. **Review seller dispatch processes in MA (`19.0%` late across 389 orders):** Investigate handover delays (`5.6d` vs `2.7d` on late vs on-time orders) and consider earlier pickup reminders or dispatch cutoffs.
3. **Recalibrate promised delivery windows for AL (`21.4%` late across 397 orders) and tight `0–10` day promises (`10.5%` late):** Setting more realistic regional estimates can better align customer expectations while transit improvements roll out.

> *Note: Findings reflect historical associations in 2016–2018 data, not proven causation. Order value affected is item price of late orders, not revenue lost.*
