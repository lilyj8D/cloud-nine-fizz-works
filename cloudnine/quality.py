"""Episode 2 business logic: investigate a failed inspection and draft the NCR/CAPA.

The investigation happens "now" = scenario.EP2_AS_OF (Thursday 09:00). Every tool hides data
after that time, so the assistant cannot see the breakdown that happens later that day.
Plain functions, deterministic, each result carries `sources`.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from cloudnine.config import SETTINGS
from cloudnine.data_access import fetch
from generator import scenario as S

_ID = re.compile(r"^[A-Za-z0-9\-]+$")
FMT = "%Y-%m-%d %H:%M"
AS_OF = S.EP2_AS_OF


def _safe_id(v: str, what: str) -> str:
    if not _ID.match(v or ""):
        raise ValueError(f"Invalid {what}: {v!r}")
    return v


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


def _clamp(end: str | None) -> str:
    return min(end or AS_OF, AS_OF)


def _shift(ts: str) -> str:
    h = int(ts[11:13])
    day = ts[:10]
    if 6 <= h < 14:
        return f"{day} A"
    if 14 <= h < 22:
        return f"{day} B"
    # Shift C belongs to the day it starts (22:00).
    if h < 6:
        day = (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    return f"{day} C"


def _inspection(line_id: str, start: str, end: str) -> pd.DataFrame:
    df = fetch("inspection_capper_hourly", line_id=_safe_id(line_id, "line_id"))
    return df[(df.hour_start >= start) & (df.hour_start < _clamp(end))].copy()


def now() -> dict:
    return {"now": AS_OF, "note": "Investigation time. Data after this is not available yet."}


# ------------------------------------------------------------------------------ inspection
def get_inspection_summary(line_id: str, start: str = "2026-05-11 00:00",
                           end: str | None = None) -> dict:
    df = _inspection(line_id, start, end)
    if df.empty:
        return {"found": False}
    df["day"] = df.hour_start.str[:10]
    df["shift"] = df.hour_start.map(_shift)
    df["pct"] = df.rejected_low_torque / df.inspected * 100

    daily = df.groupby("day")[["inspected", "rejected_low_torque"]].sum()
    daily["reject_pct"] = (daily.rejected_low_torque / daily.inspected * 100).round(2)

    shift = df.groupby("shift")[["inspected", "rejected_low_torque"]].sum()
    shift["reject_pct"] = (shift.rejected_low_torque / shift.inspected * 100).round(2)
    over = shift[shift.reject_pct > 1.0]

    heads = df.groupby("head").agg(inspected=("inspected", "sum"),
                                   rejected=("rejected_low_torque", "sum"),
                                   mean_torque_nm=("mean_removal_torque_nm", "mean"))
    heads["reject_pct"] = (heads.rejected / heads.inspected * 100).round(2)
    heads["mean_torque_nm"] = heads.mean_torque_nm.round(3)

    # SOP-QA-012 3.1: two consecutive flagged hours (>1.0%) on the same head.
    flagged = []
    for h, g in df.sort_values("hour_start").groupby("head"):
        over_h = (g.pct > 1.0).tolist()
        times = g.hour_start.tolist()
        first = next((times[i] for i in range(1, len(over_h)) if over_h[i] and over_h[i - 1]), None)
        if first:
            flagged.append({"head": int(h), "first_two_consecutive_flagged_hours_end": first,
                            "hours_flagged": int(sum(over_h))})
    others = heads.drop(index=[f["head"] for f in flagged], errors="ignore")
    return {
        "line_id": line_id, "period": [start, _clamp(end)],
        "daily_line_reject_pct": daily.reject_pct.to_dict(),
        "shifts_over_1pct_line_reject": over.reject_pct.to_dict(),
        "first_shift_over_1pct": over.index.min() if len(over) else None,
        "flagged_heads": flagged,
        "flagged_head_detail": _records(heads.loc[[f["head"] for f in flagged]].reset_index()),
        "other_heads": {"count": int(len(others)),
                        "reject_pct": round(float(others.rejected.sum() / others.inspected.sum() * 100), 2),
                        "mean_torque_nm": round(float(others.mean_torque_nm.mean()), 3)},
        "spec": {"torque_target_nm": S.TORQUE_TARGET_NM, "torque_spec_nm": S.TORQUE_SPEC_NM,
                 "head_flag_rule": ">1.0% rejects in an hour; two consecutive = stop and inspect",
                 "ncr_rule": "line reject >1.0% for a shift"},
        "sources": [f"inspection_capper_hourly.csv: {line_id} {start} to {_clamp(end)}",
                    "SOP-QA-012 sections 1-3"],
    }


def compare_heads(line_id: str, heads: list[int], start: str = "2026-05-11 00:00",
                  end: str | None = None, bucket_hours: int = 6) -> dict:
    heads = [int(h) for h in heads]
    if not heads or any(h < 1 or h > 18 for h in heads):
        raise ValueError("heads must be between 1 and 18")
    bucket_hours = max(1, min(int(bucket_hours), 24))
    df = _inspection(line_id, start, end)
    df["group"] = df["head"].map(lambda h: f"head {h}" if h in heads else "other heads")
    ts = pd.to_datetime(df.hour_start)
    df["bucket"] = ts.dt.floor(f"{bucket_hours}h").dt.strftime(FMT)
    g = df.groupby(["bucket", "group"]).agg(inspected=("inspected", "sum"),
                                            rejected=("rejected_low_torque", "sum"),
                                            torque=("mean_removal_torque_nm", "mean")).reset_index()
    g["reject_pct"] = (g.rejected / g.inspected * 100).round(2)
    series = {}
    for grp, x in g.groupby("group"):
        series[grp] = [{"bucket_start": r.bucket, "reject_pct": r.reject_pct,
                        "mean_torque_nm": round(r.torque, 3)} for r in x.itertuples()]
    return {"line_id": line_id, "bucket_hours": bucket_hours, "series": series,
            "sources": [f"inspection_capper_hourly.csv: {line_id} heads {heads} vs others"]}


def hourly_head_frame(line_id: str = "PEN-L3") -> pd.DataFrame:
    """For the UI chart (not logged as agent evidence)."""
    df = fetch("inspection_capper_hourly", _log=False, line_id=line_id)
    df = df[df.hour_start < AS_OF].copy()
    df["group"] = df["head"].map(lambda h: f"Head {h}" if h in S.DRIFT_HEADS else "Other 16 heads")
    g = df.groupby(["hour_start", "group"])[["inspected", "rejected_low_torque"]].sum().reset_index()
    g["reject_pct"] = g.rejected_low_torque / g.inspected * 100
    return g.pivot(index="hour_start", columns="group", values="reject_pct")


# ------------------------------------------------------------------------------ context
def get_closure_lots(line_id: str, start: str = "2026-05-08 00:00", end: str | None = None) -> dict:
    df = fetch("closure_lots", line_id=_safe_id(line_id, "line_id"))
    df = df[(df.loaded_at >= start) & (df.loaded_at < _clamp(end))]
    sup = fetch("suppliers")
    df = df.merge(sup[["supplier_id", "name", "quality_ppm_12m"]], on="supplier_id", how="left")
    return {"lots": _records(df),
            "note": "Each lot feeds all 18 capper heads.",
            "sources": [f"closure_lots.csv: {line_id}", "suppliers.csv"]}


def get_maintenance_records(asset_id: str, since: str = "2024-01-01", as_of: str = AS_OF) -> dict:
    log = fetch("maintenance_log", asset_id=_safe_id(asset_id, "asset_id"))
    log = log[(log.record_ts >= since) & (log.record_ts < as_of)]
    # Keep the list short: all non-routine records plus the last 3 routine PMs.
    routine = log[log.description.str.startswith("PM-CAP-500H:")]
    other = log[~log.index.isin(routine.index)]
    keep = pd.concat([other, routine.tail(3)]).sort_values("record_ts")
    dt = fetch("downtime_events", asset_id=asset_id)
    dt = dt[(dt.start_ts < as_of) & (dt.start_ts >= since)].copy()
    # Events still running at `as_of` must not reveal when they end.
    ongoing = dt.end_ts > as_of
    if ongoing.any():
        dt.loc[ongoing, "minutes"] = [
            int((datetime.strptime(as_of, FMT) - datetime.strptime(s, FMT)).total_seconds() // 60)
            for s in dt.loc[ongoing, "start_ts"]]
        dt.loc[ongoing, "notes"] = "Ongoing"
    return {"asset_id": asset_id, "as_of": as_of, "records": _records(keep),
            "routine_pm_count_hidden": int(len(routine) - min(len(routine), 3)),
            "downtime_events": _records(dt[["event_id", "start_ts", "minutes", "category",
                                            "reason", "notes"]]),
            "sources": [f"maintenance_log.csv: {asset_id} since {since}",
                        f"downtime_events.csv: {asset_id}"]}


def vibration_frame(asset_id: str = S.CAPPER["asset_id"]) -> pd.DataFrame:
    """For the UI chart: 15-minute gearbox vibration up to now, with the manual's limits."""
    df = fetch("telemetry_capper_1min", _log=False, asset_id=asset_id)
    df = df[df.ts < AS_OF].copy()
    df["t"] = pd.to_datetime(df.ts).dt.floor("15min")
    out = df.groupby("t").gearbox_vib_rms_mm_s.mean().to_frame("Gearbox vibration (mm/s)")
    out["Alert 4.5"] = S.CAPPER_LIMITS["vib_alert"]
    out["Alarm 7.1"] = S.CAPPER_LIMITS["vib_alarm"]
    return out


