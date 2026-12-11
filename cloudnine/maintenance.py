"""Episode 3 business logic: diagnose the breakdown, plan the repair, source the spare.

Act 1 runs at scenario.EP3_AS_OF (Thursday 14:35, line down). Act 2 (bids) runs at
EP3_BIDS_AT (Friday 10:00), and bids exist only after the buyer sends the RFQ.
Plain, deterministic functions; each result carries `sources`.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from cloudnine import quality
from cloudnine.config import SETTINGS
from cloudnine.data_access import fetch
from generator import scenario as S

AS_OF = S.EP3_AS_OF
FMT = "%Y-%m-%d %H:%M"
ASSET = S.CAPPER["asset_id"]
GEARBOX = S.CAPPER["gearbox_part"]
_ID = re.compile(r"^[A-Za-z0-9\-]+$")


def _safe_id(v: str, what: str) -> str:
    if not _ID.match(v or ""):
        raise ValueError(f"Invalid {what}: {v!r}")
    return v


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


def _t(s: str) -> datetime:
    return datetime.strptime(s, FMT)


def _fmt(t: datetime) -> str:
    return t.strftime(FMT)


def now() -> dict:
    return {"now": AS_OF, "note": "Line 3 is down. Data after this time is not available yet."}


# ------------------------------------------------------------------------------ diagnosis
def get_downtime_status(line_id: str) -> dict:
    _safe_id(line_id, "line_id")
    dt = fetch("downtime_events", line_id=line_id)
    cur = dt[(dt.start_ts <= AS_OF) & (dt.end_ts > AS_OF)]
    if cur.empty:
        return {"line_id": line_id, "down": False}
    ev = cur.iloc[0]
    mins = int((_t(AS_OF) - _t(ev.start_ts)).total_seconds() // 60)
    jobs = fetch("jobs", line_id=line_id)
    job = jobs[jobs.status == "In production"]
    return {
        "line_id": line_id, "down": True, "event_id": ev.event_id, "stopped_at": ev.start_ts,
        "minutes_down_so_far": mins, "category": ev.category, "reason": ev.reason,
        "planned_rate_cases_per_hour": S.LINE3_CASES_PER_HOUR,
        "cases_lost_so_far": int(round(mins / 60 * S.LINE3_CASES_PER_HOUR)),
        "running_job": _records(job[["job_id", "customer_id", "product_type", "cases",
                                     "end_date"]])[0] if len(job) else None,
        "sources": [f"downtime_events.csv: {ev.event_id}", f"jobs.csv: {line_id} in production",
                    "production_daily.csv planned rate"],
    }


def get_work_order(wo_id: str) -> dict:
    log = fetch("maintenance_log", record_id=_safe_id(wo_id, "wo_id"))
    log = log[log.record_ts < AS_OF]
    if log.empty:
        return {"found": False}
    return {"found": True, "work_order": _records(log)[0],
            "sources": [f"maintenance_log.csv: {wo_id}"]}


def get_maintenance_records(asset_id: str, since: str = "2024-01-01") -> dict:
    return quality.get_maintenance_records(asset_id, since, as_of=AS_OF)


def get_sensor_timeline(asset_id: str, hours_before: int = 72) -> dict:
    """Daily condition plus the key moments leading up to the trip."""
    hours_before = max(6, min(int(hours_before), 120))
    start = _fmt(_t(AS_OF) - timedelta(hours=hours_before))
    cond = quality.get_asset_condition(asset_id, since=start, as_of=AS_OF)
    df = fetch("telemetry_capper_1min", asset_id=_safe_id(asset_id, "asset_id"))
    df = df[(df.ts >= start) & (df.ts < AS_OF)].reset_index(drop=True)
    lim = S.CAPPER_LIMITS
    roll = df.gearbox_vib_rms_mm_s.rolling(30).mean()

    def first(mask):
        idx = mask[mask].index
        return df.ts[idx[0]] if len(idx) else None

    last = df.iloc[-1]
    last30 = df.tail(30)
    events = [
        {"event": "Vibration sustained above normal (2.8 mm/s)", "at": first(roll > lim["vib_normal_max"])},
        {"event": "Vibration sustained above alert (4.5 mm/s)", "at": first(roll > lim["vib_alert"])},
        {"event": "Vibration sustained above alarm (7.1 mm/s)", "at": first(roll > lim["vib_alarm"])},
        {"event": "Gearbox temperature above normal (60 C)", "at": first(df.gearbox_temp_c > lim["temp_normal_max"])},
        {"event": "Last reading before drive trip", "at": last.ts},
    ]
    return {
        "asset_id": asset_id, "window": [start, AS_OF], "daily": cond["daily"],
        "baseline_vib_mm_s": cond["baseline_vib_mm_s"],
        "last_30_min_before_trip": {
            "vib_rms_mm_s": round(float(last30.gearbox_vib_rms_mm_s.mean()), 2),
            "vib_peak_mm_s": round(float(last30.gearbox_vib_rms_mm_s.max()), 2),
            "temp_c": round(float(last30.gearbox_temp_c.mean()), 1),
            "bearing_defect_band_g": round(float(last30.bearing_defect_band_g.mean()), 2),
            "drive_current_a": round(float(last30.drive_current_a.mean()), 2)},
        "key_moments": [e for e in events if e["at"]],
        "limits": lim,
        "note": "No readings after the drive trip.",
        "sources": [f"telemetry_capper_1min.csv: {asset_id} {start} to {AS_OF}",
                    "TWM-TW18-SM section 3 (limits)"],
    }


def list_photos(asset_id: str) -> dict:
    df = fetch("inspection_photos", asset_id=_safe_id(asset_id, "asset_id"))
    df = df[df.taken_at < AS_OF]
    return {"photos": _records(df.drop(columns=["file"])),
            "sources": [f"inspection_photos.csv: {asset_id}"]}


# ------------------------------------------------------------------------------ repair and parts
def check_parts(item_ids: list[str]) -> dict:
    out = []
    for item in item_ids:
        inv = fetch("inventory", item_id=_safe_id(item, "item_id"))
        rows = []
        for r in inv.itertuples():
            free = int(r.on_hand - r.allocated)
            tr = S.TRANSFERS.get(r.plant_id)
            rows.append({"plant_id": r.plant_id, "on_hand": int(r.on_hand), "free": free,
                         "location": r.location,
                         "transfer_to_PEN": None if r.plant_id == "PEN" or not tr else
                         {**tr, "arrives_if_sent_now": _fmt(_t(AS_OF) + timedelta(hours=tr["hours"]))}})
        out.append({"item_id": item, "description": inv.description.iloc[0] if len(inv) else "",
                    "by_plant": rows, "regional_free_total": sum(x["free"] for x in rows)})
    return {"as_of": AS_OF, "items": out,
            "sources": [f"inventory.csv: {', '.join(item_ids)}", "LOG-SOP-007 transfer times"]}


def get_repair_options(asset_id: str) -> dict:
    """Restart ETAs from now for each repair path, using manual times and stock on hand."""
    _safe_id(asset_id, "asset_id")
    R = S.REPAIR
    now_ = _t(AS_OF)
    kit_pen = int(fetch("inventory", item_id="BRG-KIT-TW18").query("plant_id == 'PEN'").on_hand.sum())
    inserts_pen = int(fetch("inventory", item_id="CHK-TW18-INS").query("plant_id == 'PEN'").on_hand.sum())
    a_hours = R["cooldown_h"] + R["bearing_rebuild_h"] + R["align_test_h"] + R["chuck_inserts_h"]
    tr = S.TRANSFERS["CHB"]
    b_hours = tr["hours"] + R["gearbox_swap_h"] + R["align_test_h"] + R["chuck_inserts_h"]
    best_new = fetch("supplier_parts", item_id=GEARBOX).query("supplier_id == 'SUP-GEARGARDEN'")
    c_days = int(best_new.lead_time_days.iloc[0])
    options = [
        {"option": "A", "name": "Rebuild the gearbox in place with bearing kit BRG-KIT-TW18 (Penang stock)",
         "feasible": kit_pen > 0, "hours_to_restart": a_hours,
         "restart_eta": _fmt(now_ + timedelta(hours=a_hours)),
         "parts": {"BRG-KIT-TW18 at PEN": kit_pen, "CHK-TW18-INS at PEN": inserts_pen},
         "condition": "Only if gear teeth are undamaged (drain plug shows bearing debris, no large chips)",
         "risk": "Rebuilt unit has no standby behind it until a spare gearbox reaches Penang"},
        {"option": "B", "name": "Swap in the spare gearbox from Chonburi (transfer by truck)",
         "feasible": True, "hours_to_restart": b_hours,
         "restart_eta": _fmt(now_ + timedelta(hours=b_hours)),
         "parts": {"GBX-TW18-02 at CHB": 1}, "condition": "Truck and customs as LOG-SOP-007",
         "risk": "Leaves the region with no spare gearbox"},
        {"option": "C", "name": "Wait for a new gearbox from the fastest approved supplier",
         "feasible": True, "hours_to_restart": c_days * 24 + R["gearbox_swap_h"] + R["align_test_h"],
         "restart_eta": _fmt(now_ + timedelta(days=c_days, hours=R["gearbox_swap_h"] + R["align_test_h"])),
         "parts": {"GBX-TW18-02": "new, Gear Garden Parts catalog lead time"},
         "condition": "Catalog lead time, not yet quoted", "risk": "Longest outage"},
    ]
    for o in options:
        o["cases_lost_at_planned_rate"] = int(round(
            (o["hours_to_restart"] + (now_ - _t(S.FAILURE_TIME)).total_seconds() / 3600)
            * S.LINE3_CASES_PER_HOUR))
    return {"as_of": AS_OF, "options": options,
            "method": "Hours from now: TW-18 manual section 8 times, LOG-SOP-007 transfer time, "
                      "catalog lead time. Lost cases count from the 14:20 trip at the planned rate.",
            "sources": ["TWM-TW18-SM section 8", "LOG-SOP-007", "inventory.csv",
                        "supplier_parts.csv: GBX-TW18-02"]}


def get_order_impact(line_id: str, restart_eta: str) -> dict:
    _safe_id(line_id, "line_id")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", restart_eta):
        raise ValueError("restart_eta must be YYYY-MM-DD HH:MM")
    lost_h = (_t(restart_eta) - _t(S.FAILURE_TIME)).total_seconds() / 3600
    lost = int(round(lost_h * S.LINE3_CASES_PER_HOUR))
    jobs = fetch("jobs", line_id=line_id)
    job = jobs[jobs.status == "In production"].iloc[0]
    prod = fetch("production_daily", line_id=line_id)
    made = int(prod[(prod.job_id == job.job_id) & (prod.prod_date < AS_OF[:10])].actual_cases.sum())
    shift_cases = S.SATURDAY_SHIFT_HOURS * S.LINE3_CASES_PER_HOUR
    lead = fetch("supplier_parts", item_id=GEARBOX).merge(
        fetch("suppliers")[["supplier_id", "status"]], on="supplier_id")
    approved = lead[lead.status == "Approved"].sort_values("lead_time_days")
    return {
        "line_id": line_id, "restart_eta": restart_eta, "hours_down": round(lost_h, 1),
        "cases_lost": lost,
        "running_job": {"job_id": job.job_id, "customer_id": job.customer_id,
                        "cases": int(job.cases), "made_before_today": made,
                        "remaining": int(job.cases - made), "due": job.end_date},
        "recovery": {"saturday_shift_cases": shift_cases,
                     "saturday_shifts_to_recover": int(-(-lost // shift_cases))},
        "lucky_basket_order": {
            "rfq": S.RFQ["rfq_id"], "production_starts": S.LUCKY_BASKET_PROD_START,
            "line": line_id,
            "risk_without_spare": "If the gearbox fails again with no spare in the region, the "
                                  f"fastest approved new gearbox takes {int(approved.lead_time_days.iloc[0])} "
                                  f"days and the OEM {int(approved.lead_time_days.iloc[-1])} days."},
        "sources": [f"jobs.csv: {job.job_id}", f"production_daily.csv: {line_id}",
                    f"RFQ {S.RFQ['rfq_id']}", "supplier_parts.csv: GBX-TW18-02", "suppliers.csv"],
    }


def get_supplier_options(item_id: str) -> dict:
    """Catalog prices and supplier status, used to decide who gets the RFQ."""
    sp = fetch("supplier_parts", item_id=_safe_id(item_id, "item_id"))
    sup = fetch("suppliers")
    df = sp.merge(sup, on="supplier_id", how="left")
    df["rfq_allowed"] = df.status.isin(["Approved", "Conditional"])
    return {"item_id": item_id,
            "suppliers": _records(df[["supplier_id", "name", "location", "status", "part_type",
                                      "list_price", "lead_time_days", "otd_pct_12m",
                                      "quality_ppm_12m", "rfq_allowed"]]),
            "policy": "PUR-POL-003: no RFQs to Not qualified suppliers; Conditional needs Quality sign-off.",
            "sources": [f"supplier_parts.csv: {item_id}", "suppliers.csv", "PUR-POL-003 section 2"]}


# ------------------------------------------------------------------------------ plan state
def _plan_path() -> Path:
    d = SETTINGS.out_dir / "ep3"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{S.BREAKDOWN_WO}_plan.json"


def load_plan() -> dict | None:
    p = _plan_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _save(plan: dict) -> None:
    _plan_path().write_text(json.dumps(plan, indent=2), encoding="utf-8")


def _stamp(plan: dict, event: str) -> None:
    plan["history"].append({"at": datetime.now().isoformat(timespec="seconds"), "event": event})


def save_breakdown_plan(diagnosis_summary: str, ranked_causes: list[dict],
                        recommended_option: str, technician_checks: list[str],
                        rfq_supplier_ids: list[str], rfq_email: str, risk_notes: list[str],
                        evidence: list[str]) -> dict:
    for c in ranked_causes:
        if not {"cause", "likelihood", "evidence"} <= set(c):
            raise ValueError("Each ranked cause needs cause, likelihood and evidence")
    opts = {o["option"]: o for o in get_repair_options(ASSET)["options"]}
    if recommended_option not in opts:
        raise ValueError(f"recommended_option must be one of {sorted(opts)}")
    sup = fetch("suppliers").set_index("supplier_id")
    excluded, rfq_to = [], []
    for s in rfq_supplier_ids:
        if s not in sup.index:
            raise ValueError(f"Unknown supplier {s}")
        if sup.loc[s, "status"] == "Not qualified":
            excluded.append({"supplier_id": s, "reason": "Not qualified (PUR-POL-003 section 2)"})
        else:
            rfq_to.append(s)
    plan = {
        "work_order": S.BREAKDOWN_WO, "asset_id": ASSET, "as_of": AS_OF,
        "prepared_by": "Claude on Amazon Bedrock (Cloud Nine maintenance assistant)",
        "diagnosis_summary": diagnosis_summary, "ranked_causes": ranked_causes,
        "repair_options": list(opts.values()), "recommended_option": recommended_option,
        "technician_checks": technician_checks, "risk_notes": risk_notes, "evidence": evidence,
        "repair": {"status": "PENDING_TECHNICIAN"},
        "transfer": {"from": "CHB", "to": "PEN", "item_id": GEARBOX, "qty": 1,
                     **S.TRANSFERS["CHB"], "status": "PROPOSED"},
        "rfq": {"item_id": GEARBOX, "qty": 1, "suppliers": rfq_to, "excluded": excluded,
                "email": rfq_email, "status": "DRAFT"},
        "purchase": {"status": "NOT_STARTED"},
        "history": [],
    }
    _stamp(plan, "Plan drafted by assistant")
    _save(plan)
    return {"saved": True, "rfq_suppliers": rfq_to, "excluded_from_rfq": excluded,
            "note": "Saved. The technician approves the repair path; the buyer sends the RFQ."}


# Human steps (UI only, never exposed to the agent).
def approve_repair(option: str, technician: str, notes: str) -> dict:
    plan = load_plan()
    opt = next(o for o in plan["repair_options"] if o["option"] == option)
    plan["repair"] = {"status": "APPROVED", "option": option, "name": opt["name"],
                      "restart_eta": opt["restart_eta"], "approved_by": technician, "notes": notes}
    _stamp(plan, f"Repair option {option} approved by {technician}")
    _save(plan)
    return plan


def send_rfq(buyer: str, email: str, approve_transfer: bool) -> dict:
    plan = load_plan()
    plan["rfq"].update(status="SENT", sent_by=buyer, email=email)
    _stamp(plan, f"RFQ sent by {buyer} to {', '.join(plan['rfq']['suppliers'])}")
    if approve_transfer:
        plan["transfer"].update(status="APPROVED", transfer_id="TR-26-0147", approved_by=buyer)
        _stamp(plan, f"Transfer TR-26-0147 CHB to PEN approved by {buyer}")
    _save(plan)
    return plan


def compare_bids(item_id: str, need_by: str) -> dict:
    """Bids received for the RFQ, scored by the PUR-POL-003 rules."""
    plan = load_plan()
    if not plan or plan["rfq"]["status"] != "SENT":
        return {"bids": [], "note": "No bids yet. The RFQ has not been sent."}
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", need_by):
        raise ValueError("need_by must be YYYY-MM-DD")
    bids = fetch("supplier_bids", item_id=_safe_id(item_id, "item_id"))
    bids = bids[bids.supplier_id.isin(plan["rfq"]["suppliers"]) & (bids.received_at <= S.EP3_BIDS_AT)]
    sup = fetch("suppliers").set_index("supplier_id")
    today = _t(S.EP3_BIDS_AT)
    rows = []
    for b in bids.itertuples():
        status = sup.loc[b.supplier_id, "status"]
        arrives = (today + timedelta(days=int(b.lead_time_days))).strftime("%Y-%m-%d")
        delivered = int(b.price_usd + b.expedite_usd + b.freight_usd)
        gates = {"supplier_allowed_for_critical_spare": status == "Approved",
                 "arrives_before_need_date": arrives <= need_by,
                 "warranty_12_months_or_more": int(b.warranty_months) >= 12}
        rows.append({"bid_id": b.bid_id, "supplier_id": b.supplier_id,
                     "supplier": sup.loc[b.supplier_id, "name"], "status": status,
                     "offer": b.offer, "delivered_cost_usd": delivered,
                     "lead_time_days": int(b.lead_time_days), "arrives": arrives,
                     "warranty_months": int(b.warranty_months), "ship_to": b.ship_to_plant,
                     "otd_pct_12m": sup.loc[b.supplier_id, "otd_pct_12m"],
                     **gates, "meets_policy": all(gates.values())})
    ok = sorted([r for r in rows if r["meets_policy"]], key=lambda r: r["delivered_cost_usd"])
    return {"as_of": S.EP3_BIDS_AT, "need_by": need_by, "bids": rows,
            "policy_choice": ok[0]["bid_id"] if ok else None,
            "rule": "PUR-POL-003 section 3: lowest delivered cost among Approved suppliers that "
                    "arrive before the need date with at least 12 months warranty.",
            "sources": ["supplier_bids.csv", "suppliers.csv", "PUR-POL-003 sections 2-3"]}


def save_sourcing_recommendation(bid_id: str, reason: str, optional_second_bid_id: str | None,
                                 optional_reason: str | None) -> dict:
    plan = load_plan()
    if not plan or plan["rfq"]["status"] != "SENT":
        raise ValueError("No bids to recommend from yet")
    bids = fetch("supplier_bids").set_index("bid_id")
    for b in [bid_id] + ([optional_second_bid_id] if optional_second_bid_id else []):
        if b not in bids.index:
            raise ValueError(f"Unknown bid {b}")
    plan["purchase"] = {"status": "PENDING_BUYER", "recommended_bid": bid_id, "reason": reason,
                        "optional_second_bid": optional_second_bid_id,
                        "optional_reason": optional_reason}
    _stamp(plan, f"Assistant recommended {bid_id}")
    _save(plan)
    return {"saved": True, "note": "Recommendation saved. The buyer approves the PO."}


def approve_purchase(buyer: str, bid_id: str) -> dict:
    plan = load_plan()
    b = fetch("supplier_bids", bid_id=_safe_id(bid_id, "bid_id")).iloc[0]
    status = fetch("suppliers", supplier_id=b.supplier_id).status.iloc[0]
    if status == "Not qualified":
        raise ValueError("PUR-POL-003: cannot buy from a Not qualified supplier")
    total = int(b.price_usd + b.expedite_usd + b.freight_usd)
    plan["purchase"].update(status="APPROVED", po_id="PO-26-04512", bid_id=bid_id,
                            supplier_id=b.supplier_id, total_usd=total, approved_by=buyer,
                            ship_to=b.ship_to_plant)
    _stamp(plan, f"PO-26-04512 approved by {buyer}: {b.supplier_id}, USD {total:,}")
    _save(plan)
    return plan


def telemetry_frame() -> pd.DataFrame:
    """For the UI chart: 15-minute vibration, temperature and bearing band up to now."""
    df = fetch("telemetry_capper_1min", _log=False, asset_id=ASSET)
    df = df[(df.ts >= "2026-05-11 00:00") & (df.ts < AS_OF)].copy()
    df["t"] = pd.to_datetime(df.ts).dt.floor("15min")
    g = df.groupby("t").agg(**{"Vibration (mm/s)": ("gearbox_vib_rms_mm_s", "mean"),
                               "Bearing band (g x5)": ("bearing_defect_band_g", "mean")})
    g["Bearing band (g x5)"] *= 5
    g["Alarm 7.1"] = S.CAPPER_LIMITS["vib_alarm"]
    return g
