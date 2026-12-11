"""Deterministic cost model shared by the data generator and the agent tools.

The model never does pricing arithmetic itself. It calls these functions through
tools, so every number in a quote is reproducible and traceable.
"""
from __future__ import annotations

BUCKETS = [
    "preform", "closure", "label", "ingredients", "co2", "packaging",
    "direct_labor", "line_overhead", "changeover", "qa",
]

UNFLAVORED = "Unflavored"


def changeover_hours(prev_flavor: str, next_flavor: str, high_carryover: list[str],
                     standard_hrs: float, extended_hrs: float) -> float:
    """SOP-PRD-021 rule: extended rinse if either side is a high-carryover flavor,
    or if switching from any flavored product into unflavored water."""
    if prev_flavor in high_carryover or next_flavor in high_carryover:
        return extended_hrs
    if next_flavor == UNFLAVORED and prev_flavor != UNFLAVORED:
        return extended_hrs
    return standard_hrs


def sequence_flavors(flavors: list[str], high_carryover: list[str]) -> list[str]:
    """Recommended weekly sequence: unflavored first, light flavors next,
    high-carryover flavors last (per SOP-PRD-021 section 4)."""
    unflav = [f for f in flavors if f == UNFLAVORED]
    heavy = [f for f in flavors if f in high_carryover]
    light = [f for f in flavors if f not in unflav and f not in heavy]
    return unflav + light + heavy


def cycle_changeovers(flavors: list[str], high_carryover: list[str],
                      standard_hrs: float, extended_hrs: float) -> list[dict]:
    """Changeovers in one production cycle, including the wrap back to the first flavor."""
    if len(flavors) <= 1:
        return []
    seq = sequence_flavors(flavors, high_carryover)
    out = []
    for i, f in enumerate(seq):
        nxt = seq[(i + 1) % len(seq)]
        out.append({"from": f, "to": nxt,
                    "hours": changeover_hours(f, nxt, high_carryover, standard_hrs, extended_hrs)})
    return out


def cost_per_case(*, materials: list[dict], rated_bpm: float, units_per_case: int, oee: float,
                  crew: int, labor_rate_hr: float, overhead_rate_hr: float, cases: int,
                  changeover_count: int, changeover_hrs_each: float, qa_per_case: float,
                  bucket_adjust_pct: dict | None = None) -> dict:
    """Return cost per case by bucket plus the drivers used to compute it."""
    bucket_adjust_pct = bucket_adjust_pct or {}
    buckets = {b: 0.0 for b in BUCKETS}
    for m in materials:
        buckets[m["bucket"]] += float(m["unit_cost"]) * float(m["qty_per_case"])

    cases_per_hr = rated_bpm * 60 / units_per_case * oee
    run_hours = cases / cases_per_hr
    line_cost_hr = crew * labor_rate_hr + overhead_rate_hr
    changeover_total_hrs = changeover_count * changeover_hrs_each

    buckets["direct_labor"] = run_hours * crew * labor_rate_hr / cases
    buckets["line_overhead"] = run_hours * overhead_rate_hr / cases
    buckets["changeover"] = changeover_total_hrs * line_cost_hr / cases
    buckets["qa"] = qa_per_case

    for b, pct in bucket_adjust_pct.items():
        if b not in buckets:
            raise ValueError(f"Unknown cost bucket '{b}'. Valid: {BUCKETS}")
        buckets[b] *= 1 + float(pct) / 100

    buckets = {b: round(v, 4) for b, v in buckets.items()}
    return {
        "per_case": buckets,
        "total_per_case": round(sum(buckets.values()), 4),
        "drivers": {
            "cases_per_hour": round(cases_per_hr, 1),
            "run_hours": round(run_hours, 1),
            "changeover_count": changeover_count,
            "changeover_hrs_each": changeover_hrs_each,
            "changeover_total_hours": round(changeover_total_hrs, 1),
            "line_cost_per_hour": round(line_cost_hr, 2),
            "oee": oee,
        },
    }


def price_from_cost(total_cost_per_case: float, margin_pct: float, cases: int) -> dict:
    """Margin on price: price = cost / (1 - margin)."""
    if not 0 <= margin_pct < 90:
        raise ValueError("margin_pct must be between 0 and 90")
    price = total_cost_per_case / (1 - margin_pct / 100)
    return {
        "price_per_case": round(price, 4),
        "margin_pct": margin_pct,
        "contract_value": round(price * cases, 2),
        "gross_margin_usd": round((price - total_cost_per_case) * cases, 2),
    }