def alert_snapshot() -> dict:
    """Numbers for the alert card on the start screen (not logged)."""
    df = fetch("inspection_capper_hourly", _log=False, line_id="PEN-L3")
    today = df[(df.hour_start >= AS_OF[:10]) & (df.hour_start < AS_OF)]
    bad = today[today["head"].isin(S.DRIFT_HEADS)]
    return {"line_pct": round(today.rejected_low_torque.sum() / today.inspected.sum() * 100, 2),
            "heads_pct": round(bad.rejected_low_torque.sum() / bad.inspected.sum() * 100, 1)}


def list_inspection_photos(line_id: str) -> dict:
    df = fetch("inspection_photos", line_id=_safe_id(line_id, "line_id"))
    df = df[(df.taken_at < AS_OF) & (df.category == "quality")]
    return {"photos": _records(df.drop(columns=["file"])),
            "sources": [f"inspection_photos.csv: {line_id}"]}


def photo_bytes(photo_id: str) -> tuple[bytes, dict]:
    df = fetch("inspection_photos", photo_id=_safe_id(photo_id, "photo_id"))
    if df.empty:
        raise FileNotFoundError(f"No photo {photo_id}")
    meta = _records(df)[0]
    path = (SETTINGS.data_dir / meta["file"]).resolve()
    if SETTINGS.data_dir.resolve() not in path.parents:
        raise ValueError("Photo path outside data folder")
    return path.read_bytes(), meta


