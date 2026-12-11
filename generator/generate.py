"""Generate the Cloud Nine Fizz Works synthetic dataset.

Run from the project root:  python -m generator.generate
Output goes to ./data (deleted and rebuilt on each run). Deterministic for a given SEED.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from cloudnine import costing
from generator import documents as D
from generator import scenario as S
from generator.pdf import md_to_pdf
from generator.photos import draw_closure, draw_drain_plug

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"
rng = np.random.default_rng(S.SEED)

LINE_COLS = ["line_id", "plant_id", "formats", "rated_bpm", "standard_oee", "crew",
             "labor_rate_hr", "overhead_rate_hr"]
LINES = pd.DataFrame(S.LINES, columns=LINE_COLS)
LINE = {r.line_id: r for r in LINES.itertuples()}

# Year price index for historical material costs (2026 = current standard).
YEAR_INDEX = {2023: 0.92, 2024: 0.96, 2025: 0.99, 2026: 1.00}
# Material scaling for other formats relative to 350 mL 24-pack.
FORMAT_SCALE = {"PET350-24": 1.0, "PET500-24": 1.18, "PET1L-12": 1.05, "PET450-12": 0.62,
                "COLDBREW330-12": 0.75}


def write(df: pd.DataFrame, rel: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False)


def materials_for(format_code: str, carbonated: bool, year: int, product_type: str) -> list[dict]:
    idx = YEAR_INDEX[year]
    scale = FORMAT_SCALE[format_code]
    mats = []
    for item_id, desc, bucket, uom, cost, qty, sup, lt in S.MATERIALS_PET350_24:
        if bucket == "co2" and not carbonated:
            continue
        c = cost * idx * (scale if bucket in ("preform", "closure", "label", "packaging") else 1)
        if bucket == "ingredients" and product_type == "Cold brew coffee":
            c = cost * 6.0  # coffee extract
        if bucket == "ingredients" and product_type == "Functional sparkling":
            c = cost * 2.4  # botanicals and minerals
        mats.append({"item_id": item_id, "bucket": bucket, "unit_cost": c, "qty_per_case": qty})
    return mats


# ----------------------------------------------------------------------------------------
# ERP master data
# ----------------------------------------------------------------------------------------
def gen_master() -> None:
    write(pd.DataFrame(S.CUSTOMERS, columns=["customer_id", "name", "segment", "hq",
                                             "payment_terms", "customer_since", "notes"]),
          "erp/customers.csv")
    write(pd.DataFrame(S.SUPPLIERS, columns=["supplier_id", "name", "category", "location",
                                             "status", "otd_pct_12m", "quality_ppm_12m"]),
          "erp/suppliers.csv")
    write(LINES, "erp/lines.csv")
    mats = pd.DataFrame(S.MATERIALS_PET350_24, columns=["item_id", "description", "bucket", "uom",
                                                       "unit_cost", "qty_per_case", "supplier_id",
                                                       "lead_time_days"])
    mats.insert(0, "format_code", "PET350-24")
    mats.insert(1, "plant_id", "PEN")
    mats["effective_date"] = "2026-04-01"
    write(mats, "erp/materials.csv")
    write(pd.DataFrame([{"format_code": k, **v} for k, v in S.FORMATS.items()]), "erp/formats.csv")


# ----------------------------------------------------------------------------------------
# Historical jobs with estimate vs actual by cost bucket (Episode 1)
# ----------------------------------------------------------------------------------------
KEY_JOBS = [
    # job_id, customer, line, product_type, format, flavors, cases, weeks, start
    ("JOB-2023-0042", "CUS-SSP", "PEN-L5", "Sparkling water", "PET350-24",
     ["Lime", "Mango", "Raspberry", "Ginger", "Unflavored"], 120000, 8, "2023-04-03"),
    ("JOB-2023-0087", "CUS-GPG", "PEN-L3", "Sparkling water", "PET350-24",
     ["Lime", "Lemon", "Unflavored"], 180000, 10, "2023-06-05"),
    ("JOB-2024-0031", "CUS-ZEN", "PEN-L5", "Functional sparkling", "PET350-24",
     ["Citrus Ginger", "Berry Hibiscus"], 90000, 6, "2024-02-05"),
    ("JOB-2024-0118", "CUS-SSP", "PEN-L3", "Sparkling water", "PET350-24",
     ["Black Cherry", "Lime", "Grapefruit", "Cola"], 150000, 8, "2024-07-08"),
    ("JOB-2024-0164", "CUS-GPG", "PEN-L3", "Sparkling water", "PET350-24",
     ["Lime", "Grapefruit", "Raspberry", "Unflavored"], 260000, 11, "2024-09-02"),
    ("JOB-2025-0058", "CUS-CCC", "CHB-L2", "Sparkling water", "PET350-24",
     ["Unflavored"], 420000, 12, "2025-03-03"),
    ("JOB-2025-0131", "CUS-SSP", "PEN-L5", "Sparkling water", "PET350-24",
     ["Lime", "Peach", "Raspberry", "Black Cherry", "Cola", "Unflavored"], 140000, 8, "2025-05-05"),
    ("JOB-2025-0207", "CUS-GPG", "PEN-L3", "Sparkling water", "PET350-24",
     ["Lemon", "Raspberry", "Black Cherry", "Unflavored"], 310000, 12, "2025-06-02"),
    ("JOB-2025-0244", "CUS-ZEN", "BDG-L1", "Functional sparkling", "PET350-24",
     ["Citrus Ginger", "Berry Hibiscus", "Mango Turmeric"], 110000, 7, "2025-08-04"),
    ("JOB-2026-0019", "CUS-GPG", "PEN-L3", "Sparkling water", "PET350-24",
     ["Lemon", "Lime", "Unflavored"], 200000, 9, "2026-01-05"),
    ("JOB-2026-0035", "CUS-GPG", "BDG-L1", "Sparkling water", "PET350-24",
     ["Unflavored"], 160000, 6, "2026-02-02"),
]

OTHER_PRODUCTS = [
    # customer, line, product_type, format, flavors
    ("CUS-LBM", "PEN-L1", "Still water", "PET1L-12", ["Unflavored"]),
    ("CUS-CCC", "PEN-L2", "Still water", "PET500-24", ["Unflavored"]),
    ("CUS-GPG", "PEN-L1", "Still water", "PET1L-12", ["Unflavored"]),
    ("CUS-TPL", "PEN-L2", "Still water", "PET500-24", ["Unflavored"]),
    ("CUS-MMC", "PEN-L4", "Cold brew coffee", "COLDBREW330-12", ["Original", "Vanilla"]),
    ("CUS-TPL", "BDG-L1", "Still water", "PET1L-12", ["Unflavored"]),
    ("CUS-ZEN", "PEN-L4", "Still water", "PET450-12", ["Unflavored"]),
]

HIGH = S.HIGH_CARRYOVER_FLAVORS + ["Citrus Ginger"]


def job_cost(job: dict, actual: bool) -> dict:
    ln = LINE[job["line_id"]]
    fmt = S.FORMATS[job["format_code"]]
    year = int(job["start_date"][:4])
    carbonated = job["carbonated"] == "Y"
    flavors = job["flavors"].split("|")
    sku = len(flavors)
    changeovers = sku * job["weeks"] if sku > 1 else 0
    oee = float(ln.standard_oee)
    ch_hrs = S.STANDARD_CHANGEOVER_HRS
    adjust: dict[str, float] = {}

    if actual:
        # Small noise everywhere.
        for b in ["preform", "closure", "label", "ingredients", "packaging", "qa"]:
            adjust[b] = float(rng.normal(0, 0.8))
        multi_sparkling = carbonated and sku >= 3
        if multi_sparkling:
            oee -= float(rng.normal(0.05, 0.006))
            cyc = costing.cycle_changeovers(flavors, HIGH, S.STANDARD_CHANGEOVER_HRS,
                                            S.HIGH_CARRYOVER_CHANGEOVER_HRS)
            ch_hrs = sum(c["hours"] for c in cyc) / len(cyc) * float(rng.normal(1.0, 0.04))
            adjust["label"] = float(rng.normal(10, 1.5))  # label waste at changeovers
            # Bottles scrapped at changeovers and fill-height rejects on carbonated product.
            adjust["preform"] += float(rng.normal(2.2, 0.4))
        elif carbonated:
            oee -= float(rng.normal(0.01, 0.005))
        else:
            oee += float(rng.normal(0.0, 0.008))
        if carbonated:
            adjust["co2"] = float(rng.normal(21 if year >= 2024 else 9, 2.0))

    res = costing.cost_per_case(
        materials=materials_for(job["format_code"], carbonated, year, job["product_type"]),
        rated_bpm=float(ln.rated_bpm), units_per_case=fmt["units_per_case"], oee=oee,
        crew=int(ln.crew), labor_rate_hr=float(ln.labor_rate_hr) * YEAR_INDEX[year],
        overhead_rate_hr=float(ln.overhead_rate_hr) * YEAR_INDEX[year], cases=job["cases"],
        changeover_count=changeovers, changeover_hrs_each=round(ch_hrs, 3),
        qa_per_case=S.QA_COST_PER_CASE, bucket_adjust_pct=adjust)
    res["drivers"]["oee"] = round(oee, 3)
    return res


def gen_jobs() -> pd.DataFrame:
    jobs = []
    for jid, cus, line, ptype, fmt, flavors, cases, weeks, start in KEY_JOBS:
        jobs.append(dict(job_id=jid, customer_id=cus, line_id=line, product_type=ptype,
                         format_code=fmt, flavors="|".join(flavors), cases=cases, weeks=weeks,
                         start_date=start))
    # Fill in other job history 2023-2026.
    counters = {2023: 100, 2024: 200, 2025: 300, 2026: 50}
    for _ in range(34):
        cus, line, ptype, fmt, flavors = OTHER_PRODUCTS[int(rng.integers(len(OTHER_PRODUCTS)))]
        year = int(rng.choice([2023, 2024, 2025, 2026], p=[0.28, 0.3, 0.32, 0.10]))
        month = int(rng.integers(1, 4 if year == 2026 else 12))
        counters[year] += int(rng.integers(3, 9))
        start = datetime(year, month, 1) + timedelta(days=int(rng.integers(0, 26)))
        start -= timedelta(days=start.weekday())
        jobs.append(dict(job_id=f"JOB-{year}-{counters[year]:04d}", customer_id=cus, line_id=line,
                         product_type=ptype, format_code=fmt, flavors="|".join(flavors),
                         cases=int(rng.integers(6, 40)) * 10000, weeks=int(rng.integers(4, 13)),
                         start_date=start.strftime("%Y-%m-%d")))

    header, lines = [], []
    for j in jobs:
        j["plant_id"] = j["line_id"][:3]
        j["carbonated"] = "Y" if "parkling" in j["product_type"] else "N"
        j["sku_count"] = len(j["flavors"].split("|"))
        est, act = job_cost(j, False), job_cost(j, True)
        margin = float(rng.uniform(15.5, 19.5))
        if j["job_id"] == "JOB-2025-0207":
            margin = 17.5  # matches Q-2025-044 and the post-job review
        end = datetime.strptime(j["start_date"], "%Y-%m-%d") + timedelta(weeks=j["weeks"], days=-3)
        header.append({
            **{k: j[k] for k in ["job_id", "customer_id", "plant_id", "line_id", "product_type",
                                 "format_code", "carbonated", "sku_count", "flavors", "cases",
                                 "weeks", "start_date"]},
            "end_date": end.strftime("%Y-%m-%d"),
            "status": "Closed",
            "estimator": "Mei Lin Tan" if rng.random() < 0.6 else "Rahul Menon",
            "quoted_price_per_case": round(est["total_per_case"] / (1 - margin / 100), 4),
            "est_cost_per_case": est["total_per_case"],
            "act_cost_per_case": act["total_per_case"],
            "cost_variance_pct": round((act["total_per_case"] / est["total_per_case"] - 1) * 100, 2),
            "est_oee": est["drivers"]["oee"],
            "act_oee": act["drivers"]["oee"],
            "est_changeover_hrs_each": est["drivers"]["changeover_hrs_each"],
            "act_changeover_hrs_each": act["drivers"]["changeover_hrs_each"],
        })
        for b in costing.BUCKETS:
            e, a = est["per_case"][b], act["per_case"][b]
            lines.append({"job_id": j["job_id"], "cost_bucket": b, "est_per_case": e,
                          "act_per_case": a,
                          "variance_pct": round((a / e - 1) * 100, 2) if e else None})
    # In-production job on Line 3 during the demo week (no actuals yet).
    header.append({"job_id": "JOB-2026-0052", "customer_id": "CUS-GPG", "plant_id": "PEN",
                   "line_id": "PEN-L3", "product_type": "Sparkling water", "format_code": "PET350-24",
                   "carbonated": "Y", "sku_count": 3, "flavors": "Lemon|Lime|Unflavored",
                   "cases": 1250000, "weeks": 10, "start_date": "2026-04-06",
                   "end_date": "2026-06-12", "status": "In production", "estimator": "Mei Lin Tan",
                   "quoted_price_per_case": 3.36, "est_cost_per_case": 2.80})
    hdr = pd.DataFrame(header).sort_values("start_date")
    write(hdr, "erp/jobs.csv")
    write(pd.DataFrame(lines), "erp/job_costs.csv")
    return hdr


# ----------------------------------------------------------------------------------------
# Q3 capacity (Episode 1)
# ----------------------------------------------------------------------------------------
def gen_line_schedule() -> None:
    rows = []
    for i, wk in enumerate(S.Q3_WEEKS):
        for line in ["PEN-L3", "PEN-L5", "CHB-L2"]:
            available, pm, detail = 120.0, 0.0, []
            if line == "PEN-L3":
                if wk == "2026-08-03":
                    pm = 24.0
                    detail.append("Planned maintenance: annual capper and filler overhaul (24 h)")
                if wk in ("2026-08-10", "2026-08-17", "2026-08-24"):
                    booked = float(rng.integers(106, 111))
                    detail.append("Zen Fizz seasonal peak + GPG Sparkling")
                else:
                    booked = float(rng.integers(78, 85))
                    detail.append("GPG Sparkling + Sunny Spritz")
            elif line == "PEN-L5":
                booked = float(rng.integers(70, 80))
                detail.append("Sunny Spritz + Zen Fizz")
            else:
                booked = float(rng.integers(92, 104))
                detail.append("Coconut Cove club sparkling")
            rows.append({"line_id": line, "plant_id": line[:3], "week_start": wk,
                         "available_hrs": available - pm, "planned_maintenance_hrs": pm,
                         "booked_hrs": booked,
                         "free_hrs": max(available - pm - booked, 0.0),
                         "booked_detail": "; ".join(detail)})
    write(pd.DataFrame(rows), "erp/line_schedule.csv")


# ----------------------------------------------------------------------------------------
# Inventory, purchasing (Episode 3)
# ----------------------------------------------------------------------------------------
def gen_inventory_purchasing() -> None:
    inv = [
        ("GBX-TW18-02", "TW-18 main turret gearbox assembly", "PEN", 0, 0, "Spares crib A"),
        ("GBX-TW18-02", "TW-18 main turret gearbox assembly", "CHB", 1, 0, "Spares crib 2"),
        ("GBX-TW18-02", "TW-18 main turret gearbox assembly", "BDG", 0, 0, "Spares"),
        ("BRG-KIT-TW18", "TW-18 gearbox bearing and seal kit", "PEN", 1, 0, "Spares crib A"),
        ("BRG-KIT-TW18", "TW-18 gearbox bearing and seal kit", "CHB", 2, 0, "Spares crib 2"),
        ("BRG-KIT-TW18", "TW-18 gearbox bearing and seal kit", "BDG", 1, 0, "Spares"),
        ("CHK-TW18-INS", "TW-18 chuck insert (per head)", "PEN", 4, 0, "Spares crib A"),
        ("CHK-TW18-INS", "TW-18 chuck insert (per head)", "CHB", 18, 0, "Spares crib 2"),
        ("CHK-TW18-INS", "TW-18 chuck insert (per head)", "BDG", 6, 0, "Spares"),
        ("PRE-22G-CLR", "PET preform 22 g clear", "PEN", 2_150_000, 1_800_000, "Warehouse"),
        ("CAP-28-1881-W", "28 mm closure white", "PEN", 3_400_000, 2_100_000, "Warehouse"),
        ("CO2-FG", "Food-grade CO2 (kg)", "PEN", 38_000, 22_000, "Bulk tank"),
    ]
    write(pd.DataFrame(inv, columns=["item_id", "description", "plant_id", "on_hand",
                                     "allocated", "location"]), "erp/inventory.csv")
    parts = [
        ("SUP-TWISTWELL", "GBX-TW18-02", "OEM gearbox assembly, new", 18400, 42, "OEM"),
        ("SUP-GEARGARDEN", "GBX-TW18-02", "Equivalent gearbox assembly, new", 16900, 10, "Equivalent"),
        ("SUP-SPINDOC", "GBX-TW18-02", "Rebuild of customer core, 90-day warranty", 7800, 5, "Rebuild"),
        ("SUP-QUICKBOLT", "GBX-TW18-02", "Equivalent gearbox assembly, new", 12500, 3, "Equivalent"),
        ("SUP-TWISTWELL", "BRG-KIT-TW18", "OEM bearing and seal kit", 1650, 14, "OEM"),
        ("SUP-GEARGARDEN", "BRG-KIT-TW18", "Bearing and seal kit", 1290, 4, "Equivalent"),
        ("SUP-TWISTWELL", "CHK-TW18-INS", "OEM chuck insert", 145, 7, "OEM"),
    ]
    write(pd.DataFrame(parts, columns=["supplier_id", "item_id", "description", "list_price",
                                       "lead_time_days", "part_type"]), "erp/supplier_parts.csv")
    pos = [
        ("PO-26-04418", "SUP-PEBBLE", "PRE-22G-CLR", "PEN", 1_200_000, 0.052, "2026-05-04", "2026-05-25", "Open"),
        ("PO-26-04421", "SUP-SNAPCAP", "CAP-28-1881-W", "PEN", 1_500_000, 0.0115, "2026-05-04", "2026-06-01", "Open"),
        ("PO-26-04460", "SUP-BUBBLEGAS", "CO2-FG", "PEN", 20_000, 0.32, "2026-05-08", "2026-05-15", "Open"),
        ("PO-26-04477", "SUP-CARDBOARD", "TRAY-24-350ML", "PEN", 90_000, 0.21, "2026-05-08", "2026-05-22", "Open"),
        ("PO-26-04102", "SUP-TWISTWELL", "CHK-TW18-INS", "PEN", 18, 145, "2026-04-14", "2026-04-21", "Received"),
    ]
    write(pd.DataFrame(pos, columns=["po_id", "supplier_id", "item_id", "plant_id", "qty",
                                     "unit_price", "order_date", "due_date", "status"]),
          "erp/purchase_orders.csv")


# ----------------------------------------------------------------------------------------
# Plant floor: production, downtime, maintenance, inspection, telemetry (Episodes 2-4)
# ----------------------------------------------------------------------------------------
def ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def gen_plant_floor() -> None:
    drift_start, fail, restart = ts(S.DRIFT_START), ts(S.FAILURE_TIME), ts(S.RESTART_TIME)
    clutch_adj = ts("2026-05-12 08:40")

    # --- inspection, hourly per head, Mon 00:00 to failure
    insp = []
    t = ts("2026-05-11 00:00")
    while t < fail:
        for head in range(1, 19):
            p = 0.003
            if head in S.DRIFT_HEADS and t >= drift_start:
                hrs = (t - drift_start).total_seconds() / 3600
                if t < clutch_adj:
                    p = 0.003 + 0.022 * hrs / 2.67
                else:  # clutch raised: rejects drop, then wear wins again
                    p = 0.012 + 0.11 * min((t - clutch_adj).total_seconds() / 3600 / 53.7, 1.0)
                if head == S.DRIFT_HEADS[1]:
                    p *= 0.88  # head 12 wears a little slower than head 7
            n = int(rng.integers(1380, 1460))
            rej = int(rng.binomial(n, min(p, 0.5)))
            # Removal torque in N·m (target 2.0, spec 1.6-2.5).
            torque = S.TORQUE_TARGET_NM + 0.03 + rng.normal(0, 0.04)
            if head in S.DRIFT_HEADS and t >= drift_start:
                torque -= 0.51 * min(p / 0.12, 1.0) + 0.06
            insp.append({"line_id": "PEN-L3", "asset_id": S.CAPPER["asset_id"],
                         "hour_start": t.strftime("%Y-%m-%d %H:%M"), "head": head,
                         "inspected": n, "rejected_low_torque": rej,
                         "mean_removal_torque_nm": round(torque, 3)})
        t += timedelta(hours=1)
    write(pd.DataFrame(insp), "ops/inspection_capper_hourly.csv")

    # --- telemetry, 1-minute, Mon 00:00 to Fri 12:00 with gap during the failure
    tel = []
    t = ts("2026-05-11 00:00")
    end = ts("2026-05-15 12:00")
    total = (fail - drift_start).total_seconds()
    while t < end:
        if fail <= t < restart:
            t += timedelta(minutes=1)
            continue
        if drift_start <= t < fail:
            x = (t - drift_start).total_seconds() / total
            boost = 0.35 if t >= clutch_adj else 0.0
            vib = 2.1 + boost + 5.6 * x ** 2.2
            band = 0.15 + 1.8 * x ** 2.4
            temp = 52 + 19 * x ** 2.0
            cur = 11.2 + 0.6 * boost / 0.35 + 1.8 * x ** 1.8
        else:
            vib, band, temp, cur = 2.1, 0.15, 52.0, 11.2
        if t >= restart:
            vib, band, temp, cur = 1.8, 0.11, 49.0, 11.0
        tel.append({"ts": t.strftime("%Y-%m-%d %H:%M"), "asset_id": S.CAPPER["asset_id"],
                    "gearbox_vib_rms_mm_s": round(vib + rng.normal(0, 0.12), 3),
                    "bearing_defect_band_g": round(max(band + rng.normal(0, 0.03), 0), 3),
                    "gearbox_temp_c": round(temp + rng.normal(0, 0.4), 2),
                    "drive_current_a": round(cur + rng.normal(0, 0.15), 2),
                    "turret_speed_cpm": 600 if t.minute % 97 else 0})
        t += timedelta(minutes=1)
    write(pd.DataFrame(tel), "ops/telemetry_capper_1min.csv")

    # --- downtime events (all Penang lines, 9 weeks) plus planted Line 3 events
    days = pd.bdate_range("2026-03-16", "2026-05-15")
    reasons = [("Minor stop", "Bottle jam at infeed"), ("Minor stop", "Label splice"),
               ("Minor stop", "Case packer jam"), ("Material", "Waiting on preforms"),
               ("Quality", "Fill height check"), ("Changeover", "Flavor changeover")]
    dt, eid = [], 1
    for d in days:
        for line in ["PEN-L1", "PEN-L2", "PEN-L3", "PEN-L4", "PEN-L5"]:
            for _ in range(int(rng.integers(1, 4))):
                cat, why = reasons[int(rng.integers(len(reasons)))]
                st = d.to_pydatetime() + timedelta(minutes=int(rng.integers(0, 1380)))
                mins = int(rng.integers(5, 45))
                dt.append({"event_id": f"DT-{eid:05d}", "line_id": line, "asset_id": "",
                           "start_ts": st.strftime("%Y-%m-%d %H:%M"),
                           "end_ts": (st + timedelta(minutes=mins)).strftime("%Y-%m-%d %H:%M"),
                           "minutes": mins, "category": cat, "reason": why, "notes": ""})
                eid += 1
    planted = [
        ("2026-05-12 08:25", 15, "Quality", "Capper torque rejects heads 7 and 12 - operator check",
         "Operator raised clutch setting 2 notches on heads 7 and 12 to keep running"),
        ("2026-05-13 10:05", 20, "Quality", "Capper torque rejects heads 7 and 12",
         "Rejects returning. Held 1 pallet for torque check"),
        ("2026-05-13 22:40", 25, "Quality", "Capper torque rejects heads 7 and 12",
         "Night shift. Hold and recheck"),
        (S.FAILURE_TIME, int((restart - fail).total_seconds() / 60), "Breakdown",
         "Capper main gearbox seized", "Loud grinding then drive trip. See WO-2026-0611"),
    ]
    for st, mins, cat, why, note in planted:
        s = ts(st)
        dt.append({"event_id": f"DT-{eid:05d}", "line_id": "PEN-L3", "asset_id": S.CAPPER["asset_id"],
                   "start_ts": st, "end_ts": (s + timedelta(minutes=mins)).strftime("%Y-%m-%d %H:%M"),
                   "minutes": mins, "category": cat, "reason": why, "notes": note})
        eid += 1
    dt_df = pd.DataFrame(dt).sort_values("start_ts")
    # Remove random events that overlap the planted breakdown on Line 3.
    mask = (dt_df.line_id == "PEN-L3") & (dt_df.start_ts >= S.FAILURE_TIME) & \
           (dt_df.start_ts < S.RESTART_TIME) & (dt_df.category != "Breakdown")
    dt_df = dt_df[~mask]
    write(dt_df, "ops/downtime_events.csv")

    # --- daily production
    prod = []
    for d in days:
        ds = d.strftime("%Y-%m-%d")
        for line in ["PEN-L1", "PEN-L2", "PEN-L3", "PEN-L4", "PEN-L5"]:
            ln = LINE[line]
            upc = 24 if line in ("PEN-L2", "PEN-L3", "PEN-L5") else 12
            planned = int(ln.rated_bpm * 60 / upc * 24 * ln.standard_oee)
            down = int(dt_df[(dt_df.line_id == line) & (dt_df.start_ts.str[:10] == ds)].minutes.sum())
            if line == "PEN-L3" and ds == S.FAILURE_TIME[:10]:
                down = int(dt_df[(dt_df.line_id == line) & (dt_df.start_ts.str[:10] == ds)
                                 & (dt_df.category != "Breakdown")].minutes.sum()) + 580
            if line == "PEN-L3" and ds == S.RESTART_TIME[:10]:
                down += 110
            perf = float(rng.normal(0.985, 0.012))
            actual = int(planned * perf * max(1 - down / 1440, 0) / (1 - 60 / 1440))
            actual = min(actual, int(planned * 1.02))
            scrap = int(actual * upc * float(rng.uniform(0.002, 0.004)))
            if line == "PEN-L3" and ds in ("2026-05-12", "2026-05-13", "2026-05-14"):
                day = pd.DataFrame(insp)
                scrap = int(day[day.hour_start.str[:10] == ds].rejected_low_torque.sum()) + scrap
            prod.append({"prod_date": ds, "plant_id": "PEN", "line_id": line,
                         "job_id": "JOB-2026-0052" if line == "PEN-L3" and ds >= "2026-04-06" else "",
                         "planned_cases": planned, "actual_cases": actual,
                         "scrap_units": scrap, "downtime_min": down})
    write(pd.DataFrame(prod), "ops/production_daily.csv")

    # --- maintenance log
    mlog = [
        ("WO-2024-0412", "2024-03-21 10:30", "Corrective", "Gearbox inspection after vibration rise (CAPA-2024-017). Output bearing early outer-race wear. Bearing kit replaced.", "Closed"),
        ("WO-2024-0533", "2024-05-28 09:00", "Corrective", "Replaced chuck inserts on all 18 heads per CAPA-2024-017.", "Closed"),
        ("WO-2025-1180", "2025-11-10 07:00", "PM", "Gearbox oil change ISO VG 220, 3.2 L.", "Closed"),
    ]
    d = datetime(2024, 6, 24)
    n = 1
    while d < datetime(2026, 4, 20):
        mlog.append((f"PM-500H-{n:03d}", d.strftime("%Y-%m-%d") + " 07:00", "PM",
                     "PM-CAP-500H: chuck inserts measured, clutch settings verified, oil level OK.", "Closed"))
        d += timedelta(days=28)
        n += 1
    mlog += [
        (f"PM-500H-{n:03d}", "2026-04-20 07:00", "PM", "PM-CAP-500H deferred: production priority for GPG Sparkling run. Rescheduled to 2026-05-18.", "Deferred"),
        ("OPN-2026-0512-01", "2026-05-12 08:40", "Operator note", "Heads 7 and 12 low torque. Raised clutch 2 notches on both heads to keep running. No WO raised.", "Note"),
        ("CM-ROUTE-0513", "2026-05-13 10:00", "Condition monitoring", "Weekly route: gearbox vibration 5.1 mm/s RMS (alert level 4.5). Flagged to monitor.", "Open"),
        ("MR-2026-0514-01", "2026-05-14 09:40", "Maintenance request", "Urgent (CAPA-2026-008, Kenji Sato): inspect capper gearbox at the 16:00 shift change. Vibration near alarm.", "Open"),
        ("WO-2026-0611", "2026-05-14 14:25", "Breakdown", "Capper main gearbox seized. Loud grinding, then drive trip at 14:20. Line 3 stopped. Gearbox GBX-TW18-02: none on hand at PEN.", "Open"),
    ]
    write(pd.DataFrame(mlog, columns=["record_id", "record_ts", "record_type", "description", "status"])
          .assign(record_date=lambda x: x.record_ts.str[:10])
          .assign(asset_id=S.CAPPER["asset_id"]), "ops/maintenance_log.csv")


# ----------------------------------------------------------------------------------------
# Documents
# ----------------------------------------------------------------------------------------
def gen_quality_extras() -> None:
    """Episode 2: closure lots loaded on Line 3 and inspection photos."""
    lots = pd.DataFrame(S.CLOSURE_LOTS, columns=["lot_id", "item_id", "supplier_id", "loaded_at",
                                                 "coa_note"])
    lots.insert(0, "line_id", "PEN-L3")
    write(lots, "ops/closure_lots.csv")

    rows = []
    for i, (pid, head, taken, cond) in enumerate(S.PHOTOS):
        rel = f"photos/{pid}.png"
        caption = f"PEN-L3 capper head {head}  |  {taken}  |  {pid}  |  inline torque audit"
        draw_closure(OUT / rel, condition=cond, caption=caption, seed=S.SEED + i)
        note = ("Rejected for low removal torque" if cond == "worn"
                else "Reference sample, passed removal torque")
        rows.append({"photo_id": pid, "line_id": "PEN-L3", "asset_id": S.CAPPER["asset_id"],
                     "head": head, "taken_at": taken, "taken_by": "QA technician, shift A",
                     "file": rel, "note": note})
    pid, taken = S.DRAIN_PHOTO
    rel = f"photos/{pid}.png"
    draw_drain_plug(OUT / rel, caption=f"PEN-L3 capper gearbox drain plug  |  {taken}  |  {pid}",
                    seed=S.SEED + 99)
    rows.append({"photo_id": pid, "line_id": "PEN-L3", "asset_id": S.CAPPER["asset_id"],
                 "head": None, "taken_at": taken, "taken_by": S.PEOPLE["technician"],
                 "file": rel, "note": "Magnetic drain plug removed after the drive trip"})
    df = pd.DataFrame(rows)
    df["category"] = ["quality"] * len(S.PHOTOS) + ["maintenance"]
    write(df, "ops/inspection_photos.csv")

    bids = pd.DataFrame(S.SUPPLIER_BIDS, columns=["bid_id", "supplier_id", "offer", "price_usd",
                                                  "expedite_usd", "freight_usd", "lead_time_days",
                                                  "warranty_months", "ship_to_plant"])
    bids.insert(2, "item_id", S.CAPPER["gearbox_part"])
    bids["qty"] = 1
    bids["received_at"] = ["2026-05-15 08:10", "2026-05-15 07:45", "2026-05-15 09:20"]
    bids["valid_until"] = "2026-06-14"
    write(bids, "erp/supplier_bids.csv")

    write(pd.DataFrame(S.ACTION_REGISTER, columns=["action_id", "source", "description", "owner",
                                                   "status", "due", "cost_usd", "updated_at"])
          .assign(plant_id="PEN"), "ops/action_register.csv")


def doc_facts(jobs: pd.DataFrame, costs: pd.DataFrame) -> dict:
    """Numbers quoted inside documents, taken from the generated job data so they always match."""
    j = jobs.set_index("job_id").loc["JOB-2025-0207"]
    c = costs[costs.job_id == "JOB-2025-0207"].set_index("cost_bucket").variance_pct
    return {
        "pjr_variance": f"{j.cost_variance_pct:.0f}",
        "pjr_realized": f"{(1 - j.act_cost_per_case / j.quoted_price_per_case) * 100:.1f}",
        "pjr_co2": f"{c['co2']:.0f}",
        "pjr_label": f"{c['label']:.0f}",
        "pjr_preform": f"{c['preform']:.0f}",
        "pq_price": f"{j.quoted_price_per_case:.2f}",
    }


def gen_documents(facts: dict) -> None:
    docs = [(rel, body.format(**facts) if "{" in body else body) for rel, body in D.KB_DOCS]
    for rel, body in docs:
        p = OUT / "docs" / f"{rel}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    inbox = OUT / "inbox" / S.RFQ["rfq_id"]
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "email.txt").write_text(D.RFQ_EMAIL, encoding="utf-8")
    (inbox / "spec_sheet.md").write_text(D.RFQ_SPEC, encoding="utf-8")
    md_to_pdf(D.RFQ_SPEC, inbox / f"{S.RFQ['rfq_id']}_Spec_Sheet.pdf",
              header="LUCKY BASKET MART  |  PRIVATE BRANDS  |  CONFIDENTIAL  |  FICTIONAL DEMO")
    pdf_dir = OUT / "docs_pdf"
    for rel, body in docs:
        md_to_pdf(body, pdf_dir / f"{rel}.pdf",
                  header="CLOUD NINE FIZZ WORKS  |  CONTROLLED DOCUMENT  |  FICTIONAL DEMO DATA")


def summary(jobs: pd.DataFrame) -> dict:
    closed = jobs[jobs.status == "Closed"]
    multi = closed[(closed.format_code == "PET350-24") & (closed.carbonated == "Y") & (closed.sku_count >= 3)]
    still = closed[closed.carbonated == "N"]
    return {
        "jobs_closed": int(len(closed)),
        "multi_flavor_sparkling_jobs": int(len(multi)),
        "multi_flavor_sparkling_avg_variance_pct": round(float(multi.cost_variance_pct.mean()), 2),
        "still_avg_variance_pct": round(float(still.cost_variance_pct.mean()), 2),
    }


def main() -> None:
    # Delete old files but keep folders: cloud-synced folders can be locked and block rmtree.
    if OUT.exists():
        for f in OUT.rglob("*"):
            if f.is_file():
                f.unlink()
        # Remove now-empty folders (deepest first) so renamed RFQs don't leave ghosts.
        for d in sorted((p for p in OUT.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
            try:
                d.rmdir()
            except OSError:
                pass
    OUT.mkdir(exist_ok=True)
    gen_master()
    jobs = gen_jobs()
    gen_line_schedule()
    gen_inventory_purchasing()
    gen_plant_floor()
    gen_quality_extras()
    gen_documents(doc_facts(jobs, pd.read_csv(OUT / "erp" / "job_costs.csv")))
    s = summary(jobs)
    (OUT / "manifest.json").write_text(json.dumps({
        "company": S.COMPANY["name"], "seed": S.SEED, "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": "All companies, people, products and data are fictional.", "checks": s}, indent=2))
    print(json.dumps(s, indent=2))
    print(f"Wrote dataset to {OUT}")


if __name__ == "__main__":
    main()
