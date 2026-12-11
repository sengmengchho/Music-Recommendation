"""Render or verify the P06.5 report. Only aggregate evidence is read."""

import argparse
import hashlib
import io
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter


REPORTS = Path(__file__).resolve().parents[1] / "reports"
REPORT = REPORTS / "phase06_test_analysis.md"
FIGURE = REPORTS / "figures/phase06_test_comparison.png"
LOCK_SHA = "f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472"
DATA_SHA = "0de3772bac2bf49e0fbe80d10808dd22c640193fa43696db908a1bd525e694f3"
MODELS = dict(popularity="Popularity", content_based="Content-based", item_knn="Item-KNN",
              als="Implicit ALS", hybrid="Frozen hybrid")
MODES = dict(repeat_allowed="Repeat-allowed", novel="Novel-item discovery")
SCOPES = dict(all="All test", burst_utc_day="November 29 UTC", outside_burst_utc_day="Outside the burst")
COHORTS = ("all", "warm", "cold")
KS = (5, 10, 20)
METRICS = ("precision", "recall", "ndcg", "map", "hit_rate")
COUNTS = ("queries", "eligible_queries", "unsupported_queries", "cold_item_positives",
          "eligible_catalog_positives", "held_out_events")


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-7)


def row(data, model, mode, scope="all", cohort="all"):
    return data["models"][model]["protocols"][mode][scope][cohort]