def get_asset_condition(asset_id: str, since: str = "2026-05-11 00:00", as_of: str = AS_OF) -> dict:
    df = fetch("telemetry_capper_1min", asset_id=_safe_id(asset_id, "asset_id"))
    df = df[(df.ts >= since) & (df.ts < as_of)].copy()
    if df.empty:
        return {"found": False}
    df["day"] = df.ts.str[:10]
    daily = df.groupby("day").agg(vib_mean=("gearbox_vib_rms_mm_s", "mean"),
                                  vib_max=("gearbox_vib_rms_mm_s", "max"),
                                  temp_max=("gearbox_temp_c", "max"),
                                  bearing_band_mean=("bearing_defect_band_g", "mean")).round(2)
    last = df.tail(60)
    lim = S.CAPPER_LIMITS
    base = df[df.ts < "2026-05-12 00:00"].gearbox_vib_rms_mm_s.mean()
    latest_vib = round(float(last.gearbox_vib_rms_mm_s.mean()), 2)
    above_alert = df[df.gearbox_vib_rms_mm_s.rolling(30).mean() > lim["vib_alert"]]
    return {
        "asset_id": asset_id, "as_of": as_of,
        "daily": _records(daily.reset_index()),
        "last_hour": {"vib_rms_mm_s": latest_vib,
                      "temp_c": round(float(last.gearbox_temp_c.mean()), 1),
                      "bearing_defect_band_g": round(float(last.bearing_defect_band_g.mean()), 2),
                      "drive_current_a": round(float(last.drive_current_a.mean()), 2)},
        "baseline_vib_mm_s": round(float(base), 2),
        "vib_change_vs_baseline_pct": round((latest_vib / base - 1) * 100, 0),
        "first_sustained_above_alert": above_alert.ts.iloc[0] if len(above_alert) else None,
        "limits": lim,
        "status": ("ALARM" if latest_vib >= lim["vib_alarm"] else
                   "ALERT" if latest_vib >= lim["vib_alert"] else "NORMAL"),
        "sources": [f"telemetry_capper_1min.csv: {asset_id} {since} to {as_of}",
                    "TWM-TW18-SM section 3 (limits)"],
    }


