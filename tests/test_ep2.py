"""Checks that the planted Episode 2 storyline holds, and that the sign-off flow works.

Run after generating data:  python -m pytest -q
"""
import json

import pytest

from cloudnine import docsearch, quality
from cloudnine.config import SETTINGS
from cloudnine.ep2_agent import view_inspection_photo
from generator import scenario as S


def test_only_heads_7_and_12_flagged_and_line_breaches_sop():
    s = quality.get_inspection_summary("PEN-L3")
    assert [f["head"] for f in s["flagged_heads"]] == [7, 12]
    assert s["other_heads"]["count"] == 16 and s["other_heads"]["reject_pct"] < 0.4
    d = s["daily_line_reject_pct"]
    assert d["2026-05-11"] < 0.4 and d["2026-05-14"] > 1.2
    assert s["first_shift_over_1pct"] == "2026-05-13 B"
    # Head 7 and 12 totals must differ (identical numbers look fake on screen).
    det = {r["head"]: r["rejected"] for r in s["flagged_head_detail"]}
    assert det[7] != det[12]


def test_tools_cannot_see_the_breakdown():
    s = quality.get_inspection_summary("PEN-L3", end="2026-05-15 23:00")
    assert s["period"][1] == S.EP2_AS_OF
    m = quality.get_maintenance_records("PEN-L3-CAP01")
    ids = {r["record_id"] for r in m["records"]}
    assert "WO-2026-0611" not in ids and "MR-2026-0514-01" not in ids
    assert all(e["start_ts"] < S.EP2_AS_OF for e in m["downtime_events"])
    assert all(p["head"] is not None for p in quality.list_inspection_photos("PEN-L3")["photos"])
    assert any(r["record_type"] == "Operator note" for r in m["records"])
    assert any(r["status"] == "Deferred" for r in m["records"])


def test_closure_lot_changed_before_drift_but_feeds_all_heads():
    lots = quality.get_closure_lots("PEN-L3")["lots"]
    assert any("2026-05-11" in l["loaded_at"] for l in lots)


def test_gearbox_condition_predicts_trouble():
    a = quality.get_asset_condition("PEN-L3-CAP01")
    assert a["status"] == "ALERT"
    assert a["last_hour"]["vib_rms_mm_s"] > S.CAPPER_LIMITS["vib_alert"]
    assert a["vib_change_vs_baseline_pct"] > 100
    assert a["first_sustained_above_alert"].startswith("2026-05-13")


def test_suspect_product_follows_sop_rule():
    r = quality.estimate_suspect_product("PEN-L3", [7, 12])
    assert 25_000 < r["cases_to_hold"] < 45_000
    assert r["audit_bottles"] == r["pallets_to_hold"] * S.AUDIT_BOTTLES_PER_PALLET
    assert r["suspect_window"][1] <= S.EP2_AS_OF


def test_past_capa_and_manual_are_findable():
    assert docsearch.search("low removal torque two heads chuck insert", 1)[0]["source"] == "quality/CAPA-2024-017.md"
    assert "TW18" in docsearch.search("slip marks closure knurls", 1)[0]["source"]
    assert "SOP-QA-012" in docsearch.search("containment hold marginal torque", 1)[0]["source"]


def test_photo_tool_returns_an_image():
    r = view_inspection_photo._tool_func("QA-PH-0513-H07")
    assert r["status"] == "success"
    assert json.loads(r["content"][0]["text"])["head"] == 7
    assert r["content"][1]["image"]["source"]["bytes"][:4] == b"\x89PNG"
    with pytest.raises(ValueError):
        quality.photo_bytes("../../.env")


def test_draft_and_sign(tmp_path):
    object.__setattr__(SETTINGS, "out_dir", tmp_path)
    r = quality.save_capa_draft(
        "Low torque heads 7 and 12", "Problem — with a dash → and N·m", ["Hold product"],
        [{"cause": "Chuck insert wear", "likelihood": "High", "evidence": "CAPA-2024-017"}],
        "Worn inserts.", [{"action": "Replace inserts", "owner": "Maintenance", "due": "2026-05-15"}],
        [{"action": "Enforce PM", "owner": "Maintenance", "due": "2026-05-31"}],
        "Gearbox vibration above alert.", ["CAPA-2024-017"], ["src"], [7, 12])
    assert r["status"] == "PENDING_SIGN_OFF" and r["cases_to_hold"] > 0
    with pytest.raises(ValueError):
        quality.save_capa_draft("t", "p", [], [{"cause": "x"}], "", [], [], "", [], [], [7])
    d = quality.sign_capa("Kenji Sato", "Chuck insert wear", "ok", True,
                          [{"action": "Replace inserts on heads 7 and 12", "owner": "Maint", "due": "2026-05-14"}])
    assert d["status"] == "SIGNED" and d["maintenance_request"]["id"] == "MR-2026-0514-01"
    assert d["corrective_actions"][0]["action"].startswith("Replace inserts on heads")
    assert (tmp_path / "capa" / f"{S.NEW_CAPA_ID}_Report.pdf").exists()
