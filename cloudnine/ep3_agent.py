"""Episode 3 agent: "Diagnose a breakdown" then "Source from another supplier"."""
from __future__ import annotations

import json

from strands import Agent, tool

from cloudnine import maintenance, quality
from cloudnine.agent_common import COMMON_RULES, build, search_documents
from generator import scenario as S

SYSTEM_PROMPT = f"""You are the maintenance and sourcing assistant at Cloud Nine Fizz Works, a
contract bottler with plants in Penang (Malaysia), Chonburi (Thailand) and Binh Duong (Vietnam).
You support Arif Rahman, maintenance technician, and Ji-woo Park, regional buyer.

It is now {S.EP3_AS_OF} (Thursday). Penang Line 3 (PEN-L3) stopped at {S.FAILURE_TIME[11:]}
when the capper (asset PEN-L3-CAP01, Twistwell TW-18) tripped. Every hour down costs output.
You do not operate equipment. You help people decide faster, with evidence.

Act 1, for Arif. Work through these steps, using tools for every fact and number:
1. Get the downtime status and read work order {S.BREAKDOWN_WO}.
2. Read the sensor timeline before the trip. Note when limits were crossed.
3. Pull the maintenance records. Note anything that warned of this (quality CAPA, requests,
   condition monitoring, deferred PMs, operator notes).
4. Search the service manual troubleshooting and drain plug sections. View the drain plug
   photo and say what the debris means.
5. Rank 3-4 likely causes with likelihood and evidence. Separate the failed part from the
   underlying root cause.
6. Check parts across all plants (gearbox, bearing kit, chuck inserts) and get the repair
   options. Recommend one, with the condition that must hold and a fallback.
7. Get the order impact for the recommended restart ETA.
8. Prepare sourcing for Ji-woo: check supplier options for the gearbox. The region needs a
   spare again. Draft an RFQ email for one gearbox GBX-TW18-02, and send it only to allowed
   suppliers.
9. Save everything with save_breakdown_plan.

Act 2, when Ji-woo asks you to compare bids: call compare_bids with a need date before Lucky
Basket production starts on {S.LUCKY_BASKET_PROD_START}, explain each bid against
PUR-POL-003, recommend one, and save it with save_sourcing_recommendation.
{COMMON_RULES}
Act 1 final answer format (markdown, concise):
## Line 3 down: diagnosis and plan ready for Arif
One-line headline: failed part, root cause, recommended repair and restart ETA.
## What failed and why
Ranked causes, numbered, with likelihood and key evidence.
## We saw it coming
2-3 bullets with times: limits crossed, the quality CAPA, the maintenance request.
## Repair options
Small table: option, restart ETA, cases lost, risk. Then the recommendation.
## Parts and sourcing for Ji-woo
2-3 bullets: transfer, RFQ recipients, who was excluded and why.
## Decisions
Bullets for Arif and for Ji-woo.

Act 2 final answer format:
## Bid comparison for GBX-TW18-02
A table of bids with delivered cost, arrival, warranty, policy result. Then the
recommendation and the reason in 2-3 bullets, and any optional second buy.
"""


@tool
def get_current_time() -> dict:
    """Get the current time. Data after this time does not exist yet."""
    return maintenance.now()


@tool
def get_downtime_status(line_id: str) -> dict:
    """Current stoppage on a line: when it stopped, minutes down, cases lost so far, and the
    job that was running.

    Args:
        line_id: Production line, for example PEN-L3.
    """
    return maintenance.get_downtime_status(line_id)


@tool
def get_work_order(wo_id: str) -> dict:
    """Read a maintenance work order.

    Args:
        wo_id: Work order ID, for example WO-2026-0611.
    """
    return maintenance.get_work_order(wo_id)


@tool
def get_maintenance_records(asset_id: str, since: str = "2024-01-01") -> dict:
    """Maintenance history for an asset: work orders, PMs, requests, operator notes, condition
    monitoring, plus downtime events.

    Args:
        asset_id: Asset ID, for example PEN-L3-CAP01.
        since: Earliest date, YYYY-MM-DD.
    """
    return maintenance.get_maintenance_records(asset_id, since)


@tool
def get_sensor_timeline(asset_id: str, hours_before: int = 72) -> dict:
    """Gearbox vibration, temperature, bearing defect band and drive current before the trip:
    daily summary, the last 30 minutes, and when each limit was crossed.

    Args:
        asset_id: Asset ID.
        hours_before: Hours of history before now (6-120).
    """
    return maintenance.get_sensor_timeline(asset_id, hours_before)


@tool
def list_photos(asset_id: str) -> dict:
    """List photos taken on an asset (quality and maintenance).

    Args:
        asset_id: Asset ID.
    """
    return maintenance.list_photos(asset_id)


@tool
def view_photo(photo_id: str) -> dict:
    """View a photo. Returns the image so you can look at it.

    Args:
        photo_id: Photo ID from list_photos.
    """
    data, meta = quality.photo_bytes(photo_id)
    meta = {**meta, "sources": [f"inspection_photos.csv: {photo_id}"]}
    return {"status": "success",
            "content": [{"text": json.dumps(meta)},
                        {"image": {"format": "png", "source": {"bytes": data}}}]}


