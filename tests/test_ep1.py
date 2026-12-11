"""Checks that the planted Episode 1 storyline holds, and that tools fail safely.

Run after generating data:  python -m pytest -q
"""
import pytest

from cloudnine import docsearch, quoting
from cloudnine.config import SETTINGS
from cloudnine.data_access import fetch

FLAVORS = ["Lime", "Grapefruit", "Black Cherry", "Unflavored"]


def test_similar_jobs_show_overrun_and_margin_erosion():
    r = quoting.find_similar_jobs("PET350-24", True, 4, 380000)
    assert r["similar_jobs"][0]["job_id"] == "JOB-2025-0207"
    s = r["summary"]
    assert 3.5 < s["avg_cost_variance_pct"] < 5.5
    assert s["avg_realized_margin_pct"] < s["avg_quoted_margin_pct"] - 2
    assert s["avg_act_oee"] < s["avg_est_oee"]
    # Changeover has the largest percentage overrun; four buckets drive most of the dollars.
    worst_pct = max(r["variance_by_bucket_weighted"], key=lambda b: b["variance_pct"] or 0)
    assert worst_pct["cost_bucket"] == "changeover"
    top_usd = {b["cost_bucket"] for b in r["variance_by_bucket_weighted"][:4]}
    assert top_usd == {"preform", "label", "line_overhead", "changeover"}


def test_changeover_plan_follows_sop():
    c = quoting.get_changeover_plan(FLAVORS)
    assert c["recommended_sequence"] == ["Unflavored", "Lime", "Grapefruit", "Black Cherry"]
    assert c["cycle_changeover_hours"] == 3.5


def test_line3_short_in_august_and_line5_can_cover():
    cap = quoting.check_line_capacity("PEN-L3", "PET350-24", 380000, "2026-07-06", "2026-09-25",
                                      3.5, 0.67)
    assert cap["weeks_in_window"] == 13
    assert not cap["feasible_on_this_line_alone"]
    assert {w["week_start"][:7] for w in cap["short_weeks"]} == {"2026-08"}
    alt = cap["alternate_lines"][0]
    assert alt["line_id"] == "PEN-L5" and alt["max_cases_in_short_weeks"] > cap["shortfall_cases"]


def test_adjusted_quote_costs_more_than_standard():
    q = quoting.calculate_quote("PET350-24", "PEN-L3", 380000, 4, 13, 17.5, oee=0.67,
                                changeover_hrs_each=0.875,
                                bucket_adjust_pct={"co2": 20, "label": 10, "preform": 2},
                                alt_line_id="PEN-L5", alt_line_cases=80000)
    cmp_ = q["comparison_to_standard_estimate"]
    assert cmp_["cost_difference_per_case"] > 0.1
    assert cmp_["margin_if_quoted_at_standard_pct"] < 14
    assert sum(p["cases"] for p in q["line_plan"]) == 380000


def test_documents_findable():
    assert docsearch.search("quote checklist required inputs", 1)[0]["source"].startswith("sales/SOP-SALES-004")
    assert "SOP-PRD-021" in docsearch.search("black cherry extended rinse changeover", 1)[0]["source"]


def test_rfq_has_planted_gaps():
    rfq = quoting.read_rfq("LBM-RFQ-2026-031")
    assert "TBD" in rfq["spec_sheet"] and "Ex-works" in rfq["spec_sheet"]
    assert "Delivered" in rfq["email"]


def test_inputs_are_validated():
    with pytest.raises(ValueError):
        quoting.read_rfq("../../etc")
    with pytest.raises(ValueError):
        fetch("jobs; DROP TABLE jobs")
    with pytest.raises(ValueError):
        quoting.calculate_quote("PET350-24", "PEN-L3", 1000, 1, 1, 17, bucket_adjust_pct={"bogus": 5})
    # Values are bound as parameters, so this matches nothing instead of injecting.
    assert fetch("jobs", job_id="x' OR '1'='1").empty


def test_draft_and_release(tmp_path):
    object.__setattr__(SETTINGS, "out_dir", tmp_path)
    inputs = dict(format_code="PET350-24", line_id="PEN-L3", cases=380000, sku_count=4,
                  production_weeks=13, margin_pct=17.5, oee=0.67, changeover_hrs_each=0.875)
    r = quoting.save_quote_draft("LBM-RFQ-2026-031", "CUS-LBM", inputs, "Test", ["a"], ["q"],
                                 "email", ["risk"], ["src"])
    assert r["status"] == "PENDING_APPROVAL"
    d = quoting.release_quote("LBM-RFQ-2026-031", "Mei Lin Tan", 18.0, "edited email")
    assert d["status"] == "RELEASED" and d["calculation"]["inputs"]["margin_pct"] == 18.0
    assert (tmp_path / "quotes" / "Q-LBM-RFQ-2026-031_Quote_Letter.md").exists()
