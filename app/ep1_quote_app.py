"""Episode 1 UI: Cloud Nine estimating assistant with an approval gate.

    streamlit run app/ep1_quote_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import ui_common as ui  # noqa: E402
from cloudnine import quoting  # noqa: E402
from cloudnine.config import SETTINGS  # noqa: E402
from cloudnine.ep1_agent import DEMO_PROMPT, TOOL_LABELS, build_agent  # noqa: E402

RFQ_ID = "LBM-RFQ-2026-031"

ui.page("Estimating Assistant", "Episode 1: Quote a new job", "Estimating Assistant")
ui.sidebar("**Mei Lin Tan**, Estimator, Penang plant (Malaysia)", 1,
           [SETTINGS.out_dir / "quotes" / f"{RFQ_ID}.json"])


def intro() -> None:
    rfq = quoting.read_rfq(RFQ_ID)
    hdr = "\n".join(rfq["email"].splitlines()[:4])
    st.markdown(f"""<div class="card"><b>📥 New RFQ in the inbox</b><br>
<pre style="white-space:pre-wrap;font-size:.8rem;margin:6px 0 0 0">{hdr}</pre></div>""",
                unsafe_allow_html=True)


left, right = st.columns([3, 2], gap="large")

with left:
    ui.chat_column(intro=intro, start_label=f"Prepare a draft quote for {RFQ_ID}",
                   demo_prompt=DEMO_PROMPT,
                   placeholder="Ask a follow-up, for example: what if we hold 16% margin?",
                   build_agent=build_agent, labels=TOOL_LABELS, running="Working on the RFQ...",
                   done="Done. Draft is waiting for your approval.", user_avatar="👩‍💼")

with right:
    tab_draft, tab_ev, tab_rfq, tab_log = st.tabs(
        ["🧾 Draft quote", "🔎 Evidence", "📄 RFQ documents", "🗄️ Query log"])

    # ---------------- approval gate
    with tab_draft:
        d = quoting.load_draft(RFQ_ID)
        if not d:
            st.info("No draft yet. The assistant saves one here for your approval.")
        else:
            released = d["status"] == "RELEASED"
            pill = "pill-released" if released else "pill-pending"
            st.markdown(f"**{d['quote_id']}** <span class='pill {pill}'>{d['status'].replace('_', ' ')}</span>",
                        unsafe_allow_html=True)
            c = d["calculation"]
            margin = st.slider("Margin %", 10.0, 25.0, float(c["inputs"]["margin_pct"]), 0.5,
                               disabled=released)
            live = quoting.calculate_quote(**{**c["inputs"], "margin_pct": margin})
            m1, m2, m3 = st.columns(3)
            m1.metric("Price / case", f"${live['price_per_case']:.2f}")
            m2.metric("Contract value", f"${live['contract_value'] / 1e6:.2f}M")
            m3.metric("Cost / case", f"${live['total_cost_per_case']:.2f}")
            if margin < 14:
                st.warning("Below the 14% floor for grocery private label. Needs VP Commercial approval (EST-GL-002).")
            cmp_ = live["comparison_to_standard_estimate"]
            st.caption(f"Quoting at the plain estimating standard (${cmp_['standard_price_per_case']:.2f}/case) "
                       f"would leave about ${cmp_['margin_dollars_at_risk_if_standard']:,.0f} of cost "
                       f"uncovered, for a realized margin near {cmp_['margin_if_quoted_at_standard_pct']}%.")

            st.markdown("**Line plan**")
            st.dataframe(pd.DataFrame(live["line_plan"])[["line_id", "cases", "oee", "run_hours",
                                                          "changeover_total_hours"]],
                         hide_index=True, width="stretch")
            st.markdown("**Cost per case by bucket**")
            st.bar_chart(pd.Series(live["cost_per_case_by_bucket"], name="$/case"), horizontal=True,
                         color=ui.TEAL, height=260)

            with st.expander("Assumptions", expanded=False):
                for a in d["assumptions"]:
                    st.markdown(f"- {a}")
            with st.expander("Open questions for the customer", expanded=True):
                for q in d["open_questions"]:
                    st.markdown(f"- {q}")
            with st.expander("Risk notes"):
                for r in d["risk_notes"]:
                    st.markdown(f"- {r}")
            email = st.text_area("Clarification email (edit before sending)", d["clarification_email"],
                                 height=180, disabled=released)

            if released:
                st.success(f"Released by {d['released_by']} at {d['released_at']}.")
                letter = SETTINGS.out_dir / "quotes" / f"{d['quote_id']}_Quote_Letter.pdf"
                if letter.exists():
                    st.download_button("Download quote letter (PDF)", letter.read_bytes(),
                                       file_name=letter.name, mime="application/pdf")
            else:
                ok = st.checkbox("I reviewed the assumptions, open questions and price build.")
                b1, b2 = st.columns(2)
                if b1.button("✅ Release quote", type="primary", disabled=not ok,
                             width="stretch"):
                    quoting.release_quote(RFQ_ID, "Mei Lin Tan", margin, email)
                    st.rerun()
                if b2.button("↩️ Send back", width="stretch"):
                    st.toast("Tell the assistant what to change in the chat.")
            with st.expander("Audit trail"):
                st.json(d["history"])

    with tab_ev:
        ui.evidence_tab()

    with tab_rfq:
        rfq = quoting.read_rfq(RFQ_ID)
        st.markdown("**Email**")
        st.code(rfq["email"], language=None)
        st.markdown("**Spec sheet**")
        st.markdown(rfq["spec_sheet"])
        pdf = next((SETTINGS.data_dir / "inbox" / RFQ_ID).glob("*.pdf"), None)
        if pdf:
            st.download_button("Download spec sheet PDF", pdf.read_bytes(), file_name=pdf.name,
                               mime="application/pdf")

    with tab_log:
        ui.query_log_tab()
