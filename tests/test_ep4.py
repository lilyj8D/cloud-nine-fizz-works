"""Checks that the planted Episode 4 storyline holds, and the send flow works."""
import pytest

from cloudnine import reporting as r
from cloudnine.config import SETTINGS
from generator import scenario as S


def test_line3_is_the_outlier():
    s = r.get_production_summary("PEN")
    lines = {l["line_id"]: l for l in s["lines"]}
    l3 = lines.pop("PEN-L3")
    assert l3["attainment_pct"] < 92 and l3["baseline_attainment_pct"] > 97
    assert l3["scrap_units"] > 2 * l3["baseline_scrap_units"]
    assert all(l["attainment_pct"] > 97 for l in lines.values())
    assert s["plant"]["attainment_pct"] < s["plant"]["baseline_attainment_pct"]


def test_downtime_breakdown_shows_the_breakdown():
    d = r.get_downtime_breakdown("PEN")
    cats = {c["category"]: c for c in d["by_category"]}
    assert cats["Breakdown"]["hours"] == 11.5 and cats["Breakdown"]["baseline_hours"] == 0
    assert d["top_events"][0]["reason"] == "Capper main gearbox seized"


def test_cost_separates_cash_from_capacity_and_spare():
    c = r.cost_of_the_week("PEN-L3")
    assert c["cash_total_usd"] == sum(c["cash_costs_usd"].values())
    assert 5_000 < c["cash_total_usd"] < 12_000
    assert 8_000 < c["lost_capacity"]["value_usd"] < 13_000
    assert c["total_usd"] == c["cash_total_usd"] + c["lost_capacity"]["value_usd"]
    assert "spare_gearbox_po_usd" in c["not_expensed"]


def test_job_on_track_so_overtime_is_not_needed():
    j = r.check_job_recovery("PEN-L3")
    assert j["on_track_without_overtime"] is True
    assert j["attainment_needed_pct"] < j["baseline_attainment_pct"]
    assert j["slack_cases_at_baseline"] > 0


def test_action_register_respects_clock_and_risks():
    a = r.get_action_register("PEN")
    assert all(x["updated_at"] <= S.EP4_AS_OF for x in a["actions"])
    assert any(x["status"] == "Needs decision" for x in a["actions"])
    risk = r.get_order_risks()["lucky_basket"]
    assert risk["august_shortfall_hours_on_line3"] > 50 and risk["overflow_line"] == "PEN-L5"


def test_draft_and_send(tmp_path):
    object.__setattr__(SETTINGS, "out_dir", tmp_path)
    with pytest.raises(ValueError):
        r.save_weekly_report("h", "word " * 300, [], [], [], [], [])
    out = r.save_weekly_report("Line 3 lost 11.5 hours; job still on time", "Summary → with N·m.",
                               ["Thu 14:20 gearbox seized"], ["CAPA signed"], ["Spare due 22 May"],
                               ["Decline Saturday shifts"], ["src"])
    assert out["saved"] and out["cash_cost_usd"] > 0
    assert (tmp_path / "ep4" / "quick_dataset_weekly_kpis.csv").exists()
    d = r.send_report("Priya Nair", "Headline", "Edited summary", ["Ask 1"], "Not approved")
    assert d["status"] == "SENT" and d["overtime_decision"] == "Not approved"
    assert (tmp_path / "ep4" / "weekly_report_PEN_2026-W20.pdf").exists()
