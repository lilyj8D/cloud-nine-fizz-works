"""Episode 3 UI: Line Down. Diagnose the breakdown (Arif), then source the spare (Ji-woo).

    streamlit run app/ep3_linedown_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import ui_common as ui  # noqa: E402
from cloudnine import maintenance  # noqa: E402
from cloudnine.config import SETTINGS  # noqa: E402
from cloudnine.data_access import fetch  # noqa: E402
from cloudnine.ep3_agent import BIDS_PROMPT, DEMO_PROMPT, TOOL_LABELS, build_agent  # noqa: E402
from generator import scenario as S  # noqa: E402

TECH, BUYER = S.PEOPLE["technician"], S.PEOPLE["buyer"]
TECH_AVATAR, BUYER_AVATAR = "👨‍🔧", "🧑‍💼"

plan = maintenance.load_plan()
act2 = bool(plan and plan["rfq"]["status"] == "SENT")
ui.page("Maintenance & Sourcing Assistant", "Episode 3: Diagnose a breakdown, then source a spare",
        "Line Down", clock="Fri 15 May 2026, 10:00" if act2 else "Thu 14 May 2026, 14:35")
ui.sidebar(f"**{TECH}**, Maintenance Technician, Penang<br>**{BUYER}**, Regional Buyer", 3,
           [SETTINGS.out_dir / "ep3" / f"{S.BREAKDOWN_WO}_plan.json"])


def intro() -> None:
    st.markdown(f"""<div class="card" style="border-color:#d9534f;background:#fff5f5">
<b>🛑 PEN-L3 is DOWN since {S.FAILURE_TIME[11:]}</b><br>
<span style="font-size:.85rem">Capper drive trip, loud grinding from the main gearbox.
Work order {S.BREAKDOWN_WO} opened {S.EP3_AS_OF[11:]}.<br>
Asset PEN-L3-CAP01 &middot; Twistwell TW-18 &middot; planned rate
{S.LINE3_CASES_PER_HOUR:,} cases per hour</span></div>""", unsafe_allow_html=True)


def restart_card() -> None:
    st.markdown("""<div class="card" style="border-color:#0f9d8a;background:#f2fbf8">
