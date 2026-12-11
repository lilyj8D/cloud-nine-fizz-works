"""Episode 4 business logic: the plant manager's weekly report.

Clock: scenario.EP4_AS_OF (Friday 22:30). Daily production rows are day totals.
All money uses the finance standards in scenario.COSTS and the material standards in the ERP.
Plain, deterministic functions; each result carries `sources`.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from cloudnine import quoting
from cloudnine.config import SETTINGS
from cloudnine.data_access import fetch
from generator import scenario as S

AS_OF = S.EP4_AS_OF
WEEK = S.REPORT_WEEK
BASE = S.BASELINE_WEEKS
C = S.COSTS
_ID = re.compile(r"^[A-Za-z0-9\-]+$")


def _safe_id(v: str, what: str) -> str:
    if not _ID.match(v or ""):
        raise ValueError(f"Invalid {what}: {v!r}")
    return v


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


def _prod(plant_id: str, log: bool = True) -> pd.DataFrame:
    return fetch("production_daily", _log=log, plant_id=_safe_id(plant_id, "plant_id"))


def _between(df: pd.DataFrame, col: str, a: str, b: str) -> pd.DataFrame:
    return df[(df[col] >= a) & (df[col] <= b + " 23:59")]


def now() -> dict:
    return {"now": AS_OF, "report_week": WEEK, "note": "Daily production rows are day totals."}


# ------------------------------------------------------------------------------ production
def get_production_summary(plant_id: str) -> dict:
    p = _prod(plant_id)
    wk = _between(p, "prod_date", *WEEK)
    base = _between(p, "prod_date", *BASE)
    n_base_weeks = base.prod_date.nunique() / 5

    def by_line(df, weeks=1.0):
        g = df.groupby("line_id")[["planned_cases", "actual_cases", "scrap_units", "downtime_min"]].sum() / weeks
        g["attainment_pct"] = (g.actual_cases / g.planned_cases * 100).round(1)
        return g

    w, b = by_line(wk), by_line(base, n_base_weeks)
    lines = []
    for line in w.index:
        lines.append({"line_id": line,
                      "planned_cases": int(w.loc[line, "planned_cases"]),
                      "actual_cases": int(w.loc[line, "actual_cases"]),
                      "attainment_pct": float(w.loc[line, "attainment_pct"]),
                      "baseline_attainment_pct": float(b.loc[line, "attainment_pct"]),
                      "scrap_units": int(w.loc[line, "scrap_units"]),
                      "baseline_scrap_units": int(round(b.loc[line, "scrap_units"])),
                      "downtime_hours": round(float(w.loc[line, "downtime_min"]) / 60, 1),
                      "baseline_downtime_hours": round(float(b.loc[line, "downtime_min"]) / 60, 1)})
    tot_p, tot_a = int(w.planned_cases.sum()), int(w.actual_cases.sum())
    return {
        "plant_id": plant_id, "week": WEEK, "baseline_weeks": BASE,
        "plant": {"planned_cases": tot_p, "actual_cases": tot_a,
                  "attainment_pct": round(tot_a / tot_p * 100, 1),
                  "baseline_attainment_pct": round(float(b.actual_cases.sum() / b.planned_cases.sum() * 100), 1),
                  "shortfall_cases": tot_p - tot_a},
        "lines": lines,
        "sources": [f"production_daily.csv: {plant_id} {WEEK[0]} to {WEEK[1]}",
                    f"production_daily.csv: {plant_id} {BASE[0]} to {BASE[1]} (baseline, per-week average)"],
    }


def get_line_daily(line_id: str) -> dict:
    p = fetch("production_daily", line_id=_safe_id(line_id, "line_id"))
    wk = _between(p, "prod_date", *WEEK)
    return {"line_id": line_id,
            "days": _records(wk[["prod_date", "planned_cases", "actual_cases", "scrap_units",
                                 "downtime_min"]]),
            "sources": [f"production_daily.csv: {line_id} {WEEK[0]} to {WEEK[1]}"]}


def get_downtime_breakdown(plant_id: str) -> dict:
    lines = fetch("lines", plant_id=_safe_id(plant_id, "plant_id")).line_id.tolist()
    dt = fetch("downtime_events")
    dt = dt[dt.line_id.isin(lines)]
    wk = _between(dt, "start_ts", *WEEK)
    base = _between(dt, "start_ts", *BASE)
    n_base = base.start_ts.str[:10].nunique() / 5
    cat = wk.groupby("category").minutes.sum()
    bcat = base.groupby("category").minutes.sum() / n_base
    by_cat = [{"category": c, "hours": round(float(cat.get(c, 0)) / 60, 1),
               "baseline_hours": round(float(bcat.get(c, 0)) / 60, 1)} for c in sorted(set(cat.index) | set(bcat.index))]
    top = wk.sort_values("minutes", ascending=False).head(6)
    return {"plant_id": plant_id, "week": WEEK, "by_category": by_cat,
            "by_line_hours": {k: round(v / 60, 1) for k, v in wk.groupby("line_id").minutes.sum().items()},
            "top_events": _records(top[["event_id", "line_id", "start_ts", "minutes", "category",
                                        "reason", "notes"]]),
            "sources": [f"downtime_events.csv: {plant_id} lines {WEEK[0]} to {WEEK[1]}",
                        "downtime_events.csv baseline weeks"]}


# ------------------------------------------------------------------------------ money
def _unit_costs() -> dict:
    mats = fetch("materials", format_code="PET350-24")
    per_case = float((mats.unit_cost * mats.qty_per_case).sum())
    return {"materials_per_case": round(per_case, 4),
            "materials_per_bottle": round(per_case / 24, 4)}


def cost_of_the_week(line_id: str) -> dict:
    """What the capper problem cost on one line this week, by component."""
    _safe_id(line_id, "line_id")
    prod = fetch("production_daily", line_id=line_id)
    wk, base = _between(prod, "prod_date", *WEEK), _between(prod, "prod_date", *BASE)
    n_base = base.prod_date.nunique() / 5
    job = fetch("jobs", line_id=line_id).query("status == 'In production'").iloc[0]
    line = fetch("lines", line_id=line_id).iloc[0]
    uc = _unit_costs()
    contribution = float(job.quoted_price_per_case) - uc["materials_per_case"] - S.QA_COST_PER_CASE

    base_att = base.actual_cases.sum() / base.planned_cases.sum()
    expected = wk.planned_cases.sum() * base_att
    lost_cases = int(round(expected - wk.actual_cases.sum()))
    extra_scrap = int(wk.scrap_units.sum() - base.scrap_units.sum() / n_base)

    held = next(a for a in S.ACTION_REGISTER if a[1] == "NCR-2026-019")
    pallets = 342
    audit_bottles = pallets * S.AUDIT_BOTTLES_PER_PALLET
    rework_cases = 24 * S.CASES_PER_PALLET
    kit = fetch("supplier_parts", item_id="BRG-KIT-TW18").query("part_type == 'OEM'").list_price.iloc[0]
    insert = fetch("supplier_parts", item_id="CHK-TW18-INS").list_price.iloc[0]

    cash = {
        "extra_scrap_materials": round(extra_scrap * uc["materials_per_bottle"]),
        "held_product_audit": round(audit_bottles * uc["materials_per_bottle"]
                                    + audit_bottles / C["qa_audit_bottles_per_hour"] * C["qa_rate_hr"]),
        "rework": round(rework_cases * C["rework_per_case"]),
        "repair_parts": round(float(kit) + 2 * float(insert)),
        "repair_labor_overtime": round(C["technicians_on_repair"] * C["repair_labor_hours"]
                                       * C["technician_rate_hr"] * C["overtime_multiplier"]),
        "spare_transfer_freight": 850,
    }
    cash_total = int(sum(cash.values()))
    capacity_value = int(round(lost_cases * contribution))
    shift_cost = round(S.SATURDAY_SHIFT_HOURS * (int(line.crew) * float(line.labor_rate_hr)
                                                 * C["overtime_multiplier"] + float(line.overhead_rate_hr)))
    return {
        "line_id": line_id, "week": WEEK,
        "cash_costs_usd": cash, "cash_total_usd": cash_total,
        "lost_capacity": {"cases": lost_cases, "value_usd": capacity_value,
                          "note": "Contribution margin on the lost cases. A real loss only if the "
                                  "capacity is needed before the job ends; see check_job_recovery."},
        "total_usd": cash_total + capacity_value,
        "not_expensed": {"spare_gearbox_po_usd": 17750,
                         "note": "PO-26-04512 restores spare stock (inventory, not a cost of the week)."},
        "drivers": {"lost_cases_vs_normal_week": lost_cases,
                    "baseline_attainment_pct": round(float(base_att) * 100, 1),
                    "contribution_per_case": round(contribution, 4),
                    "job_price_per_case": float(job.quoted_price_per_case),
                    "materials_per_case": uc["materials_per_case"],
                    "extra_scrap_units": extra_scrap, "audit_bottles": audit_bottles,
                    "rework_cases": rework_cases, "held_status": held[4]},
        "saturday_shift_cost_usd": shift_cost,
        "method": "Lost cases = planned x baseline attainment - actual. Contribution = job price - "
                  "materials - QA. Scrap and audit bottles at material cost per bottle. Labor at "
                  "finance standard rates with 1.5x overtime.",
        "sources": [f"production_daily.csv: {line_id}", f"jobs.csv: {job.job_id}",
                    "materials.csv: PET350-24", "supplier_parts.csv", "action_register.csv",
                    "lines.csv", "Finance cost standards (COSTS)"],
    }


# ------------------------------------------------------------------------------ actions and risks
def get_action_register(plant_id: str) -> dict:
    a = fetch("action_register", plant_id=_safe_id(plant_id, "plant_id"))
    a = a[a.updated_at <= AS_OF]
    return {"actions": _records(a.drop(columns=["plant_id"])),
            "open_count": int((~a.status.str.startswith(("Done", "Closed", "Signed", "Received"))).sum()),
            "sources": [f"action_register.csv: {plant_id}"]}


def check_job_recovery(line_id: str) -> dict:
    """Can the running job still finish on time without Saturday overtime?"""
    _safe_id(line_id, "line_id")
    job = fetch("jobs", line_id=line_id).query("status == 'In production'").iloc[0]
    prod = fetch("production_daily", line_id=line_id)
    made = int(prod[(prod.job_id == job.job_id) & (prod.prod_date <= WEEK[1])].actual_cases.sum())
    remaining = int(job.cases) - made
    days = np.busday_count("2026-05-18", (datetime.strptime(job.end_date, "%Y-%m-%d")
                                          + timedelta(days=1)).strftime("%Y-%m-%d"))
    per_day = int(prod.planned_cases.iloc[0])
    capacity = int(days * per_day)
    base = _between(prod, "prod_date", *BASE)
    base_att = base.actual_cases.sum() / base.planned_cases.sum()
    needed = remaining / capacity
    shift_cases = S.SATURDAY_SHIFT_HOURS * S.LINE3_CASES_PER_HOUR
    return {
        "job_id": job.job_id, "customer_id": job.customer_id, "due": job.end_date,
        "cases_total": int(job.cases), "made_through_friday": made, "remaining": remaining,
        "production_days_left": int(days), "planned_capacity_left": capacity,
        "attainment_needed_pct": round(float(needed) * 100, 1),
        "baseline_attainment_pct": round(float(base_att) * 100, 1),
        "on_track_without_overtime": bool(needed <= base_att),
        "slack_cases_at_baseline": int(capacity * base_att - remaining),
        "one_saturday_shift_adds_cases": shift_cases,
        "sources": [f"jobs.csv: {job.job_id}", f"production_daily.csv: {line_id}"],
    }


def get_order_risks() -> dict:
    """Forward risks for the Lucky Basket launch on Line 3."""
    cap = quoting.check_line_capacity("PEN-L3", "PET350-24", S.RFQ["cases"], *S.RFQ["ship_window"],
                                      3.5, 0.67)
    acts = {a[0]: a for a in S.ACTION_REGISTER}
    return {
        "lucky_basket": {
            "quote": "Q-LBM-RFQ-2026-031", "quote_status": acts["ACT-0511-01"][4],
            "customer_reply_due": acts["ACT-0511-01"][5],
            "production_starts": S.LUCKY_BASKET_PROD_START,
            "august_shortfall_hours_on_line3": cap["shortfall_hrs"],
            "overflow_line": cap["alternate_lines"][0]["line_id"] if cap["alternate_lines"] else None},
        "equipment": {
            "line3_capper": "Rebuilt in place 15 May; standby gearbox in Penang since 19:10 Fri",
            "regional_spare_restored_by": acts["ACT-0515-02"][5],
            "capa_corrective_due": acts["ACT-0514-02"][5]},
        "sources": ["quoting.check_line_capacity (line_schedule.csv)", "action_register.csv",
                    f"RFQ {S.RFQ['rfq_id']}"],
    }


# ------------------------------------------------------------------------------ report state
def _dir() -> Path:
    d = SETTINGS.out_dir / "ep4"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _path() -> Path:
    return _dir() / "weekly_report_PEN_2026-W20.json"


def load_report() -> dict | None:
    return json.loads(_path().read_text(encoding="utf-8")) if _path().exists() else None


def kpi_frame(log: bool = False) -> pd.DataFrame:
    """KPI table for the dashboard and the Amazon Quick dataset export."""
    p = _prod("PEN", log)
    wk = _between(p, "prod_date", *WEEK)
    g = wk.groupby(["prod_date", "line_id"])[["planned_cases", "actual_cases", "scrap_units", "downtime_min"]].sum().reset_index()
    g["attainment_pct"] = (g.actual_cases / g.planned_cases * 100).round(1)
    return g


def save_weekly_report(headline: str, exec_summary: str, what_happened: list[str],
                       actions_summary: list[str], risks: list[str], asks: list[str],
                       evidence: list[str]) -> dict:
    if len(exec_summary.split()) > 220:
        raise ValueError("exec_summary must be 220 words or fewer")
    report = {
        "report_id": "WR-PEN-2026-W20", "plant_id": "PEN", "week": WEEK, "as_of": AS_OF,
        "status": "DRAFT", "prepared_by": "Claude on Amazon Bedrock (Cloud Nine reporting assistant)",
        "owner": f"{S.PEOPLE['plant_manager']}, Plant Manager, Penang",
        "to": "VP Operations, Asia",
        "headline": headline, "exec_summary": exec_summary,
        "kpis": get_production_summary("PEN")["plant"],
        "line3": next(l for l in get_production_summary("PEN")["lines"] if l["line_id"] == "PEN-L3"),
        "cost": cost_of_the_week("PEN-L3"), "job_recovery": check_job_recovery("PEN-L3"),
        "what_happened": what_happened, "actions_summary": actions_summary, "risks": risks,
        "asks": asks, "evidence": evidence,
        "history": [{"at": datetime.now().isoformat(timespec="seconds"), "event": "Draft created by assistant"}],
    }
    _path().write_text(json.dumps(report, indent=2), encoding="utf-8")
    kpi_frame().to_csv(_dir() / "quick_dataset_weekly_kpis.csv", index=False)
    return {"saved": True, "report_id": report["report_id"], "status": "DRAFT",
            "cash_cost_usd": report["cost"]["cash_total_usd"],
            "note": "Draft saved. The plant manager edits and sends it."}


def send_report(sender: str, headline: str, exec_summary: str, asks: list[str],
                overtime_decision: str) -> dict:
    """UI only: the plant manager edits and sends. Not exposed to the agent."""
    r = load_report()
    if not r:
        raise FileNotFoundError("No report draft")
    at = datetime.now().isoformat(timespec="seconds")
    r.update(status="SENT", sent_by=sender, sent_at=at, headline=headline,
             exec_summary=exec_summary, asks=asks, overtime_decision=overtime_decision)
    r["history"].append({"at": at, "event": f"Sent to {r['to']} by {sender}. Overtime: {overtime_decision}"})
    _path().write_text(json.dumps(r, indent=2), encoding="utf-8")
    md = report_markdown(r)
    p = _path().with_suffix(".md")
    p.write_text(md, encoding="utf-8")
    try:
        from generator.pdf import md_to_pdf
        md_to_pdf(md, p.with_suffix(".pdf"),
                  header="CLOUD NINE FIZZ WORKS  |  PENANG WEEKLY REPORT  |  FICTIONAL DEMO")
    except Exception:
        pass
    return r


def report_markdown(r: dict) -> str:
    k, l3, c, j = r["kpis"], r["line3"], r["cost"], r["job_recovery"]
    rows = "\n".join(f"| {name.replace('_', ' ').capitalize()} | {v:,} |" for name, v in c["cash_costs_usd"].items())
    b = lambda xs: "\n".join(f"- {x}" for x in xs) or "- None"  # noqa: E731
    return f"""# Penang weekly report: {r['week'][0]} to {r['week'][1]}

