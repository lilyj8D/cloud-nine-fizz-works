"""Episode 4 UI: The Friday Report. Plant manager reviews, edits and sends.

    streamlit run app/ep4_report_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import ui_common as ui  # noqa: E402
from cloudnine import reporting  # noqa: E402
from cloudnine.config import SETTINGS  # noqa: E402
from cloudnine.ep4_agent import DEMO_PROMPT, TOOL_LABELS, build_agent  # noqa: E402
from generator import scenario as S  # noqa: E402

PM = S.PEOPLE["plant_manager"]
OUT = SETTINGS.out_dir / "ep4"

ui.page("Plant Reporting Assistant", "Episode 4: Report on production", "Friday Report",
        clock="Fri 15 May 2026, 22:30")
ui.sidebar(f"**{PM}**, Plant Manager, Penang (Malaysia)", 4,
           [OUT / f"weekly_report_PEN_2026-W20{s}" for s in (".json", ".md", ".pdf")]
           + [OUT / "quick_dataset_weekly_kpis.csv"])


def intro() -> None:
    st.markdown(f"""<div class="card"><b>🗓️ Weekly report due: Penang plant, week 20</b><br>
<span style="font-size:.85rem">{S.REPORT_WEEK[0]} to {S.REPORT_WEEK[1]} &middot; To: VP Operations, Asia<br>
This week: torque rejects on Line 3 (Tue), capper gearbox failure (Thu 14:20), restart (Fri 01:50).
Production has proposed two Saturday recovery shifts.</span></div>""", unsafe_allow_html=True)


left, right = st.columns([3, 2], gap="large")

with left:
    ui.chat_column(intro=intro, start_label="Draft this week's report",
                   demo_prompt=DEMO_PROMPT,
                   placeholder="Ask a follow-up, for example: how does Line 3 compare with last month?",
                   build_agent=build_agent, labels=TOOL_LABELS, running="Compiling the week...",
                   done="Done. Report draft is waiting for your review.", user_avatar="👩‍💼")

with right:
    t_dash, t_rep, t_ev, t_log = st.tabs(["📊 Dashboard", "📝 Report", "🔎 Evidence", "🗄️ Query log"])

    with t_dash:
        k = reporting.kpi_frame()
        wk = k.groupby("line_id")[["planned_cases", "actual_cases", "downtime_min", "scrap_units"]].sum()
        l3 = wk.loc["PEN-L3"]
        m1, m2, m3 = st.columns(3)
        m1.metric("Plant attainment", f"{wk.actual_cases.sum() / wk.planned_cases.sum() * 100:.1f}%")
        m2.metric("Line 3 attainment", f"{l3.actual_cases / l3.planned_cases * 100:.1f}%")
        m3.metric("Line 3 downtime", f"{l3.downtime_min / 60:.1f} h")
        st.markdown("**Line 3: planned vs actual cases by day**")
        d3 = k[k.line_id == "PEN-L3"].set_index("prod_date")[["planned_cases", "actual_cases"]]
        st.bar_chart(d3, stack=False, height=220, color=["#c9d6e3", "#142d50"])
        st.markdown("**Attainment by line this week (%)**")
        st.bar_chart((wk.actual_cases / wk.planned_cases * 100).rename("attainment %"),
                     height=200, color=ui.TEAL)
        st.caption("Dashboard preview. In AWS mode the same weekly KPI dataset feeds an Amazon "
                   "Quick dashboard, where the VP can ask follow-up questions in plain language.")
        csv = OUT / "quick_dataset_weekly_kpis.csv"
        if csv.exists():
            st.download_button("Download the KPI dataset (CSV for Amazon Quick)", csv.read_bytes(),
                               file_name=csv.name, mime="text/csv")

    # ---------------- approval gate
    with t_rep:
        r = reporting.load_report()
        if not r:
            st.info("No draft yet. The assistant saves the report here for your review.")
        else:
            sent = r["status"] == "SENT"
            pill = "pill-released" if sent else "pill-pending"
            st.markdown(f"**{r['report_id']}** <span class='pill {pill}'>{r['status']}</span> "
                        f"&middot; To: {r['to']}", unsafe_allow_html=True)
            c, j = r["cost"], r["job_recovery"]
            m1, m2, m3 = st.columns(3)
            m1.metric("Cash cost", f"${c['cash_total_usd']:,}")
            m2.metric("Lost capacity", f"${c['lost_capacity']['value_usd']:,}",
                      help=c["lost_capacity"]["note"])
            m3.metric("Attainment needed", f"{j['attainment_needed_pct']}%",
                      delta=f"normal {j['baseline_attainment_pct']}%", delta_color="off")
            headline = st.text_input("Headline", r["headline"], disabled=sent)
            summary = st.text_area("Executive summary (edit before sending)", r["exec_summary"],
                                   height=220, disabled=sent)
            st.caption(f"{len(summary.split())} words")
            with st.expander("Cost build (USD)"):
                st.dataframe(pd.Series(c["cash_costs_usd"], name="USD"), width="stretch")
                st.caption(f"Spare gearbox PO USD {c['not_expensed']['spare_gearbox_po_usd']:,} is "
                           "inventory, not a cost of the week.")
            with st.expander("What happened"):
                for x in r["what_happened"]:
                    st.markdown(f"- {x}")
            with st.expander("Actions and risks"):
                for x in r["actions_summary"] + r["risks"]:
                    st.markdown(f"- {x}")
            asks = st.text_area("Decisions needed (one per line)", "\n".join(r["asks"]), height=110,
                                disabled=sent)
            ot = st.radio("Saturday recovery shifts on Line 3",
                          ["Not approved: job on track at normal attainment",
                           "Approve one shift (16 May) as a buffer", "Approve both shifts"],
                          index=0 if j["on_track_without_overtime"] else 2, disabled=sent)
            st.caption(f"One shift costs about ${c['saturday_shift_cost_usd']:,} and adds "
                       f"{j['one_saturday_shift_adds_cases']:,} cases.")
            if sent:
                st.success(f"Sent by {r['sent_by']} at {r['sent_at']}. Overtime: {r['overtime_decision']}")
                pdf = OUT / "weekly_report_PEN_2026-W20.pdf"
                if pdf.exists():
                    st.download_button("Download the report (PDF)", pdf.read_bytes(),
                                       file_name=pdf.name, mime="application/pdf")
                st.markdown("""<div class="card" style="border-color:#0f9d8a;background:#f2fbf8">
<b>🏁 End of the week.</b> One fictional plant, five days, four Claude skills on Amazon Bedrock:
a quote, a CAPA, a repair and a sourcing decision, and this report. People approved every step.</div>""",
                            unsafe_allow_html=True)
            else:
                ok = st.checkbox("I reviewed the numbers, the summary and the asks.")
                if st.button("📤 Send to VP Operations", type="primary", disabled=not ok,
                             width="stretch"):
                    reporting.send_report(PM, headline, summary,
                                          [a.strip() for a in asks.splitlines() if a.strip()], ot)
                    st.rerun()
            with st.expander("Audit trail"):
                st.json(r["history"])

    with t_ev:
        ui.evidence_tab()

    with t_log:
        ui.query_log_tab()