def estimate_suspect_product(line_id: str, heads: list[int], since: str = "2026-05-11 00:00") -> dict:
    """SOP-QA-012 section 4: hold product from hours where any listed head ran below 1.8 N-m."""
    heads = [int(h) for h in heads]
    df = _inspection(line_id, since, None)
    sel = df[df["head"].isin(heads)]
    marginal = sel[sel.mean_removal_torque_nm < S.TORQUE_MARGINAL_NM]
    hours = sorted(marginal.hour_start.unique())
    if not hours:
        return {"suspect_hours": 0, "note": "No hours below the marginal threshold."}
    prod = fetch("production_daily", line_id=line_id).set_index("prod_date")
    cases = 0.0
    for h in hours:
        day = h[:10]
        if day in prod.index:
            cases += float(prod.loc[day, "actual_cases"]) / 24
    cases = int(round(cases))
    pallets = int(-(-cases // S.CASES_PER_PALLET))
    removed = int(sel[sel.hour_start.isin(hours)].rejected_low_torque.sum())
    return {
        "line_id": line_id, "heads": heads, "threshold_nm": S.TORQUE_MARGINAL_NM,
        "suspect_window": [hours[0], (datetime.strptime(hours[-1], FMT) + timedelta(hours=1)).strftime(FMT)],
        "suspect_hours": len(hours),
        "cases_to_hold": cases, "pallets_to_hold": pallets,
        "audit_bottles": pallets * S.AUDIT_BOTTLES_PER_PALLET,
        "rejects_already_removed_inline": removed,
        "method": "Cases prorated from daily production for each hour where a listed head's mean "
                  f"torque was below {S.TORQUE_MARGINAL_NM} N-m; {S.CASES_PER_PALLET} cases per pallet; "
                  f"{S.AUDIT_BOTTLES_PER_PALLET} bottles audited per pallet.",
        "sources": [f"inspection_capper_hourly.csv: {line_id} heads {heads}",
                    f"production_daily.csv: {line_id}", "SOP-QA-012 section 4"],
    }


# ------------------------------------------------------------------------------ CAPA drafts
def _draft_path() -> Path:
    d = SETTINGS.out_dir / "capa"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{S.NEW_CAPA_ID}.json"


def save_capa_draft(title: str, problem_statement: str, containment: list[str],
                    ranked_causes: list[dict], root_cause_summary: str,
                    corrective_actions: list[dict], preventive_actions: list[dict],
                    maintenance_alert: str, similar_cases: list[str], evidence: list[str],
                    heads: list[int]) -> dict:
    for c in ranked_causes:
        if not {"cause", "likelihood", "evidence"} <= set(c):
            raise ValueError("Each ranked cause needs cause, likelihood and evidence")
    for a in corrective_actions + preventive_actions:
        if "action" not in a:
            raise ValueError("Each action needs an 'action' field")
    suspect = estimate_suspect_product("PEN-L3", heads)
    summary = get_inspection_summary("PEN-L3")
    now_ = datetime.now().isoformat(timespec="seconds")
    draft = {
        "ncr_id": S.NEW_NCR_ID, "capa_id": S.NEW_CAPA_ID, "status": "PENDING_SIGN_OFF",
        "line_id": "PEN-L3", "asset_id": S.CAPPER["asset_id"], "as_of": AS_OF,
        "prepared_by": "Claude on Amazon Bedrock (Cloud Nine quality assistant)",
        "approver": f"{S.PEOPLE['quality_engineer']}, Quality Engineer",
        "title": title, "problem_statement": problem_statement,
        "detection": {"daily_line_reject_pct": summary["daily_line_reject_pct"],
                      "flagged_heads": summary["flagged_heads"],
                      "first_shift_over_1pct": summary["first_shift_over_1pct"]},
        "containment": containment, "suspect_product": suspect,
        "ranked_causes": ranked_causes, "root_cause_summary": root_cause_summary,
        "corrective_actions": corrective_actions, "preventive_actions": preventive_actions,
        "maintenance_alert": maintenance_alert, "similar_cases": similar_cases,
        "evidence": evidence,
        "history": [{"at": now_, "event": "Draft created by assistant"}],
    }
    _draft_path().write_text(json.dumps(draft, indent=2), encoding="utf-8")
    return {"saved": True, "status": draft["status"], "ncr_id": S.NEW_NCR_ID,
            "capa_id": S.NEW_CAPA_ID, "cases_to_hold": suspect.get("cases_to_hold"),
            "note": "Draft saved. Only the quality engineer can sign it from the review screen."}


def load_draft() -> dict | None:
    p = _draft_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def sign_capa(reviewer: str, confirmed_cause: str, reviewer_notes: str,
              raise_maintenance_request: bool, corrective_actions: list[dict] | None = None,
              preventive_actions: list[dict] | None = None) -> dict:
    """Called only from the UI after a person signs. Not exposed to the agent."""
    d = load_draft()
    if not d:
        raise FileNotFoundError("No CAPA draft to sign")
    at = datetime.now().isoformat(timespec="seconds")
    if corrective_actions is not None:
        d["corrective_actions"] = [a for a in corrective_actions if a.get("action")]
    if preventive_actions is not None:
        d["preventive_actions"] = [a for a in preventive_actions if a.get("action")]
    d.update(status="SIGNED", signed_by=reviewer, signed_at=at, confirmed_cause=confirmed_cause,
             reviewer_notes=reviewer_notes)
    d["history"].append({"at": at, "event": f"Signed by {reviewer}. Root cause confirmed: {confirmed_cause}"})
    if raise_maintenance_request:
        d["maintenance_request"] = {
            "id": "MR-2026-0514-01", "asset_id": d["asset_id"], "priority": "Urgent",
            "requested_window": S.PLANNED_STOP,
            "request": d["maintenance_alert"],
        }
        d["history"].append({"at": at, "event": f"Maintenance request MR-2026-0514-01 raised for {S.PLANNED_STOP}"})
    _draft_path().write_text(json.dumps(d, indent=2), encoding="utf-8")
    md = capa_report(d)
    p = _draft_path().with_name(f"{d['capa_id']}_Report.md")
    p.write_text(md, encoding="utf-8")
    try:
        from generator.pdf import md_to_pdf
        md_to_pdf(md, p.with_suffix(".pdf"),
                  header="CLOUD NINE FIZZ WORKS  |  NCR / CAPA  |  FICTIONAL DEMO")
    except Exception:
        pass
    return d


def capa_report(d: dict) -> str:
    def bullets(xs):
        return "\n".join(f"- {x}" for x in xs) or "- None"

    def actions(xs):
        rows = "\n".join(f"| {a.get('action', '')} | {a.get('owner', '')} | {a.get('due', '')} |" for a in xs)
        return "| Action | Owner | Due |\n|---|---|---|\n" + rows

    causes = "\n".join(f"| {i} | {c['cause']} | {c['likelihood']} | {c['evidence']} |"
                       for i, c in enumerate(d["ranked_causes"], 1))
    s = d["suspect_product"]
    mr = d.get("maintenance_request")
    return f"""# {d['ncr_id']} / {d['capa_id']}: {d['title']}

**Line:** {d['line_id']}  **Asset:** {d['asset_id']}  **Investigation as of:** {d['as_of']}
**Signed by:** {d.get('signed_by', '')} on {d.get('signed_at', '')[:16]}

## 1. Problem
{d['problem_statement']}

## 2. Containment
{bullets(d['containment'])}

| Item | Value |
|---|---|
| Suspect window | {s.get('suspect_window', ['', ''])[0]} to {s.get('suspect_window', ['', ''])[1]} |
| Cases on hold | {s.get('cases_to_hold', 0):,} ({s.get('pallets_to_hold', 0):,} pallets) |
| Bottles to audit | {s.get('audit_bottles', 0):,} |

## 3. Likely causes (ranked)
| # | Cause | Likelihood | Evidence |
|---|---|---|---|
{causes}

**Confirmed root cause:** {d.get('confirmed_cause', '')}

{d['root_cause_summary']}

## 4. Corrective actions
{actions(d['corrective_actions'])}

## 5. Preventive actions
{actions(d['preventive_actions'])}

## 6. Maintenance alert
{d['maintenance_alert']}
{f"Maintenance request {mr['id']} raised, priority {mr['priority']}, window {mr['requested_window']}." if mr else ""}

## 7. Similar past cases
{bullets(d['similar_cases'])}

## 8. Reviewer notes
{d.get('reviewer_notes') or 'None'}
"""