**To:** {r['to']}  **From:** {r.get('sent_by', r['owner'])}  **Sent:** {r.get('sent_at', '')[:16]}

## {r['headline']}

{r['exec_summary']}

## Key numbers
| Measure | This week | Normal week |
|---|---|---|
| Plant attainment | {k['attainment_pct']}% | {k['baseline_attainment_pct']}% |
| Line 3 attainment | {l3['attainment_pct']}% | {l3['baseline_attainment_pct']}% |
| Line 3 downtime | {l3['downtime_hours']} h | {l3['baseline_downtime_hours']} h |
| Line 3 scrap (bottles) | {l3['scrap_units']:,} | {l3['baseline_scrap_units']:,} |

## What the capper problem cost (USD)
| Component | USD |
|---|---|
{rows}
| **Cash cost** | **{c['cash_total_usd']:,}** |
| Lost capacity ({c['lost_capacity']['cases']:,} cases at contribution margin) | {c['lost_capacity']['value_usd']:,} |
| **Total including lost capacity** | **{c['total_usd']:,}** |

Spare gearbox PO-26-04512 (USD 17,750) restores inventory and is not counted as a cost.

## Running job {j['job_id']}
{j['remaining']:,} cases left by {j['due']}: needs {j['attainment_needed_pct']}% attainment versus
{j['baseline_attainment_pct']}% normal. Overtime decision: {r.get('overtime_decision', 'pending')}.

## What happened
{b(r['what_happened'])}

## Actions
{b(r['actions_summary'])}

## Risks
{b(r['risks'])}

## Decisions needed
{b(r['asks'])}
"""
