# S01 · Cross-user temporal leakage

## What leaks

For listener u, q is the first timestamp of that listener’s validation or final development segment. T is the pooled prefix set. For each q, count L(q) = |{e ∈ T : time(e) ≥ q}|. Own prefix times are strictly earlier, so every violation is cross-user. Sum over queries and divide by |T| × number of queries. This measures exposure in a hypothetical pooled fit. The same event can affect multiple queries. No model was run.

| Min | Window | Late event–query pairs | Share | Median usable prefix events | Distinct snapshots |
|---|---|---|---|---|---|
| 10 | validation | 104,582,466 | 10.09% | 5,031,037 | 196 |
| 10 | suffix | 55,394,656 | 5.34% | 5,216,591 | 196 |
| 20 | validation | 104,213,837 | 10.54% | 5,014,867 | 187 |
| 20 | suffix | 55,026,823 | 5.56% | 5,212,956 | 187 |
| 50 | validation | 104,159,259 | 10.94% | 4,986,139 | 180 |
| 50 | suffix | 54,977,638 | 5.78% | 5,205,384.5 | 180 |

The exact exposed/unexposed listener split is suppressed because one complementary cell is small. For the primary validation comparison, 104,213,837 event–query combinations use future or simultaneous events. Even exact 80/10/10 shares would leave this risk.

## How the available positive pairs change

Pooled counts allow every training prefix at every time. The restricted counts require the recording and any necessary alias to be available before the query. The candidate catalog and alias decisions can both change. Differences are changes in support, never measured ranking gains.

| Min | Window | Pooled allowed | Restricted allowed | Pooled novel | Restricted novel |
|---|---|---|---|---|---|
| 10 | validation | 175 / 153,990 | 175 / 148,354 | 160 / 31,826 | 160 / 25,302 |
| 10 | suffix | 177 / 142,006 | 177 / 138,326 | 159 / 35,444 | 157 / 31,323 |
| 20 | validation | 175 / 153,990 | 175 / 148,354 | 160 / 31,826 | 160 / 25,302 |
| 20 | suffix | 175 / 142,004 | 175 / 138,324 | 158 / 35,443 | 156 / 31,322 |
| 50 | validation | 174 / 153,985 | 174 / 148,351 | 160 / 31,824 | 160 / 25,302 |
| 50 | suffix | 172 / 141,999 | 172 / 138,320 | 157 / 35,441 | 155 / 31,321 |

The primary pooled prefix has 21,985 unique aliases and 169 conflicting MSIDs. For each observed MSID–MBID link the audit tracks its earliest prefix time. A unique target can be used only after it appeared and until a competitor becomes visible. A direct MBID always takes precedence. Future links cannot alter earlier keys. Training and history retain direct keys. An item appearing in a different query’s future stays cold here. Each warm listener’s eligible binary set is split exactly into prior and novel pairs.

## Separate selection constraint

A shared model choice tuned on all validation observations must predate the first experimental suffix query. This fails for every per-user threshold. The registered sensitivity requires complete validation segments ending before November 3 UTC and independently counts suffixes starting on or after that date. These are separate listener sets. This is a necessary support check for that policy, not a matched comparison.

| Min | Validation events ≥ first suffix | Early val allowed | Early val novel | Later suffix allowed | Later suffix novel |
|---|---|---|---|---|---|
| 10 | 660,830 | 152 / 147,122 | 145 / 25,064 | 24 / 1,220 | 14 / 224 |
| 20 | 660,820 | 152 / 147,122 | 145 / 25,064 | 23 / 1,219 | 14 / 224 |
| 50 | 660,799 | 152 / 147,122 | 145 / 25,064 | 20 / 1,215 | 13 / 223 |

At 20, 660,820 of 660,960 validation events were too late for the first suffix prediction. The fence leaves enough early validation evidence but fewer than 100 eligible later listeners under either protocol. The 100-pair floor alone cannot compensate. No alternative cutoff was searched. Other designs remain unverified.

## Controls and remaining verification

| Component | S01 evidence | Requirement before future scoring |
|---|---|---|
| Shared training | Counts defined by strict time inequalities. Rolling partitions have zero late training combinations. | Build a globally dated snapshot s ≤ q. Include only events and metadata available strictly before s. Any later listener context must precede q. Protect equal times. |
| Popularity, Item-KNN and ALS | Prefix exposure and collaborative overlap counted. Actual model inputs unverified. | Recompute popularity, graphs, encoders, confidence and factors on each permitted snapshot. No reuse of future-fitted objects. |
| Recording identity and content | Prior identity links checked. Metadata excluded from projection. | Freeze historical aliases and catalog at s. Inspect time and provenance for each metadata field. Fit vocabulary and IDF only on that catalog. Missing arrival timestamps limit live availability claims. |
| Listener profile, Hybrid and fallback | Own prefixes precede both query times. Eligibility counts use only prior membership. | Freeze profiles at the declared boundary. Combine only compatible sources, including fallback. Same masks and relevance for all arms. No shared future caches. |
| Selection | Tested the all-validation ordering and the prespecified fence. | Fix parameters before the evaluation origin or select on an earlier completed window. Never use later validation evidence for earlier predictions. |
| Eligibility bias | Minimum events and 80% boundaries use eventual listener histories. | Define operational cohorts at the cutoff using only history then observable. Per-user results remain conditional on future activity. |

Even the restricted calculations use a retrospective prefix assignment. They establish event-time feasibility, not ingestion-time availability or a leakage-free deployment. For a future rolling design, use all legitimate prior donors irrespective of future qualification. Protect each window against later model choices. Do not carry over the historical Hybrid’s fitted state.

## Resource implications

The primary design would need 187 distinct origins per segment for exact snapshots, up to 374 across segments before deduplication. S01 used sorted prefix times and first-observation lookups, with no per-query model fits. The measured audit cost cannot be multiplied into a reliable training budget. A global rolling design needs three shared training origins for this illustration. Staging one at a time is more plausible on CPU. Real training time, RAM, disk and usefulness of snapshot batching remain unverified. A coarser snapshot changes eligibility and requires fresh support checks.
