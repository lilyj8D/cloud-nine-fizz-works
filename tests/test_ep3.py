"""Checks that the planted Episode 3 storyline holds, and the three approval steps work."""
import json

import pytest

from cloudnine import docsearch, maintenance as m
from cloudnine.config import SETTINGS
from cloudnine.ep3_agent import view_photo
from generator import scenario as S


@pytest.fixture()
def out(tmp_path):
    object.__setattr__(SETTINGS, "out_dir", tmp_path)
    return tmp_path


def test_line_is_down_and_restart_is_hidden():
    s = m.get_downtime_status("PEN-L3")
    assert s["down"] and s["stopped_at"] == S.FAILURE_TIME and s["minutes_down_so_far"] == 15
    r = m.get_maintenance_records("PEN-L3-CAP01")
    ids = [x["record_id"] for x in r["records"]]
    assert "MR-2026-0514-01" in ids and "WO-2026-0611" in ids
    brk = [e for e in r["downtime_events"] if e["category"] == "Breakdown"][0]
    assert brk["notes"] == "Ongoing" and brk["minutes"] == 15


def test_sensors_crossed_alarm_after_the_quality_warning():
    t = m.get_sensor_timeline("PEN-L3-CAP01")
    moments = {k["event"]: k["at"] for k in t["key_moments"]}
    alarm = moments["Vibration sustained above alarm (7.1 mm/s)"]
    assert S.EP2_AS_OF < alarm < S.FAILURE_TIME
    assert t["last_30_min_before_trip"]["vib_rms_mm_s"] > S.CAPPER_LIMITS["vib_alarm"]


def test_drain_plug_photo_and_manual():
    r = view_photo._tool_func(S.DRAIN_PHOTO[0])
    assert r["content"][1]["image"]["source"]["bytes"][:4] == b"\x89PNG"
    assert "Section 9" in docsearch.search("magnetic drain plug debris bearing", 1)[0]["section"]


def test_rebuild_in_place_is_fastest_and_spare_is_in_chonburi():
    opts = {o["option"]: o for o in m.get_repair_options("PEN-L3-CAP01")["options"]}
    assert opts["A"]["feasible"] and opts["A"]["restart_eta"] < opts["B"]["restart_eta"]
    assert opts["A"]["restart_eta"].startswith("2026-05-15 0")
    gbx = m.check_parts(["GBX-TW18-02"])["items"][0]
    assert {p["plant_id"]: p["free"] for p in gbx["by_plant"]} == {"PEN": 0, "CHB": 1, "BDG": 0}


def test_order_impact():
    r = m.get_order_impact("PEN-L3", "2026-05-15 01:05")
    assert 11_000 < r["cases_lost"] < 12_500
    assert r["recovery"]["saturday_shifts_to_recover"] == 2
    assert r["running_job"]["remaining"] > 0


def test_full_flow_with_policy_gates(out):
    assert m.compare_bids("GBX-TW18-02", "2026-06-26")["bids"] == []
    r = m.save_breakdown_plan(
        "Output bearing failed.", [{"cause": "Bearing", "likelihood": "High", "evidence": "plug"}],
        "A", ["Check gear teeth"], ["SUP-TWISTWELL", "SUP-GEARGARDEN", "SUP-SPINDOC", "SUP-QUICKBOLT"],
        "Please quote", ["risk"], ["src"])
    assert "SUP-QUICKBOLT" not in r["rfq_suppliers"]
    with pytest.raises(ValueError):
        m.save_breakdown_plan("d", [{"cause": "x"}], "A", [], [], "", [], [])
    with pytest.raises(ValueError):
        m.save_breakdown_plan("d", [], "Z", [], [], "", [], [])
    m.approve_repair("A", "Arif Rahman", "")
    m.send_rfq("Ji-woo Park", "Please quote", True)
    b = m.compare_bids("GBX-TW18-02", "2026-06-26")
    assert b["policy_choice"] == "BID-0515-02"
    spin = next(x for x in b["bids"] if x["supplier_id"] == "SUP-SPINDOC")
    assert not spin["meets_policy"]
    m.save_sourcing_recommendation("BID-0515-02", "Lowest delivered cost that meets policy", None, None)
    p = m.approve_purchase("Ji-woo Park", "BID-0515-02")
    assert p["purchase"]["status"] == "APPROVED" and p["purchase"]["total_usd"] == 17750
    assert p["transfer"]["status"] == "APPROVED"
    saved = json.loads((out / "ep3" / f"{S.BREAKDOWN_WO}_plan.json").read_text())
    assert len(saved["history"]) >= 5