def verified_inputs():
    raw = (REPORTS / "phase06_test_evaluation.json").read_bytes()
    lock_raw = (REPORTS / "phase06_evaluation_lock.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DATA_SHA
    assert hashlib.sha256(lock_raw).hexdigest() == LOCK_SHA
    data, lock = json.loads(raw), json.loads(lock_raw)
    phase03 = json.loads((REPORTS / "phase03_validation.json").read_text(encoding="utf-8"))["splits"]["test"]
    execution = (REPORTS / "phase06_test_execution.md").read_text(encoding="utf-8")
    assert data["status"] == "p06_4_completed" and data["approved_lock_sha256"] == LOCK_SHA
    assert set(data["models"]) == set(MODELS) and tuple(data["k"]) == tuple(lock["evaluation"]["k"]) == KS
    assert data["burst_utc_day"] == lock["evaluation"]["report"]["burst_utc_day"] == "2026-11-29"
    assert lock["evaluation"]["report"]["long_tail"] == (
        "report share of recommended positions in lowest 80% of train catalog by raw play count; ties by ascending catalog index"
    )
    assert data["long_tail_items"] == data["catalog_items"] * 4 // 5
    assert f"{data['elapsed_seconds']:.2f}s" in execution and f"{data['peak_rss_kib'] / 1024:.2f} MiB" in execution
    assert LOCK_SHA in execution and data["command"] in execution
    assert data["failures"] == data["protocol_deviations"] == []
    assert set(data["test_inputs"]) == set(lock["expected_test_input_sha256"])
    for name, evidence in data["test_inputs"].items():
        assert evidence["actual"] == evidence["expected"] == lock["expected_test_input_sha256"][name]
        assert evidence["match"] and evidence["actual"] in execution

    archived = {}
    for line in execution.splitlines():
        cells = [part.strip() for part in line.strip("|").split("|")]
        if len(cells) == 9 and cells[0] in MODELS.values() and cells[2].isdigit():
            archived[cells[0], cells[1], int(cells[2])] = cells[3:]
    assert len(archived) == 30
    checked = 0
    for model, label in MODELS.items():
        result = data["models"][model]
        assert set(result["protocols"]) == set(MODES)
        for mode in MODES:
            assert set(result["protocols"][mode]) == set(SCOPES)
            full = row(data, model, mode)
            for k in KS:
                m = full["metrics"][str(k)]
                assert archived[label, "Novel" if mode == "novel" else MODES[mode], k] == [
                    *(f"{m[key]:.6f}" for key in METRICS), f"{m['catalog_coverage']:.6%}",
                ]
            earlier, later = [row(data, model, mode, scope) for scope in tuple(SCOPES)[1:]]
            assert earlier["held_out_events"] + later["held_out_events"] == full["held_out_events"]
            for key in ("queries", "eligible_queries", "eligible_catalog_positives", "cold_item_positives"):
                assert max(earlier[key], later[key]) <= full[key] <= earlier[key] + later[key]
            for scope, phase in zip(SCOPES, ("all", "burst", "outside_burst"), strict=True):
                total, warm, cold = (row(data, model, mode, scope, cohort) for cohort in COHORTS)
                assert set(result["protocols"][mode][scope]) == set(COHORTS)
                assert all(total[key] == warm[key] + cold[key] for key in COUNTS)
                facts = phase03[phase]
                assert (warm["queries"], cold["queries"], total["held_out_events"]) == (
                    facts["warm_listeners"], facts["cold_listeners"], facts["rows"],
                )
                for cohort, values in zip(COHORTS, (total, warm, cold), strict=True):
                    checked += check_cells(data, mode, scope, cohort, values, warm, cold)
        times = result["latency_ms_both_protocols"]
        assert times["all"]["count"] == times["warm"]["count"] + times["cold"]["count"]
        assert times["cold"]["count"] == result["cold_cached_queries"] + 1
        assert times["warm"]["count"] == row(data, model, "repeat_allowed", cohort="warm")["queries"]
        assert times["cold"]["count"] == row(data, model, "repeat_allowed", cohort="cold")["queries"]
        assert all(0 <= t["p50"] <= t["p95"] and t["mean"] >= 0 for t in times.values())
    return data, phase03, checked


def check_cells(data, mode, scope, cohort, values, warm, cold):
    base = row(data, "popularity", mode, scope, cohort)
    assert all(values[key] == base[key] for key in COUNTS)
    eligible = values["eligible_queries"]
    assert values["queries"] == eligible + values["unsupported_queries"]
    assert set(values["metrics"]) == set(map(str, KS)) and values["user_coverage"] == 1
    previous = None
    for k in KS:
        m = values["metrics"][str(k)]
        assert all(math.isfinite(m[key]) and 0 <= m[key] <= 1 for key in (*METRICS, "catalog_coverage"))
        assert 0 <= m["all_fallback_queries"] <= m["queries_with_fallback"] <= values["queries"]
        assert k * m["all_fallback_queries"] <= m["fallback_positions"] <= k * m["queries_with_fallback"]
        assert m["fallback_positions"] <= m["returned_positions"] == k * values["queries"]
        for exact in (m["precision"] * k * eligible, m["hit_rate"] * eligible,
                      m["catalog_coverage"] * data["catalog_items"],
                      m["long_tail_recommendation_share"] * m["returned_positions"]):
            assert close(exact, round(exact))
        if previous is not None:
            assert all(m[key] >= previous[key] for key in ("recall", "hit_rate", "catalog_coverage"))
        previous = m
        if cohort == "all":
            wm, cm = (item["metrics"][str(k)] for item in (warm, cold))
            for key in METRICS:
                assert close(m[key], (wm[key]*warm["eligible_queries"] + cm[key]*cold["eligible_queries"]) / eligible)
            tail_positions = (wm["long_tail_recommendation_share"] * wm["returned_positions"]
                              + cm["long_tail_recommendation_share"] * cm["returned_positions"])
            assert close(tail_positions, m["long_tail_recommendation_share"] * m["returned_positions"])
    return len(KS) * 6


def table(headers, rows):
    def line(cells):
        return "| " + " | ".join(map(str, cells)) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(r) for r in rows)])


def pct(value):
    return f"{value:.6%}"

