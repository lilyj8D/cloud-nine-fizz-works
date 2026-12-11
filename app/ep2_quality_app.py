"""Episode 2 UI: Cloud Nine quality assistant with an NCR/CAPA sign-off gate.

    streamlit run app/ep2_quality_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import ui_common as ui  # noqa: E402
from cloudnine import quality  # noqa: E402
from cloudnine.config import SETTINGS  # noqa: E402
from cloudnine.ep2_agent import DEMO_PROMPT, TOOL_LABELS, build_agent  # noqa: E402
from generator import scenario as S  # noqa: E402

REVIEWER = S.PEOPLE["quality_engineer"]
CAPA_DIR = SETTINGS.out_dir / "capa"

ui.page("Quality Assistant", "Episode 2: Investigate a failed inspection", "Quality Assistant",
        clock="Thu 14 May 2026, 09:00")
ui.sidebar(f"**{REVIEWER}**, Quality Engineer, Penang plant (Malaysia)", 2,
           [CAPA_DIR / f"{S.NEW_CAPA_ID}{s}" for s in (".json", "_Report.md", "_Report.pdf")])


def intro() -> None:
    a = quality.alert_snapshot()
    st.markdown(f"""<div class="card"><b>⚠️ Inline torque alert: PEN-L3 rotary capper</b><br>
<span style="font-size:.85rem">Low removal-torque rejects today: <b>{a['line_pct']}%</b> of the
line, <b>{a['heads_pct']}%</b> on heads 7 and 12. SOP-QA-012 limit: 1.0%.<br>
Asset PEN-L3-CAP01 &middot; Twistwell TW-18 &middot; 350 mL sparkling water</span></div>""",
                unsafe_allow_html=True)


left, right = st.columns([3, 2], gap="large")

with left:
    ui.chat_column(intro=intro, start_label="Investigate the torque rejects on Line 3",
                   demo_prompt=DEMO_PROMPT,
                   placeholder="Ask a follow-up, for example: could the closure lot explain this?",
                   build_agent=build_agent, labels=TOOL_LABELS,
                   running="Investigating the rejects...",
                   done="Done. NCR/CAPA draft is waiting for your sign-off.", user_avatar="👨‍🔬")

with right:
    tab_data, tab_photos, tab_capa, tab_ev, tab_log = st.tabs(
        ["📈 Inspection", "📷 Photos", "🧾 NCR / CAPA", "🔎 Evidence", "🗄️ Query log"])

    with tab_data:
        st.markdown("**Low-torque reject rate by hour (%)**")
        st.line_chart(quality.hourly_head_frame(), height=230,
                      color=["#d9534f", "#f0ad4e", "#8aa1b8"])
        st.caption("Heads 7 and 12 versus the other 16 heads. SOP-QA-012 flags a head above 1.0% in an hour.")
        st.markdown("**Capper gearbox vibration (mm/s RMS, 15-min average)**")
        st.line_chart(quality.vibration_frame(), height=200,
                      color=["#142d50", "#f0ad4e", "#d9534f"])
        st.caption("Limits from the Twistwell TW-18 service manual, section 3.")

    with tab_photos:
        photos = pd.read_csv(SETTINGS.data_dir / "ops" / "inspection_photos.csv").query("category == 'quality'")
        for r in photos.itertuples():
            st.image(str(SETTINGS.data_dir / r.file),
                     caption=f"{r.photo_id} · head {r.head} · {r.taken_at} · {r.note}")

    # ---------------- sign-off gate
    with tab_capa:
        d = quality.load_draft()
        if not d:
            st.info("No draft yet. The assistant saves the NCR/CAPA here for your sign-off.")
        else:
            signed = d["status"] == "SIGNED"
            pill = "pill-released" if signed else "pill-pending"
            st.markdown(f"**{d['ncr_id']} / {d['capa_id']}** "
                        f"<span class='pill {pill}'>{d['status'].replace('_', ' ')}</span><br>"
                        f"{d['title']}", unsafe_allow_html=True)
            s = d["suspect_product"]
            m1, m2, m3 = st.columns(3)
            m1.metric("Cases on hold", f"{s.get('cases_to_hold', 0):,}")
            m2.metric("Pallets", f"{s.get('pallets_to_hold', 0):,}")
            m3.metric("Bottles to audit", f"{s.get('audit_bottles', 0):,}")
            if s.get("suspect_window"):
                st.caption(f"Suspect window {s['suspect_window'][0]} to {s['suspect_window'][1]} "
                           f"(heads below {s['threshold_nm']} N·m, SOP-QA-012 section 4).")
            st.markdown("**Problem**")
            st.markdown(d["problem_statement"])
            st.warning(f"**Maintenance alert.** {d['maintenance_alert']}")

            st.markdown("**Likely causes (ranked by the assistant)**")
            st.dataframe(pd.DataFrame(d["ranked_causes"]), hide_index=True, width="stretch")
            causes = [c["cause"] for c in d["ranked_causes"]] + ["Not confirmed yet: needs more investigation"]
            confirmed = st.radio("Confirm the root cause", causes, index=0, disabled=signed)

            with st.expander("Containment"):
                for x in d["containment"]:
                    st.markdown(f"- {x}")
            st.markdown("**Corrective actions** (edit before signing)")
            ca = st.data_editor(pd.DataFrame(d["corrective_actions"]), num_rows="dynamic",
                                hide_index=True, width="stretch", disabled=signed, key="ca")
            st.markdown("**Preventive actions**")
            pa = st.data_editor(pd.DataFrame(d["preventive_actions"]), num_rows="dynamic",
                                hide_index=True, width="stretch", disabled=signed, key="pa")
            with st.expander("Similar past cases"):
                for x in d["similar_cases"]:
                    st.markdown(f"- {x}")

            if signed:
                st.success(f"Signed by {d['signed_by']} at {d['signed_at']}. "
                           f"Root cause: {d['confirmed_cause']}")
                if d.get("maintenance_request"):
                    mr = d["maintenance_request"]
                    st.info(f"Maintenance request **{mr['id']}** raised ({mr['priority']}) "
                            f"for the {mr['requested_window'][11:]} shift change.")
                rep = CAPA_DIR / f"{d['capa_id']}_Report.pdf"
                if rep.exists():
                    st.download_button("Download NCR/CAPA report (PDF)", rep.read_bytes(),
                                       file_name=rep.name, mime="application/pdf")
                st.markdown("""<div class="card" style="border-color:#d9534f;background:#fff5f5">
<b>🕑 14:20, Thursday 14 May</b>: PEN-L3 capper drive trip. Loud grinding from the main gearbox.
Line 3 is down.<br><span class="src">Continued in Episode 3: Line Down</span></div>""",
                            unsafe_allow_html=True)
            else:
                notes = st.text_area("Reviewer notes", "", height=80)
                raise_mr = st.checkbox(f"Raise an urgent maintenance request for the "
                                       f"{S.PLANNED_STOP[11:]} shift change", value=True)
                ok = st.checkbox("I reviewed the evidence, causes, containment and actions.")
                if st.button("✍️ Sign NCR/CAPA", type="primary", disabled=not ok, width="stretch"):
                    quality.sign_capa(REVIEWER, confirmed, notes, raise_mr,
                                      ca.fillna("").to_dict("records"),
                                      pa.fillna("").to_dict("records"))
                    st.rerun()
            with st.expander("Audit trail"):
                st.json(d["history"])

    with tab_ev:
        ui.evidence_tab()

    with tab_log:
        ui.query_log_tab()
