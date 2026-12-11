# Episode 3: Line Down

[README](../../README.md) | [Architecture](../ARCHITECTURE.md) | [Previous](../episodes/02-the-rejects.md) | [Next](../episodes/04-the-friday-report.md)

**Problem.** When a line is down, every hour costs output. Technicians dig through sensor data,
manuals and old work orders, and buyers are tempted by the fastest, cheapest supplier even when
it is not qualified.

**What the assistant does (two acts).**
- *Act 1, 15 minutes after the stop.* Reads the work order, the sensor timeline and the
  maintenance history, looks at a photo of the magnetic drain plug, separates the failed part
  from the root cause, compares repair paths, and checks parts across all plants. It then
  drafts a request for quotes for a replacement spare.
- *Act 2, the next morning.* Once the buyer sends the request, it compares the bids against the
  purchasing policy and recommends one.

**What the data is built to show.**
- Vibration crossed the alarm limit hours before the stop, and the earlier quality request had
  asked for an inspection at the next shift change.
- The drain plug shows fine paste and small flakes but no large chips: bearing failure with the
  gears intact, so a rebuild is allowed. The root cause is upstream, in the clutch overload.
- Rebuilding in place restarts overnight. Trucking the spare from Chonburi would take until
  Saturday. Waiting for a new gearbox takes about ten days.
- A fast, cheap supplier is not qualified, so it is excluded by policy. Of the three bids
  received, one meets every rule at the lowest delivered cost.

**Approval.** Three separate human steps: the technician approves the repair path, the buyer
sends the request and approves the transfer, and the buyer approves the purchase order.

```mermaid
flowchart LR
  STOP["Line stops"] --> AG["Maintenance and sourcing agent"]
  AG --> T1["get_downtime_status + get_work_order"]
  AG --> T2["get_sensor_timeline"]
  AG --> T3["view_photo: drain plug"]
  AG --> T4["search_documents: manual, policy"]
  AG --> T5["check_parts + get_repair_options"]
  AG --> T6["get_order_impact"]
  AG --> DR["save_breakdown_plan (excludes unqualified suppliers)"]
  DR --> G1{{"Technician approves repair"}}
  G1 --> G2{{"Buyer sends RFQ + transfer"}}
  G2 --> BIDS["Bids arrive"]
  BIDS --> T7["compare_bids against policy"]
  T7 --> REC["save_sourcing_recommendation"]
  REC --> G3{{"Buyer approves PO"}}
```

Tools (15): `get_current_time`, `get_downtime_status`, `get_work_order`,
`get_maintenance_records`, `get_sensor_timeline`, `search_documents`, `list_photos`,
`view_photo`, `check_parts`, `get_repair_options`, `get_order_impact`, `get_supplier_options`,
`save_breakdown_plan`, `compare_bids`, `save_sourcing_recommendation`.

## Run this episode

- Story time: Thursday 14 May, 14:35 (act 1). The clock moves to Friday 15 May, 10:00 (act 2) when the buyer sends the request for quotes.
- Click **Diagnose the Line 3 breakdown**. Approve the repair path first; the request for quotes can only be sent after that. Then click **Ask the assistant to compare the bids**.
- `scripts.run_ep3` runs act 1 only.
- Start the app: `streamlit run app/ep3_linedown_app.py`
- Or dry-run in the terminal: `python -m scripts.run_ep3`
- Click **Reset demo** in the sidebar before each run.

Setup steps are in [Run it yourself](../RUN_IT.md).