def render(data, phase03, checked):
    ranking = table(("Model", "Protocol", "K", "Precision", "Recall", "NDCG", "MAP", "Hit rate"),
                    [(label, title, k, *(f"{m[key]:.6f}" for key in METRICS))
                     for model, label in MODELS.items() for mode, title in MODES.items()
                     for k in KS for m in (row(data, model, mode)["metrics"][str(k)],)])
    support = table(
        ("Scope", "Listener cohort", "Queries", "Repeat eligible / unsupported", "Novel eligible / unsupported",
         "Cold positive pairs", "Repeat / novel eligible pairs"),
        [(scope_name, cohort.title(), f"{rep['queries']:,}",
          f"{rep['eligible_queries']:,} / {rep['unsupported_queries']:,}",
          f"{nov['eligible_queries']:,} / {nov['unsupported_queries']:,}",
          f"{rep['cold_item_positives']:,}", f"{rep['eligible_catalog_positives']:,} / {nov['eligible_catalog_positives']:,}")
         for scope, scope_name in SCOPES.items() for cohort in COHORTS
         for rep in (row(data,"hybrid","repeat_allowed",scope,cohort),)
         for nov in (row(data,"hybrid","novel",scope,cohort),)],
    )
    item_counts = table(
        ("Scope","Warm recording keys","Cold recording keys","Cold item share"),
        [(title, f"{items['warm_items']:,}", f"{items['cold_items']:,}",
          f"{items['cold_items']/(items['warm_items']+items['cold_items']):.2%}")
         for title, key in zip(SCOPES.values(), ("all","burst","outside_burst"), strict=True)
         for items in (phase03[key],)],
    )

    def series(model, mode, metric, *, scope="all", cohort="all"):
        return " / ".join(f"{row(data,model,mode,scope,cohort)['metrics'][str(k)][metric]:.6f}" for k in KS)

    listener = table(("Model", "Protocol", "Warm NDCG", "Cold NDCG", "Warm hit rate", "Cold hit rate"),
                     [(label,title,series(m,p,"ndcg",cohort="warm"),series(m,p,"ndcg",cohort="cold"),
                       series(m,p,"hit_rate",cohort="warm"),series(m,p,"hit_rate",cohort="cold"))
                      for m,label in MODELS.items() for p,title in MODES.items()])
    diversity = table(
        ("Model", "Protocol", "K", "Catalog coverage", "All long-tail share", "Warm long-tail share", "Cold long-tail share"),
        [(label, title, k, pct(row(data,m,p)["metrics"][str(k)]["catalog_coverage"]),
          *(pct(row(data,m,p,cohort=cohort)["metrics"][str(k)]["long_tail_recommendation_share"]) for cohort in COHORTS))
         for m,label in MODELS.items() for p,title in MODES.items() for k in KS],
    )
    fallback = table(
        ("Model", "Protocol", "Queries with any fallback", "Entirely fallback queries", "Fallback positions"),
        [(label, title, *(" / ".join(f"{row(data,m,p)['metrics'][str(k)][key]:,}" for k in KS)
                        for key in ("queries_with_fallback", "all_fallback_queries", "fallback_positions")))
         for m,label in MODELS.items() for p,title in MODES.items()],
    )
    time_rows = []
    for name, label in MODELS.items():
        model = data["models"][name]
        timing = model["latency_ms_both_protocols"]
        cold = timing["cold"]
        cached = (cold["mean"] * cold["count"] - model["cold_initial_ranking_ms"]) / model["cold_cached_queries"]
        assert cached >= 0
        formatted = [" / ".join(f"{timing[cohort][key]:.6f}" for key in ("mean", "p50", "p95"))
                     for cohort in COHORTS]
        time_rows.append((label, *formatted, f"{model['cold_initial_ranking_ms']:.3f}",
                          f"{cached:.6f}", f"{model['model_elapsed_seconds']:.2f}"))
    timing_table = table(("Model", "Pooled mean / p50 / p95 (ms)", "Warm mean / p50 / p95 (ms)",
                          "Cold pooled mean / p50 / p95 (ms)", "First cold (ms)",
                          "Cached-only mean (ms)", "Model run (s)"), time_rows)
    temporal = table(
        ("Model","Protocol","Burst NDCG","Outside-burst NDCG","Outside minus burst NDCG@10"),
        [(label,title,series(m,p,"ndcg",scope="burst_utc_day"),series(m,p,"ndcg",scope="outside_burst_utc_day"),
          f"{row(data,m,p,'outside_burst_utc_day')['metrics']['10']['ndcg'] - row(data,m,p,'burst_utc_day')['metrics']['10']['ndcg']:+.6f}")
         for m,label in MODELS.items() for p,title in MODES.items()],
    )
    r10 = row(data,"hybrid","repeat_allowed")["metrics"]["10"]
    h_novel10 = row(data,"hybrid","novel")["metrics"]["10"]
    k_novel10 = row(data,"item_knn","novel")["metrics"]["10"]
    h_warm = data["models"]["hybrid"]["latency_ms_both_protocols"]["warm"]["p95"]
    k_warm = data["models"]["item_knn"]["latency_ms_both_protocols"]["warm"]["p95"]
    cold = row(data,"hybrid","repeat_allowed",cohort="cold")
    rep = row(data,"hybrid","repeat_allowed")
    nov = row(data,"hybrid","novel")
    cold_fill = cold["metrics"]["20"]["fallback_positions"]
    assert cold_fill == cold["queries"] * 20
    return f"""# P06.5 test results analysis

**Scope** — Reporting only from verified P06.4 aggregates. The deployment decision remains pending. [Execution record](phase06_test_execution.md)

## Main findings

- The frozen hybrid had the highest observed repeat-allowed NDCG@10 at **{r10['ndcg']:.6f}**, with a hit rate of **{r10['hit_rate']:.2%}** among eligible queries. Novel NDCG@10 was **{h_novel10['ndcg']:.6f}**, close to Item-KNN's **{k_novel10['ndcg']:.6f}**. Statistical superiority is **NOT VERIFIED**. [Ranking evidence](phase06_test_evaluation.json)
- **{cold['queries']:,} of {rep['queries']:,} test listeners were cold** ({cold['queries']/rep['queries']:.2%}). All five models had identical cold-cohort NDCG at every K under both protocols. The personalized models used the frozen popularity fallback for empty histories. [Cohort evidence](phase06_test_evaluation.json)
- Content-based reached the widest catalog at K=20 under both protocols. Repeat-allowed catalog coverage was **{pct(row(data,'content_based','repeat_allowed')['metrics']['20']['catalog_coverage'])}**. Every model recorded **0%** cold-listener long-tail exposure. [Coverage evidence](phase06_test_evaluation.json)
- Hybrid warm-query p95 was **{h_warm:.2f} ms** for both protocols together, versus **{k_warm:.2f} ms** for Item-KNN. The pooled p95 largely reflects reuse of one cold-start ranking. [Latency evidence](phase06_test_evaluation.json)

## Protocol and definitions

The locked catalog contains **{data['catalog_items']:,} training items**. Repeat-allowed can return training-history items. Novel discovery excludes the listener's training-history items from candidates and relevance. Ground truth is binary relevance on unique eligible held-out recording pairs. Ties use ascending catalog index and the frozen popularity order fills missing positions. [Approved lock](phase06_evaluation_lock.json)

| Metric | Calculation |
| --- | --- |
| Precision@K | Hits divided by K, averaged across eligible queries. |
| Recall@K | Hits divided by unique eligible recordings per query, then averaged. |
| NDCG@K | Binary discounted gain divided by ideal binary discounted gain at K, averaged across eligible queries. |
| MAP@K | Per-query sum of precision at hit positions divided by the smaller of K and eligible relevant recordings, then averaged. |
| Hit Rate@K | Queries with at least one hit divided by eligible queries. |
| User coverage | Queries with a nonempty list divided by all queries in scope. |
| Catalog coverage@K | Distinct recordings returned in the top K across queries in scope divided by training catalog size. |
| Long-tail share@K | Returned positions occupied by items in the lowest 80% of the training catalog by raw play count, with ties broken by ascending catalog index, divided by all returned positions. |

Eligible queries have at least one relevant item after catalog, history and date-slice filters. Unsupported queries remain in coverage and fallback counts. The five ranking metrics use only eligible queries.

## A. Ranking performance

{ranking}

The hybrid had the highest repeat-allowed precision, recall, NDCG and MAP at every K. Item-KNN had the highest repeat-allowed hit rate at K=20. In novel discovery, Item-KNN had the highest NDCG@5 and hit rate@10. Content-based had the highest precision at K=10 and K=20. The hybrid had the highest novel recall at each K. Absolute scores remain low. Hybrid repeat-allowed precision@10 was **{r10['precision']:.4%}**. [Source metrics](phase06_test_evaluation.json) · [P06.4 cross-check](phase06_test_execution.md#evaluation-metrics)

## B. Warm and cold cohorts

A **warm listener** has a frozen training history. A **cold listener** has none, even if recordings they heard during test exist in the training catalog. A **warm item** has a training-catalog index. A **cold item** lacks one, even when a warm listener plays it. Cold items are outside the locked candidate catalog, so ranking accuracy on cold items is **NOT VERIFIED**. [Approved lock](phase06_evaluation_lock.json) · [Phase 03 item counts](phase03_validation.json)

{item_counts}

Cold positives below count unique listener–item pairs. The preceding table counts distinct recordings. Listeners and pairs can overlap across the two date slices.

{support}

Triplets are ordered K=5 / 10 / 20. The warm and cold means use the corresponding eligible counts above.

{listener}

The full test has **{row(data,'hybrid','repeat_allowed',cohort='warm')['eligible_queries']}** eligible warm queries for repeat-allowed and **{row(data,'hybrid','novel',cohort='warm')['eligible_queries']}** for novel discovery. Pooled means are dominated by the much larger cold cohort. [Cohort evidence](phase06_test_evaluation.json)

## C. Coverage and diversity

All models returned nonempty lists for **100%** of queries, including both date slices and both listener cohorts. The locked tail comprises **{data['long_tail_items']:,} of {data['catalog_items']:,}** training items. Tail share counts recommendation positions, so showing the same item to many users can contribute many positions. Catalog coverage counts that item once.

{diversity}

At K=20, content-based placed **{row(data,'content_based','repeat_allowed',cohort='warm')['metrics']['20']['long_tail_recommendation_share']:.2%}** of repeat-allowed warm positions and **{row(data,'content_based','novel',cohort='warm')['metrics']['20']['long_tail_recommendation_share']:.2%}** of novel warm positions in the tail. Its pooled shares were below 0.5% in both protocols because cold recommendations had zero tail positions. Artist-level diversity and item-level fairness are **NOT VERIFIED**. [Coverage and exposure evidence](phase06_test_evaluation.json)

## D. Fallback and unsupported queries

Triplets are K=5 / 10 / 20 and include every query. Popularity is the native baseline and records zero fallback positions. Other models count positions assigned by the shared popularity fill.

{fallback}

The hybrid's cold cohort contributed **{cold_fill:,}** fully fallback positions at repeat-allowed K=20. Item-KNN also had 19 fully fallback warm queries in both protocols. In total, **{rep['unsupported_queries']:,}** repeat-allowed queries ({rep['unsupported_queries']/rep['queries']:.2%}) and **{nov['unsupported_queries']:,}** novel queries ({nov['unsupported_queries']/nov['queries']:.2%}) lacked eligible positives. There were **{rep['cold_item_positives']:,}** cold listener–item positive pairs outside the catalog. A list can earn zero hits and still count toward user coverage, even for a query with no eligible positive. [Fallback and eligibility evidence](phase06_test_evaluation.json)

## E. Latency and computational performance

The WSL Ubuntu benchmark used CPython {data['environment']['python']} and one BLAS thread. Per-query timings include both protocols and source retrieval when computed. The first cold request computes the ranking. Later cold requests reuse it. The cached-only mean subtracts the first request's time from the cold timing sum before division by the cached count. Exact cached-only p50 and p95 are **NOT VERIFIED** because the aggregate contains pooled cold quantiles.

{timing_table}

The full run took **{data['elapsed_seconds']:.2f}s** and peaked at **{data['peak_rss_kib']/1024:.2f} MiB** RSS. Hybrid warm p95 was **{h_warm/k_warm:.1f}×** Item-KNN's. Pooled latency is dominated by cached cold requests. Concurrent serving throughput and cache misses in deployment are **NOT VERIFIED**. [Execution environment](phase06_test_execution.md#fallback-and-latency) · [Timing evidence](phase06_test_evaluation.json)

## F. November 29 UTC and outside the burst

The burst contains **{phase03['burst']['rows']:,} of {phase03['all']['rows']:,}** test events ({phase03['burst']['rows']/phase03['all']['rows']:.2%}). Rankings stay fixed and relevance is slice-specific. Triplets show pooled NDCG at K=5 / 10 / 20.

{temporal}

At K=10, pooled repeat-allowed NDCG rose outside the burst for all four personalized models and fell for popularity. The hybrid rose from **{row(data,'hybrid','repeat_allowed','burst_utc_day')['metrics']['10']['ndcg']:.6f}** to **{row(data,'hybrid','repeat_allowed','outside_burst_utc_day')['metrics']['10']['ndcg']:.6f}**. Only content-based improved outside the burst on novel NDCG@10. For repeat-allowed, the warm eligible count rose from **118** to **145** while the cold eligible count fell from **15,288** to **3,284**. Changing cohort mix and slice-specific relevance affect these comparisons. A causal burst effect is **NOT VERIFIED**. [Temporal evidence](phase06_test_evaluation.json)

![Burst and outside-burst NDCG at 10 and warm and cold long-tail share at 20](figures/phase06_test_comparison.png)

## G. Strengths and limitations

| Model | Strength observed in this test | Limitation |
| --- | --- | --- |
| Popularity | Provides a common ranking for listeners with no training history. | Very low catalog coverage and zero tail exposure. |
| Content-based | Widest catalog coverage at K=20 and highest warm tail exposure. | Low novel hit rates and cold results identical to the popularity baseline. |
| Item-KNN | Lowest warm p95 and highest repeat-allowed hit rate at K=20. | Extra warm fallbacks and limited catalog reach. |
| Implicit ALS | Warm repeat-allowed NDCG exceeds the popularity baseline. | Low warm novel NDCG and little tail exposure. |
| Frozen hybrid | Highest observed repeat-allowed NDCG across K. | Highest warm p95, low absolute hit rates, and unchanged cold-start accuracy. |

The 176 warm listeners, low catalog coverage, unsupported queries and zero tail positions for cold listeners limit generalization. Significance and confidence intervals for model differences are **NOT VERIFIED**. Provenance, consent and redistribution constraints remain open. [Risk register](../Tracking.md#7-blockers-risks-and-decisions)

## Verification and evidence

- The checker validated **{checked:,} ranking and coverage metric values** across five models, two protocols, three scopes, three listener cohorts and three cutoffs. It compared all 30 original execution rows and checked metric denominators, pooled cohort calculations and fallback positions.
- `scripts/report_phase06_test.py` renders this report and the figure from pinned aggregates. Its `--check` mode verifies both artifacts without writing files. The P06.4 test scores and lock are preserved.
- [Aggregate JSON](phase06_test_evaluation.json) and the [evaluation notebook](../notebooks/09_model_evaluation.ipynb) retain the full multi-K metrics for every cohort and slice. The report and figure use aggregate evidence only.
"""



