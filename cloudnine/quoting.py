"""Episode 1 business logic: RFQ intake, similar-job analysis, capacity, pricing, drafts.

Plain functions (no model calls) so they can be tested and reused by the UI.
Every result carries a `sources` list that the agent cites and the UI shows as evidence.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from cloudnine import costing
from cloudnine.config import SETTINGS
from cloudnine.data_access import fetch
from generator import scenario as S

_ID = re.compile(r"^[A-Za-z0-9\-]+$")


def _safe_id(v: str, what: str) -> str:
    if not _ID.match(v or ""):
        raise ValueError(f"Invalid {what}: {v!r}")
    return v


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


# ------------------------------------------------------------------------------ RFQ intake
def list_inbox() -> dict:
    root = SETTINGS.data_dir / "inbox"
    items = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        items.append({"rfq_id": d.name, "files": sorted(f.name for f in d.iterdir())})
    return {"inbox": items}


def read_rfq(rfq_id: str) -> dict:
    d = SETTINGS.data_dir / "inbox" / _safe_id(rfq_id, "rfq_id")
    if not d.is_dir():
        raise FileNotFoundError(f"No RFQ {rfq_id} in inbox")
    spec_pdf = next((f.name for f in d.glob("*.pdf")), None)
    return {
        "rfq_id": rfq_id,
        "email": (d / "email.txt").read_text(encoding="utf-8"),
        "spec_sheet": (d / "spec_sheet.md").read_text(encoding="utf-8"),
        "sources": [f"inbox/{rfq_id}/email.txt", f"inbox/{rfq_id}/{spec_pdf}"],
    }


def get_customer(customer_id: str) -> dict:
    df = fetch("customers", customer_id=_safe_id(customer_id, "customer_id"))
    if df.empty:
        return {"found": False, "customer_id": customer_id}
    jobs = fetch("jobs", customer_id=customer_id)
    hist = jobs[["job_id", "product_type", "format_code", "cases", "start_date", "status"]]
    return {"found": True, "customer": _records(df)[0], "job_history": _records(hist),
            "sources": [f"customers.csv: {customer_id}", f"jobs.csv: customer_id={customer_id}"]}


def find_customer(name: str) -> dict:
    df = fetch("customers")
    hit = df[df["name"].str.lower().str.contains(name.lower().split()[0], regex=False)]
    return {"matches": _records(hit), "sources": ["customers.csv"]}


# ------------------------------------------------------------------------------ similar jobs
def find_similar_jobs(format_code: str, carbonated: bool, sku_count: int, cases: int,
                      top_n: int = 5) -> dict:
    jobs = fetch("jobs", status="Closed")
    costs = fetch("job_costs")
    is_carb = "Y" if carbonated else "N"

    def score(r) -> float:
        s = 40 * (r.format_code == format_code) + 20 * (r.carbonated == is_carb)
        s += 15 * max(0.0, 1 - abs(int(r.sku_count) - sku_count) / 4)
        s += 15 * max(0.0, 1 - abs(math.log(r.cases / cases)) / math.log(4))
        s += 10 * (r.product_type == "Sparkling water" if carbonated else r.product_type == "Still water")
        return round(s, 1)

    jobs = jobs.assign(similarity=jobs.apply(score, axis=1)).sort_values(
        ["similarity", "start_date"], ascending=[False, False]).head(top_n)
    jobs = jobs.assign(
        quoted_margin_pct=(1 - jobs.est_cost_per_case / jobs.quoted_price_per_case) * 100,
        realized_margin_pct=(1 - jobs.act_cost_per_case / jobs.quoted_price_per_case) * 100,
    ).round({"quoted_margin_pct": 1, "realized_margin_pct": 1})

    sel = costs[costs.job_id.isin(jobs.job_id)].merge(jobs[["job_id", "cases"]], on="job_id")
    agg = []
    for b, g in sel.groupby("cost_bucket", sort=False):
        est = (g.est_per_case * g.cases).sum() / g.cases.sum()
        act = (g.act_per_case * g.cases).sum() / g.cases.sum()
        est, act = float(est), float(act)
        agg.append({"cost_bucket": b, "avg_est_per_case": round(est, 4),
                    "avg_act_per_case": round(act, 4),
                    "variance_pct": round((act / est - 1) * 100, 1) if est else None,
                    "variance_usd_per_case": round(act - est, 4)})
    agg.sort(key=lambda x: -abs(x["variance_usd_per_case"]))

    cols = ["job_id", "customer_id", "line_id", "product_type", "sku_count", "flavors", "cases",
            "start_date", "similarity", "est_cost_per_case", "act_cost_per_case",
            "cost_variance_pct", "quoted_margin_pct", "realized_margin_pct", "est_oee", "act_oee",
            "est_changeover_hrs_each", "act_changeover_hrs_each"]
    w = jobs.cases
    return {
        "similar_jobs": _records(jobs[cols]),
        "variance_by_bucket_weighted": agg,
        "summary": {
            "jobs_compared": int(len(jobs)),
            "avg_cost_variance_pct": round(float((jobs.cost_variance_pct * w).sum() / w.sum()), 2),
            "avg_quoted_margin_pct": round(float(jobs.quoted_margin_pct.mean()), 1),
            "avg_realized_margin_pct": round(float(jobs.realized_margin_pct.mean()), 1),
            "avg_est_oee": round(float(jobs.est_oee.mean()), 3),
            "avg_act_oee": round(float(jobs.act_oee.mean()), 3),
            "avg_est_changeover_hrs": round(float(jobs.est_changeover_hrs_each.mean()), 2),
            "avg_act_changeover_hrs": round(float(jobs.act_changeover_hrs_each.mean()), 2),
        },
        "method": "Similarity = format 40 + carbonation 20 + SKU count 15 + volume 15 + product type 10. "
                  "Bucket variance is volume-weighted.",
        "sources": [f"jobs.csv: {j}" for j in jobs.job_id] + ["job_costs.csv"],
    }


# ------------------------------------------------------------------------------ changeovers
def get_changeover_plan(flavors: list[str]) -> dict:
    cyc = costing.cycle_changeovers(flavors, S.HIGH_CARRYOVER_FLAVORS, S.STANDARD_CHANGEOVER_HRS,
                                    S.HIGH_CARRYOVER_CHANGEOVER_HRS)
    total = sum(c["hours"] for c in cyc)
    return {
        "recommended_sequence": costing.sequence_flavors(flavors, S.HIGH_CARRYOVER_FLAVORS),
        "changeovers_per_cycle": cyc,
        "cycle_changeover_hours": round(total, 2),
        "avg_hours_per_changeover": round(total / len(cyc), 3) if cyc else 0.0,
        "estimating_standard_hours": S.STANDARD_CHANGEOVER_HRS,
        "rule": "Extended rinse (1.25 h) into or out of Black Cherry, Cola, Ginger, and from any "
                "flavor into Unflavored. Otherwise 0.5 h.",
        "sources": ["SOP-PRD-021 sections 2 and 4", "EST-GL-002 section 1"],
    }


# ------------------------------------------------------------------------------ capacity
def _line(line_id: str) -> dict:
    df = fetch("lines", line_id=_safe_id(line_id, "line_id"))
    if df.empty:
        raise ValueError(f"Unknown line {line_id}")
    return _records(df)[0]


def _cases_per_hour(line: dict, format_code: str, oee: float | None) -> float:
    upc = S.FORMATS[format_code]["units_per_case"]
    return line["rated_bpm"] * 60 / upc * (oee if oee is not None else line["standard_oee"])


def _weeks(ship_start: str, ship_end: str) -> tuple[str, str]:
    s = datetime.strptime(ship_start, "%Y-%m-%d") - timedelta(days=7)
    return s.strftime("%Y-%m-%d"), ship_end


def check_line_capacity(line_id: str, format_code: str, cases: int, ship_start: str,
                        ship_end: str, changeover_hours_per_week: float,
                        oee: float | None = None) -> dict:
    line = _line(line_id)
    if format_code not in line["formats"].split("|"):
        return {"feasible": False, "reason": f"{line_id} cannot run {format_code}"}
    lo, hi = _weeks(ship_start, ship_end)
    sched = fetch("line_schedule", line_id=line_id)
    sched = sched[(sched.week_start >= lo) & (sched.week_start <= hi)].sort_values("week_start")
    n = len(sched)
    if n == 0:
        return {"feasible": False, "reason": "No schedule rows for the ship window"}
    cph = _cases_per_hour(line, format_code, oee)
    run_hrs = cases / n / cph
    req = run_hrs + changeover_hours_per_week
    weeks = []
    for r in sched.itertuples():
        weeks.append({"week_start": r.week_start, "free_hrs": r.free_hrs,
                      "required_hrs": round(req, 1), "gap_hrs": round(min(r.free_hrs - req, 0), 1),
                      "booked_detail": r.booked_detail})
    short = [w for w in weeks if w["gap_hrs"] < 0]

    # Alternate lines at the same plant that run this format.
    alts = []
    lines = fetch("lines", plant_id=line["plant_id"])
    for ln in _records(lines):
        if ln["line_id"] == line_id or format_code not in ln["formats"].split("|"):
            continue
        s2 = fetch("line_schedule", line_id=ln["line_id"])
        s2 = s2[s2.week_start.isin([w["week_start"] for w in short])]
        cph2 = _cases_per_hour(ln, format_code, None)
        alts.append({"line_id": ln["line_id"], "rated_bpm": ln["rated_bpm"],
                     "free_hrs_in_short_weeks": float(s2.free_hrs.sum()),
                     "cases_per_hour_std": round(cph2, 0),
                     "max_cases_in_short_weeks": int(s2.free_hrs.sum() * cph2 * 0.8)})
    shortfall_hrs = -sum(w["gap_hrs"] for w in short)
    return {
        "line_id": line_id, "weeks_in_window": n, "cases_per_hour": round(cph, 0),
        "oee_used": oee if oee is not None else line["standard_oee"],
        "required_hrs_per_week": round(req, 1),
        "total_required_hrs": round(req * n, 1), "total_free_hrs": float(sched.free_hrs.sum()),
        "feasible_on_this_line_alone": not short,
        "short_weeks": short, "shortfall_hrs": round(shortfall_hrs, 1),
        "shortfall_cases": int(shortfall_hrs * cph),
        "all_weeks": weeks, "alternate_lines": alts,
        "assumption": "Volume spread evenly across production weeks.",
        "sources": [f"line_schedule.csv: {line_id} {lo} to {hi}", f"lines.csv: {line_id}"]
                   + [f"line_schedule.csv: {a['line_id']}" for a in alts],
    }


# ------------------------------------------------------------------------------ pricing
def _cost_on_line(line: dict, format_code: str, cases: int, mats: list[dict], changeovers: int,
                  ch_hrs: float, oee: float | None, adjust: dict | None) -> dict:
    return costing.cost_per_case(
        materials=mats, rated_bpm=line["rated_bpm"],
        units_per_case=S.FORMATS[format_code]["units_per_case"],
        oee=oee if oee is not None else line["standard_oee"], crew=line["crew"],
        labor_rate_hr=line["labor_rate_hr"], overhead_rate_hr=line["overhead_rate_hr"],
        cases=cases, changeover_count=changeovers, changeover_hrs_each=ch_hrs,
        qa_per_case=S.QA_COST_PER_CASE, bucket_adjust_pct=adjust)


def calculate_quote(format_code: str, line_id: str, cases: int, sku_count: int,
                    production_weeks: int, margin_pct: float, oee: float | None = None,
                    changeover_hrs_each: float | None = None,
                    bucket_adjust_pct: dict | None = None, alt_line_id: str | None = None,
                    alt_line_cases: int = 0, alt_line_oee: float | None = None) -> dict:
    mats = _records(fetch("materials", format_code=format_code))
    if not mats:
        raise ValueError(f"No material standards for {format_code}")
    ch = changeover_hrs_each if changeover_hrs_each is not None else S.STANDARD_CHANGEOVER_HRS
    total_changeovers = sku_count * production_weeks if sku_count > 1 else 0
    primary = _line(line_id)
    alt_cases = int(alt_line_cases or 0) if alt_line_id else 0
    if alt_cases >= cases:
        raise ValueError("alt_line_cases must be less than total cases")
    p_cases = cases - alt_cases

    p_ch = round(total_changeovers * p_cases / cases)
    parts = [("primary", primary, p_cases, _cost_on_line(primary, format_code, p_cases, mats, p_ch,
                                                         ch, oee, bucket_adjust_pct))]
    if alt_cases:
        alt = _line(alt_line_id)
        parts.append(("alternate", alt, alt_cases,
                      _cost_on_line(alt, format_code, alt_cases, mats, total_changeovers - p_ch, ch,
                                    alt_line_oee, bucket_adjust_pct)))
    blended = {b: round(sum(c["per_case"][b] * n for _, _, n, c in parts) / cases, 4)
               for b in costing.BUCKETS}
    total = round(sum(blended.values()), 4)
    price = costing.price_from_cost(total, margin_pct, cases)

    std = _cost_on_line(primary, format_code, cases, mats, total_changeovers,
                        S.STANDARD_CHANGEOVER_HRS, None, None)
    std_price = costing.price_from_cost(std["total_per_case"], margin_pct, cases)
    realized_if_std = (1 - total / std_price["price_per_case"]) * 100

    return {
        "inputs": {"format_code": format_code, "line_id": line_id, "cases": cases,
                   "sku_count": sku_count, "production_weeks": production_weeks,
                   "margin_pct": margin_pct, "oee": oee, "changeover_hrs_each": ch,
                   "bucket_adjust_pct": bucket_adjust_pct or {}, "alt_line_id": alt_line_id,
                   "alt_line_cases": alt_cases, "alt_line_oee": alt_line_oee},
        "cost_per_case_by_bucket": blended,
        "total_cost_per_case": total,
        **price,
        "line_plan": [{"role": r, "line_id": ln["line_id"], "cases": n, **c["drivers"]}
                      for r, ln, n, c in parts],
        "comparison_to_standard_estimate": {
            "standard_cost_per_case": std["total_per_case"],
            "standard_price_per_case": std_price["price_per_case"],
            "cost_difference_per_case": round(total - std["total_per_case"], 4),
            "margin_if_quoted_at_standard_pct": round(realized_if_std, 1),
            "margin_dollars_at_risk_if_standard": round(
                (total - std["total_per_case"]) * cases, 0),
        },
        "sources": [f"materials.csv: {format_code} effective {mats[0]['effective_date']}",
                    f"lines.csv: {line_id}" + (f", {alt_line_id}" if alt_cases else ""),
                    "EST-GL-002 cost model"],
    }


# ------------------------------------------------------------------------------ drafts
def _draft_path(rfq_id: str) -> Path:
    d = SETTINGS.out_dir / "quotes"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{_safe_id(rfq_id, 'rfq_id')}.json"


def save_quote_draft(rfq_id: str, customer_id: str, calc_inputs: dict, product: str,
                     assumptions: list[str], open_questions: list[str],
                     clarification_email: str, risk_notes: list[str],
                     evidence: list[str]) -> dict:
    allowed = {"format_code", "line_id", "cases", "sku_count", "production_weeks", "margin_pct",
               "oee", "changeover_hrs_each", "bucket_adjust_pct", "alt_line_id",
               "alt_line_cases", "alt_line_oee"}
    calc = calculate_quote(**{k: v for k, v in calc_inputs.items() if k in allowed})
    draft = {
        "quote_id": f"Q-{rfq_id}",
        "rfq_id": rfq_id, "customer_id": customer_id, "product": product,
        "status": "PENDING_APPROVAL",
        "prepared_by": "Claude on Amazon Bedrock (Cloud Nine estimating assistant)",
        "approver": "Mei Lin Tan, Estimator",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "calculation": calc, "assumptions": assumptions, "open_questions": open_questions,
        "clarification_email": clarification_email, "risk_notes": risk_notes,
        "evidence": evidence, "history": [{"at": datetime.now().isoformat(timespec="seconds"),
                                           "event": "Draft created by assistant"}],
    }
    _draft_path(rfq_id).write_text(json.dumps(draft, indent=2), encoding="utf-8")
    return {"saved": True, "status": draft["status"], "quote_id": draft["quote_id"],
            "price_per_case": calc["price_per_case"], "contract_value": calc["contract_value"],
            "note": "Draft saved. Only the estimator can release it from the approval screen."}


def load_draft(rfq_id: str) -> dict | None:
    p = _draft_path(rfq_id)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def release_quote(rfq_id: str, reviewer: str, margin_pct: float, clarification_email: str) -> dict:
    """Called only from the UI after a human clicks Release. Not exposed to the agent."""
    draft = load_draft(rfq_id)
    if not draft:
        raise FileNotFoundError("No draft to release")
    inputs = {**draft["calculation"]["inputs"], "margin_pct": margin_pct}
    draft["calculation"] = calculate_quote(**inputs)
    draft.update(status="RELEASED", released_by=reviewer,
                 released_at=datetime.now().isoformat(timespec="seconds"),
                 clarification_email=clarification_email)
    draft["history"].append({"at": draft["released_at"],
                             "event": f"Released by {reviewer} at {margin_pct}% margin"})
    _draft_path(rfq_id).write_text(json.dumps(draft, indent=2), encoding="utf-8")
    letter = quote_letter(draft)
    lp = _draft_path(rfq_id).with_name(f"{draft['quote_id']}_Quote_Letter.md")
    lp.write_text(letter, encoding="utf-8")
    try:
        from generator.pdf import md_to_pdf
        md_to_pdf(letter, lp.with_suffix(".pdf"),
                  header="CLOUD NINE FIZZ WORKS  |  QUOTATION  |  FICTIONAL DEMO")
    except Exception:  # PDF is a nice-to-have
        pass
    return draft


def quote_letter(d: dict) -> str:
    c = d["calculation"]
    lines = " + ".join(f"{p['line_id']} ({p['cases']:,} cases)" for p in c["line_plan"])
    a = "\n".join(f"- {x}" for x in d["assumptions"])
    q = "\n".join(f"- {x}" for x in d["open_questions"])
    cust = fetch("customers", customer_id=d["customer_id"])
    to = cust["name"].iloc[0] if not cust.empty else d["customer_id"]
    fmt = S.FORMATS.get(c["inputs"]["format_code"], {}).get("desc", c["inputs"]["format_code"])
    return f"""# Quotation {d['quote_id']}

**To:** {to}, Private Brands - Beverages
**From:** Cloud Nine Fizz Works, Penang plant, Malaysia
**Date:** {d.get('released_at', '')[:10]}
**RFQ:** {d['rfq_id']} - {d['product']}

| Item | Value |
|---|---|
| Price per case ({fmt}) | USD {c['price_per_case']:.2f} |
| Volume | {c['inputs']['cases']:,} cases |
| Estimated contract value | USD {c['contract_value']:,.0f} |
| Production | {lines} |
| Validity | Through 31 December 2026 |

## Assumptions
{a}

## Open questions (price may change once confirmed)
{q}

Released by {d.get('released_by', '')}.
"""
