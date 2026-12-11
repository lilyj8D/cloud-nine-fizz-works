"""Shared Streamlit pieces for every episode: banner, sidebar, chat with streaming agent,
evidence and query-log tabs."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Callable

import pandas as pd
import streamlit as st

from cloudnine.config import SETTINGS
from cloudnine.data_access import QUERY_LOG

NAVY, TEAL = "#142d50", "#0f9d8a"
EPISODES = ["The RFQ", "The Rejects", "Line Down", "The Friday Report"]
ASSISTANT_AVATAR = "🫧"

CSS = f"""
<style>
  /* Streamlit's fixed top bar is about 3.75rem tall; start content below it. */
  .block-container {{padding-top: 4.5rem;}}
  .bc-banner {{background:{NAVY}; color:white; padding:16px 22px; border-radius:12px;
              display:flex; justify-content:space-between; align-items:center; margin-bottom:12px}}
  .bc-title {{margin:0 0 4px 0; font-size:1.4rem; font-weight:700; color:white; line-height:1.3}}
  .bc-banner span {{opacity:.85; font-size:.9rem}}
  .pill {{display:inline-block; padding:2px 10px; border-radius:12px; font-size:.75rem;
          font-weight:600; margin-left:6px}}
  .pill-demo {{background:#fff3cd; color:#7a5b00}}
  .pill-pending {{background:#fde2b8; color:#8a4b00}}
  .pill-released {{background:#d1f2e6; color:#0b6b52}}
  .pill-time {{background:#dbe7f7; color:{NAVY}}}
  .card {{border:1px solid #e3e8ef; border-radius:10px; padding:12px 16px; background:#fafcff}}
  .src {{font-size:.78rem; color:#4a5a70}}
</style>"""


def page(title: str, subtitle: str, page_title: str, clock: str | None = None) -> None:
    """Banner and session defaults. `clock` is the story time shown in the banner."""
    st.set_page_config(page_title=f"Cloud Nine | {page_title}", page_icon=ASSISTANT_AVATAR,
                       layout="wide")
    time_pill = f'<span class="pill pill-time">🕘 {clock}</span>' if clock else ""
    st.markdown(CSS + f"""
<div class="bc-banner">
  <div><div class="bc-title">Cloud Nine Fizz Works &middot; {title}</div>
  <span>{subtitle} &middot; Claude on Amazon Bedrock</span></div>
  <div>{time_pill}<span class="pill pill-demo">FICTIONAL DEMO DATA</span></div>
</div>""", unsafe_allow_html=True)
    ss = st.session_state
    ss.setdefault("chat", [])
    ss.setdefault("evidence", [])
    ss.setdefault("agent", None)
    ss.setdefault("error", None)


def sidebar(persona: str, episode: int, reset_files: list[Path], extra: str = "") -> None:
    ss = st.session_state
    with st.sidebar:
        st.markdown("### Runs in your AWS account")
        st.markdown(f"""
- **Model:** Claude on Amazon Bedrock  
  `{SETTINGS.model_id}`
- **Region:** `{SETTINGS.region}`
- **ERP and plant data:** {"Amazon Athena over S3" if SETTINGS.data_mode == "aws" else "Local CSV (DuckDB)"}
- **Documents:** {"Bedrock Knowledge Base" if SETTINGS.docs_mode == "kb" else "Local search"}
- **Guardrail:** {"On" if SETTINGS.guardrail_id else "Off"}
- **Agent framework:** Strands Agents
{extra}""")
        st.markdown("### Persona")
        st.markdown(persona)
        st.markdown("### Series")
        st.markdown("\n".join(f"{i}. **{n}** (this demo)" if i == episode else f"{i}. {n}"
                              for i, n in enumerate(EPISODES, 1)))
        if st.button("Reset demo", width="stretch"):
            for p in reset_files:
                if p.exists():
                    p.unlink()
            for k in ("chat", "evidence", "agent", "error", "retry", "queued"):
                ss.pop(k, None)
            st.rerun()


def _error_hint(msg: str) -> str:
    m = msg.lower()
    if "credentials" in m or "expired" in m or "security token" in m:
        return ("AWS credentials are missing or expired. Paste fresh temporary AWS credentials into the "
                "terminal, then restart the app from that same terminal.")
    if "accessdenied" in m or "not authorized" in m:
        return "Bedrock denied the call. Check Claude model access in the Bedrock console and the role's permissions."
    if "model identifier" in m or "model id" in m or "resourcenotfound" in m:
        return "The model ID may be wrong for this region. Run scripts/check_bedrock.py."
    if "validation" in m:
        return "Bedrock rejected a request setting. The details are below."
    return "Run scripts/check_bedrock.py in the terminal for details."


def _tool_result_payload(block: dict):
    for c in block.get("content", []):
        if "json" in c:
            return c["json"]
        if "text" in c:
            try:
                return json.loads(c["text"])
            except (ValueError, TypeError):
                return c["text"]
    return None


def _collect_evidence(messages: list[dict], start: int, labels: dict) -> list[dict]:
    uses, out = {}, []
    for m in messages[start:]:
        for b in m.get("content", []):
            if "toolUse" in b:
                u = b["toolUse"]
                uses[u["toolUseId"]] = u
            elif "toolResult" in b:
                r = b["toolResult"]
                u = uses.get(r["toolUseId"], {})
                out.append({"name": u.get("name", "?"), "label": labels.get(u.get("name"), ""),
                            "input": u.get("input", {}), "status": r.get("status"),
                            "output": _tool_result_payload(r)})
    return out


def _run_agent(prompt: str, chat_box, build_agent: Callable, labels: dict,
               running: str, done: str) -> None:
    ss = st.session_state
    if ss.agent is None:
        ss.agent = build_agent(callback_handler=None)
    agent = ss.agent
    start = len(agent.messages)
    with chat_box:
        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            status = st.status(running, expanded=True)
            text_ph = st.empty()

    async def go():
        buf, seen = "", set()
        async for ev in agent.stream_async(prompt):
            if "data" in ev:
                buf += ev["data"]
                text_ph.markdown(buf)
            tu = ev.get("current_tool_use") or {}
            tid = tu.get("toolUseId")
            if tid and tid not in seen and tu.get("name"):
                seen.add(tid)
                status.write(f"✅ {labels.get(tu['name'], tu['name'])}")
                buf += "\n\n"
        return buf

    try:
        asyncio.run(go())
        status.update(label=done, state="complete", expanded=False)
    except Exception as e:  # keep the error on screen after the rerun
        status.update(label="Something went wrong", state="error")
        ss.error = f"{type(e).__name__}: {e}"
        ss.agent = None  # start clean on the next try
        return
    final = "".join(c.get("text", "") for c in agent.messages[-1].get("content", []))
    ss.chat.append({"role": "assistant", "text": final})
    ss.evidence.extend(_collect_evidence(agent.messages, start, labels))


def chat_column(*, intro: Callable[[], None], start_label: str, demo_prompt: str,
                placeholder: str, build_agent: Callable, labels: dict, running: str,
                done: str, user_avatar: str) -> None:
    ss = st.session_state
    st.markdown("#### Assistant")
    chat_box = st.container()
    with chat_box:
        if not ss.chat:
            intro()
            st.write("")
        for m in ss.chat:
            av = ASSISTANT_AVATAR if m["role"] == "assistant" else m.get("avatar", user_avatar)
            with st.chat_message(m["role"], avatar=av):
                st.markdown(m["text"])

    if ss.error:
        st.error(f"**The assistant couldn't finish.** {_error_hint(ss.error)}\n\n`{ss.error}`")
        if st.button("Try again"):
            last = next((m["text"] for m in reversed(ss.chat) if m["role"] == "user"), demo_prompt)
            ss.chat, ss.error = [], None
            ss.retry = last
            st.rerun()

    starter = ss.pop("retry", None)
    avatar = user_avatar
    queued = ss.pop("queued", None)  # (prompt, avatar) sent by a button elsewhere on the page
    if queued and not starter:
        starter, avatar = queued
    if not ss.chat and not ss.error and not starter:
        if st.button(start_label, type="primary"):
            starter = demo_prompt
    typed = st.chat_input(placeholder)
    prompt = starter or typed
    if prompt:
        ss.chat.append({"role": "user", "text": prompt, "avatar": avatar})
        with chat_box:
            with st.chat_message("user", avatar=avatar):
                st.markdown(prompt)
        _run_agent(prompt, chat_box, build_agent, labels, running, done)
        st.rerun()


def evidence_tab() -> None:
    ss = st.session_state
    if not ss.evidence:
        st.caption("Every tool call the assistant makes appears here with its inputs and results.")
    for i, e in enumerate(ss.evidence, 1):
        with st.expander(f"{i}. {e['label'] or e['name']}  ·  `{e['name']}`"):
            st.markdown("**Input**")
            st.json(e["input"], expanded=False)
            st.markdown("**Result**")
            out = e["output"]
            if isinstance(out, dict) and out.get("sources"):
                st.markdown("<div class='src'>Sources: " + "; ".join(map(str, out["sources"]))
                            + "</div>", unsafe_allow_html=True)
            st.json(out, expanded=False)


def query_log_tab() -> None:
    if QUERY_LOG:
        st.dataframe(pd.DataFrame(QUERY_LOG[::-1]), hide_index=True, width="stretch")
    else:
        st.caption("SQL sent to DuckDB (local) or Amazon Athena (AWS mode) appears here.")
