# Episode 4: The Friday Report

[README](../../README.md) | [Architecture](../ARCHITECTURE.md) | [Previous](../episodes/03-line-down.md)

**Problem.** Plant managers spend Friday evenings stitching production, downtime, quality and
purchasing data into a report. The cost of downtime is usually a guess, and overtime gets
approved by reflex.

**What the assistant does.** Compiles output against target for every line, compares each with
a normal week, breaks down downtime, and costs the week in two parts: cash cost, and lost
capacity at contribution margin. It checks whether the running job can still finish on time
without overtime, reads the action register, checks forward risks for the next big order, and
drafts the report.

**What the data is built to show.**
- The plant ran at about 97% against 99% normal. Line 3 is the outlier, at about 91% against
  98.6%.
- The cost splits into about USD 8,000 of cash and about USD 10,300 of lost capacity. A
  USD 17,750 spare gearbox is inventory, not a cost of the week.
- The running job needs about 95% attainment against 98.6% normal, so the proposed Saturday
  overtime is not needed.
- Open actions and the launch risk for the Episode 1 order are listed.

**Approval.** The plant manager edits the summary, picks the overtime decision and sends the
report. A KPI dataset is written for the dashboard.

```mermaid
flowchart LR
  ASK["Report due"] --> AG["Reporting agent"]
  AG --> T1["get_production_summary + get_line_daily"]
  AG --> T2["get_downtime_breakdown"]
  AG --> T3["cost_of_the_week: cash vs lost capacity"]
  AG --> T4["check_job_recovery"]
  AG --> T5["get_action_register + get_order_risks"]
  AG --> DR["save_weekly_report"]
  DR --> GATE{{"Plant manager sends"}}
  GATE --> PDF["Report PDF"]
  GATE --> KPI["KPI CSV for Amazon Quick"]
```

Tools (10): `get_current_time`, `get_production_summary`, `get_line_daily`,
`get_downtime_breakdown`, `cost_of_the_week`, `check_job_recovery`, `get_action_register`,
`get_order_risks`, `search_documents`, `save_weekly_report`.

## Run this episode

- Story time: Friday 15 May 2026, 22:30.
- Click **Draft this week's report**. In the **Report** tab, edit the summary, choose the overtime decision and send. The **Dashboard** tab exports the KPI dataset as CSV.
- Start the app: `streamlit run app/ep4_report_app.py`
- Or dry-run in the terminal: `python -m scripts.run_ep4`
- Click **Reset demo** in the sidebar before each run.

Setup steps are in [Run it yourself](../RUN_IT.md).