<b>✅ 01:50, Friday 15 May</b>: Line 3 back up after the in-place bearing rebuild and new chuck
inserts on heads 7 and 12. Gearbox vibration 1.8 mm/s.<br>
<span class="src">11.5 hours down in total. Continued in Episode 4: The Friday Report</span></div>""",
                unsafe_allow_html=True)


left, right = st.columns([3, 2], gap="large")

with left:
    ui.chat_column(intro=intro, start_label="Diagnose the Line 3 breakdown",
                   demo_prompt=DEMO_PROMPT,
                   placeholder="Ask a follow-up, for example: what if the gear teeth are damaged?",
                   build_agent=build_agent, labels=TOOL_LABELS, running="Diagnosing the breakdown...",
                   done="Done. Plan is waiting for approval.", user_avatar=TECH_AVATAR)

with right:
    t_rep, t_src, t_sen, t_ph, t_ev, t_log = st.tabs(
        ["🔧 Repair plan", "🛒 Sourcing", "📈 Sensors", "📷 Photos", "🔎 Evidence", "🗄️ Query log"])

    # ---------------- gate 1: technician approves the repair path
    with t_rep:
        if not plan:
            st.info("No plan yet. The assistant saves the diagnosis and repair options here.")
        else:
            rep = plan["repair"]
            done = rep["status"] == "APPROVED"
            pill = "pill-released" if done else "pill-pending"
            st.markdown(f"**{plan['work_order']}** <span class='pill {pill}'>"
                        f"{'REPAIR APPROVED' if done else 'PENDING TECHNICIAN'}</span>",
                        unsafe_allow_html=True)
            st.markdown(plan["diagnosis_summary"])
            st.markdown("**Likely causes (ranked by the assistant)**")
            st.dataframe(pd.DataFrame(plan["ranked_causes"]), hide_index=True, width="stretch")
            st.markdown("**Repair options**")
            opts = pd.DataFrame(plan["repair_options"])
            st.dataframe(opts[["option", "name", "restart_eta", "cases_lost_at_planned_rate", "risk"]],
                         hide_index=True, width="stretch")
            letters = list(opts.option)
            choice = st.radio("Repair path", letters,
                              index=letters.index(plan["recommended_option"]),
                              format_func=lambda o: f"{o}: {opts.set_index('option').loc[o, 'name']}"
                              + ("  (recommended)" if o == plan["recommended_option"] else ""),
                              disabled=done)
            with st.expander("Checks for the technician", expanded=not done):
                for i, c in enumerate(plan["technician_checks"], 1):
                    st.markdown(f"{i}. {c}")
            if done:
                st.success(f"Approved by {rep['approved_by']}: option {rep['option']}. "
                           f"Restart ETA {rep['restart_eta']}.")
                if act2:
                    restart_card()
            else:
                notes = st.text_area("Technician notes", "", height=70)
                ok = st.checkbox("I checked the drain plug and the evidence. Proceed with this path.")
                if st.button("🔧 Approve repair plan", type="primary", disabled=not ok, width="stretch"):
                    maintenance.approve_repair(choice, TECH, notes)
                    st.rerun()

    # ---------------- gate 2 and 3: buyer sends RFQ + transfer, then approves the PO
    with t_src:
        if not plan:
            st.info("No sourcing plan yet.")
        else:
            rfq, tr, pur = plan["rfq"], plan["transfer"], plan["purchase"]
            st.markdown("**1. Restore a regional spare: transfer**")
            st.markdown(f"Move gearbox **{tr['item_id']}** from **Chonburi** to **Penang** as the "
                        f"standby: {tr['mode']}, about {tr['hours']} h, USD {tr['cost_usd']:,}.")
            st.markdown("**2. RFQ to replace Chonburi's spare**")
            st.markdown("Recipients: " + ", ".join(f"`{s}`" for s in rfq["suppliers"]))
            for x in rfq["excluded"]:
                st.warning(f"Excluded `{x['supplier_id']}`: {x['reason']}")
            if rfq["status"] != "SENT":
                email = st.text_area("RFQ email (edit before sending)", rfq["email"], height=200)
                approve_tr = st.checkbox("Approve the Chonburi to Penang transfer", value=True)
                ready = plan["repair"]["status"] == "APPROVED"
                if not ready:
                    st.caption("Waiting for the technician to approve the repair path.")
                if st.button("📨 Send RFQ", type="primary", disabled=not ready, width="stretch"):
                    maintenance.send_rfq(BUYER, email, approve_tr)
                    st.rerun()
            else:
                st.success(f"RFQ sent by {rfq['sent_by']}."
                           + (f" Transfer {tr['transfer_id']} approved." if tr.get("transfer_id") else ""))
                st.markdown(f"**3. Bids received** (as of {S.EP3_BIDS_AT})")
                bids = fetch("supplier_bids", _log=False)
                bids = bids[bids.supplier_id.isin(rfq["suppliers"])]
                st.dataframe(bids[["bid_id", "supplier_id", "offer", "price_usd", "expedite_usd",
                                   "freight_usd", "lead_time_days", "warranty_months"]],
                             hide_index=True, width="stretch")
                if pur["status"] == "NOT_STARTED":
                    if st.button("🤖 Ask the assistant to compare the bids", type="primary",
                                 width="stretch"):
                        ss = st.session_state
                        ss.queued = (BIDS_PROMPT, BUYER_AVATAR)
                        st.rerun()
                elif pur["status"] == "PENDING_BUYER":
                    st.info(f"**Recommended: {pur['recommended_bid']}.** {pur['reason']}")
                    if pur.get("optional_second_bid"):
                        st.caption(f"Optional: {pur['optional_second_bid']}. {pur.get('optional_reason') or ''}")
                    sup = fetch("suppliers", _log=False).set_index("supplier_id")
                    allowed = [b for b in bids.itertuples() if sup.loc[b.supplier_id, "status"] != "Not qualified"]
                    ids = [b.bid_id for b in allowed]
                    pick = st.radio("Bid to award", ids,
                                    index=ids.index(pur["recommended_bid"]) if pur["recommended_bid"] in ids else 0,
                                    format_func=lambda b: f"{b} · {bids.set_index('bid_id').loc[b, 'supplier_id']}")
                    ok = st.checkbox("I reviewed the bids against PUR-POL-003.")
                    if st.button("🛒 Approve purchase order", type="primary", disabled=not ok,
                                 width="stretch"):
                        maintenance.approve_purchase(BUYER, pick)
                        st.rerun()
                else:
                    st.success(f"**{pur['po_id']}** approved by {pur['approved_by']}: "
                               f"{pur['supplier_id']}, USD {pur['total_usd']:,}, ship to {pur['ship_to']}.")
                    st.caption("ERP write-back queued for the PO and the transfer "
                               "(an approval-gated AWS Step Functions workflow in AWS mode; "
                               "a local record in this build).")
                    restart_card()
            with st.expander("Audit trail"):
                st.json(plan["history"])

    with t_sen:
        st.markdown("**Capper gearbox before the trip (15-min averages)**")
        st.line_chart(maintenance.telemetry_frame(), height=260,
                      color=["#142d50", "#f0ad4e", "#d9534f"])
        st.caption("Bearing defect band is scaled x5 to share the axis. No readings after the "
                   f"{S.FAILURE_TIME[11:]} trip.")

    with t_ph:
        photos = pd.read_csv(SETTINGS.data_dir / "ops" / "inspection_photos.csv")
        for r in photos[photos.category == "maintenance"].itertuples():
            st.image(str(SETTINGS.data_dir / r.file), caption=f"{r.photo_id} · {r.taken_at} · {r.note}")

    with t_ev:
        ui.evidence_tab()

    with t_log:
        ui.query_log_tab()