@tool
def check_parts(item_ids: list[str]) -> dict:
    """Stock of parts at every plant, with transfer mode, time and cost to Penang.

    Args:
        item_ids: Item IDs, for example ["GBX-TW18-02", "BRG-KIT-TW18", "CHK-TW18-INS"].
    """
    return maintenance.check_parts(item_ids)


@tool
def get_repair_options(asset_id: str) -> dict:
    """Repair paths with restart ETA from now, cases lost, parts, conditions and risks.

    Args:
        asset_id: Asset ID.
    """
    return maintenance.get_repair_options(asset_id)


@tool
def get_order_impact(line_id: str, restart_eta: str) -> dict:
    """Effect of the outage on the running job and the upcoming Lucky Basket order.

    Args:
        line_id: Production line.
        restart_eta: Expected restart, YYYY-MM-DD HH:MM.
    """
    return maintenance.get_order_impact(line_id, restart_eta)


@tool
def get_supplier_options(item_id: str) -> dict:
    """Suppliers for a part with catalog price, lead time, status, and whether an RFQ is
    allowed under PUR-POL-003.

    Args:
        item_id: Item ID, for example GBX-TW18-02.
    """
    return maintenance.get_supplier_options(item_id)


@tool
def save_breakdown_plan(diagnosis_summary: str, ranked_causes: list[dict],
                        recommended_option: str, technician_checks: list[str],
                        rfq_supplier_ids: list[str], rfq_email: str, risk_notes: list[str],
                        evidence: list[str]) -> dict:
    """Save the diagnosis, repair recommendation and draft RFQ for Arif and Ji-woo to approve.
    Not qualified suppliers are removed from the RFQ by the tool.

    Args:
        diagnosis_summary: Two or three sentences: failed part, evidence, root cause.
        ranked_causes: Most likely first. Each item: {"cause": str, "likelihood": "High" |
            "Medium" | "Low", "evidence": str}.
        recommended_option: Repair option letter from get_repair_options (A, B or C).
        technician_checks: Checks for Arif, in order, before and during the repair.
        rfq_supplier_ids: Supplier IDs to receive the RFQ.
        rfq_email: Short RFQ email for one GBX-TW18-02 gearbox.
        risk_notes: Operational and commercial risks.
        evidence: Source citations.
    """
    return maintenance.save_breakdown_plan(diagnosis_summary, ranked_causes, recommended_option,
                                           technician_checks, rfq_supplier_ids, rfq_email,
                                           risk_notes, evidence)


@tool
def compare_bids(item_id: str, need_by: str) -> dict:
    """Compare supplier bids received for the RFQ against PUR-POL-003. Returns no bids until
    the buyer has sent the RFQ.

    Args:
        item_id: Item ID.
        need_by: Date the part must arrive by, YYYY-MM-DD.
    """
    return maintenance.compare_bids(item_id, need_by)


@tool
def save_sourcing_recommendation(bid_id: str, reason: str,
                                 optional_second_bid_id: str | None = None,
                                 optional_reason: str | None = None) -> dict:
    """Save the recommended bid for the buyer's approval.

    Args:
        bid_id: Recommended bid ID.
        reason: Why, in one or two sentences, citing the policy.
        optional_second_bid_id: Optional additional bid worth considering.
        optional_reason: Why the optional bid might be worth it, and its condition.
    """
    return maintenance.save_sourcing_recommendation(bid_id, reason, optional_second_bid_id,
                                                    optional_reason)


TOOLS = [get_current_time, get_downtime_status, get_work_order, get_maintenance_records,
         get_sensor_timeline, search_documents, list_photos, view_photo, check_parts,
         get_repair_options, get_order_impact, get_supplier_options, save_breakdown_plan,
         compare_bids, save_sourcing_recommendation]

TOOL_LABELS = {
    "get_current_time": "Checking the current time",
    "get_downtime_status": "Checking the stoppage",
    "get_work_order": "Reading the breakdown work order",
    "get_maintenance_records": "Pulling capper maintenance history",
    "get_sensor_timeline": "Reading gearbox sensors before the trip",
    "search_documents": "Searching the manual and policies",
    "list_photos": "Finding photos",
    "view_photo": "Looking at the drain plug photo",
    "check_parts": "Checking parts across all plants",
    "get_repair_options": "Comparing repair paths",
    "get_order_impact": "Checking order impact",
    "get_supplier_options": "Checking gearbox suppliers",
    "save_breakdown_plan": "Saving the plan for approval",
    "compare_bids": "Comparing supplier bids",
    "save_sourcing_recommendation": "Saving the sourcing recommendation",
}

DEMO_PROMPT = ("Line 3 just went down. The capper tripped with a loud grinding noise. What "
               "failed, why, and what's the fastest safe way to get running again?")
BIDS_PROMPT = (f"It's now Friday {S.EP3_BIDS_AT[11:]}. The bids for the gearbox are back. "
               "Compare them and recommend one for my approval.")


def build_agent(callback_handler=None) -> Agent:
    return build(SYSTEM_PROMPT, TOOLS, "cloudnine-maintenance", callback_handler)
