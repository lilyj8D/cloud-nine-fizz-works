# Episode 2: The Rejects

[README](../../README.md) | [Architecture](../ARCHITECTURE.md) | [Previous](../episodes/01-the-rfq.md) | [Next](../episodes/03-line-down.md)

**Problem.** Quality engineers spend hours pulling inspection data and past NCRs and CAPAs before
they can start a root-cause analysis. Lessons from old cases get lost, and a quality signal that
is really an equipment warning gets treated as a quality-only issue.

**What the assistant does.** It reads this week's torque inspection results and compares the
flagged heads with the rest, checks whether a new closure lot explains it, pulls the capper's
maintenance history, searches past cases, looks at the reject photos, reads the gearbox
condition, sizes the product to hold under the containment rule, and drafts the NCR and CAPA.

**What the data is built to show.**
- It is two capper heads (7 and 12) rising from about 0.3% to about 9-10% rejects. The other 16
  stay at 0.3%.
- A new closure lot is a red herring: it feeds all 18 heads.
- An operator raised the clutch on both heads to keep running, and a preventive-maintenance task
  had been deferred.
- The reject photos show slip marks. A 2024 CAPA nobody remembered describes the same pattern
  and what followed: gearbox overload.
- The gearbox vibration is already near its alarm limit. The assistant flags the equipment risk.

**Approval.** The quality engineer confirms the root cause, edits the actions and signs the
NCR/CAPA. Signing raises an urgent maintenance request.

```mermaid
flowchart LR
  AL["Torque alert"] --> AG["Quality agent"]
  AG --> T1["get_inspection_summary + compare_heads"]
  AG --> T2["get_closure_lots"]
  AG --> T3["get_maintenance_records"]
  AG --> T4["search_documents: SOP, past CAPAs, manual"]
  AG --> T5["view_inspection_photo (image to Claude)"]
  AG --> T6["get_asset_condition"]
  AG --> T7["estimate_suspect_product"]
  AG --> DR["save_capa_draft"]
  DR --> GATE{{"Quality engineer signs"}}
  GATE --> OUT["NCR/CAPA report PDF + maintenance request"]
```

Tools (11): `get_current_time`, `get_inspection_summary`, `compare_heads`, `search_documents`,
`get_closure_lots`, `get_maintenance_records`, `list_inspection_photos`,
`view_inspection_photo`, `get_asset_condition`, `estimate_suspect_product`, `save_capa_draft`.

## Run this episode

- Story time: Thursday 14 May 2026, 09:00. Tools cannot see anything after that.
- Click **Investigate the torque rejects on Line 3**. Look at the **Inspection** and **Photos** tabs while it runs. Open **NCR / CAPA**, confirm the root cause and sign.
- Start the app: `streamlit run app/ep2_quality_app.py`
- Or dry-run in the terminal: `python -m scripts.run_ep2`
- Click **Reset demo** in the sidebar before each run.

Setup steps are in [Run it yourself](../RUN_IT.md).
