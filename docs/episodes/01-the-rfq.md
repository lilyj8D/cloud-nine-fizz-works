# Episode 1: The RFQ

[README](../../README.md) | [Architecture](../ARCHITECTURE.md) | [Next](../episodes/02-the-rejects.md)

**Problem.** Estimators quote from standard assumptions, but multi-flavor sparkling jobs keep
running over estimate. Missing customer details turn into disputes later.

**What the assistant does.** Reads the RFQ email and PDF spec, checks them against the quote
checklist, lists what is missing or conflicting, finds similar past jobs and how their actual cost
compared with the estimate, applies the changeover rules, checks line capacity week by week,
prices the job at the standard and at the adjusted cost, and drafts the quote and a clarification
email.

**What the data is built to show.**
- Five missing inputs, and a conflict (email says delivered, the spec says ex-works).
- Similar past jobs ran about 4% over estimate, and a quoted 17% margin became about 14%.
- Changeovers take 0.81 h on average against the 0.5 h standard. Black Cherry and the switch
  back to unflavored need an extended rinse.
- Line 3 is about 83 hours short in August. Line 5 can take the overflow.
- Quoting at the standard would leave margin around 13.5%, below the company floor.

**Approval.** The estimator moves a margin slider, edits the email, ticks the review box and
releases the quote, which writes a PDF quote letter.

```mermaid
flowchart LR
  RFQ["RFQ email + spec PDF"] --> AG["Estimating agent"]
  AG --> T1["read_rfq"]
  AG --> T2["search_documents: checklist, guidelines"]
  AG --> T3["find_similar_jobs: est vs actual by cost bucket"]
  AG --> T4["get_changeover_plan"]
  AG --> T5["check_line_capacity"]
  AG --> T6["calculate_quote: standard and adjusted"]
  AG --> DR["save_quote_draft"]
  DR --> GATE{{"Estimator releases"}}
  GATE --> PDF["Quote letter PDF"]
```

Tools (10): `list_inbox`, `read_rfq`, `search_documents`, `find_customer`, `get_customer`,
`find_similar_jobs`, `get_changeover_plan`, `check_line_capacity`, `calculate_quote`,
`save_quote_draft`.

## Run this episode

- Story time: Monday 11 May 2026, 08:12, when the RFQ arrives.
- Click **Prepare a draft quote**. When it finishes, open **Draft quote**, move the margin slider, edit the email, tick the review box and click **Release quote**.
- Start the app: `streamlit run app/ep1_quote_app.py`
- Or dry-run in the terminal: `python -m scripts.run_ep1`
- Click **Reset demo** in the sidebar before each run.

Setup steps are in [Run it yourself](../RUN_IT.md).