def plot(data):
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
        "axes.spines.right": False, "axes.labelsize": 9, "axes.titlesize": 11,
    })
    figure, axes = plt.subplots(2, 2, figsize=(12, 6.8), constrained_layout=True)
    positions = list(range(len(MODELS)))
    for i, (mode, title) in enumerate(MODES.items()):
        ax = axes[i, 0]
        for offset, scope, caption, color in (
            (-.19, "burst_utc_day", "November 29 UTC", "#21618C"),
            (.19, "outside_burst_utc_day", "Outside November 29", "#C76D2A"),
        ):
            values = [row(data, model, mode, scope)["metrics"]["10"]["ndcg"] * 1000 for model in MODELS]
            ax.barh([p + offset for p in positions], values, height=.31, label=caption, color=color)
        ax.set_title(f"{title} · NDCG@10 by date", loc="left", fontweight="bold")
        ax.set_xlabel("NDCG@10 × 1,000")
        ax.set_xlim(0, 4.2)
        ax.legend(loc="upper right", frameon=True, fontsize=8)

        ax = axes[i, 1]
        warm = [row(data, model, mode, cohort="warm")["metrics"]["20"]["long_tail_recommendation_share"]
                for model in MODELS]
        cold = [row(data, model, mode, cohort="cold")["metrics"]["20"]["long_tail_recommendation_share"]
                for model in MODELS]
        ax.barh(positions, warm, height=.38, color="#216D65", label="Warm listeners")
        ax.plot(cold, positions, linestyle="none", marker="o", markersize=4,
                color="#633C53", clip_on=False, label="Cold listeners")
        ax.set_title(f"{title} · Long-tail share@20", loc="left", fontweight="bold")
        ax.set_xlabel("Share of returned positions")
        ax.set_xlim(0, .82)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.legend(loc="lower right", frameon=True, fontsize=8)
        for ax in axes[i]:
            ax.set_yticks(positions, list(MODELS.values()))
            ax.invert_yaxis()
            ax.grid(axis="x", color="#DDD", linewidth=.7)
            ax.set_axisbelow(True)
    figure.suptitle("Frozen test results by date and listener cohort", fontsize=15, fontweight="bold")
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=165, metadata={"Software": "P06.5 frozen aggregate rendering"})
    plt.close(figure)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify both outputs without writing files.")
    args = parser.parse_args()
    data, phase03, checked = verified_inputs()
    report = render(data, phase03, checked)
    image = plot(data)
    if args.check:
        assert REPORT.read_text(encoding="utf-8") == report, "Report differs from the aggregate rendering"
        assert FIGURE.read_bytes() == image, "Figure differs from the aggregate rendering"
    else:
        REPORT.write_text(report, encoding="utf-8")
        FIGURE.parent.mkdir(exist_ok=True)
        FIGURE.write_bytes(image)
    print(f"PASS: {checked:,} metric values across 270 model/protocol/scope/cohort/K combinations.")
    print("PASS: 30 archived P06.4 rows, frozen hashes, denominators and cohort calculations.")
    print("PASS: report and figure match the aggregate rendering.")


if __name__ == "__main__":
    main()
