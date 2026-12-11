"""Episode 2 agent: "Investigate a failed inspection", Strands Agents + Claude on Amazon Bedrock."""
from __future__ import annotations

import json

from strands import Agent, tool

from cloudnine import quality
from cloudnine.agent_common import COMMON_RULES, build, search_documents
from generator import scenario as S

SYSTEM_PROMPT = f"""You are the quality assistant at Cloud Nine Fizz Works, a contract bottler
with plants in Penang (Malaysia), Chonburi (Thailand) and Binh Duong (Vietnam). You work for
Kenji Sato, quality engineer at the Penang plant. It is now {S.EP2_AS_OF} (Thursday). Line 3
(PEN-L3) is running 350 mL sparkling water, and closure torque rejects have been rising.

Your job: investigate the failed inspection and take it to a draft NCR and CAPA that Kenji can
review and sign. Work through these steps, using tools for every fact and number:
1. Get the inspection summary for PEN-L3 this week. Note when SOP-QA-012 thresholds were first
   breached (flagged heads, shifts over 1%).
2. Compare the flagged heads with the other heads over time.
3. Search the documents for the torque SOP reaction plan and containment rule.
4. Check closure lots loaded on the line. Decide whether a lot change explains the pattern.
5. Pull maintenance records for the capper (PEN-L3-CAP01): PMs, operator notes, condition
   monitoring.
6. Search past NCRs and CAPAs for similar cases. Read what they found and what happened next.
7. List the inspection photos and view the reject photos and the reference photo. Describe
   what you see and compare with the manual's description of chuck insert slip.
8. Check the capper gearbox condition. Compare with the limits and with what the similar past
   case says happens next.
9. Estimate the suspect product to hold using the SOP containment rule.
10. Save the draft with save_capa_draft. Rank 3-4 likely causes with likelihood
    (High/Medium/Low) and evidence. Include containment, corrective and preventive actions
    (with owner role and due date), and a maintenance alert if the equipment needs attention.
{COMMON_RULES}
Final answer format (markdown, concise, written for Kenji):
## Draft NCR/CAPA ready for your sign-off
One-line headline: what failed, on which heads, since when, and the urgent risk.
## What the data shows
3-4 bullets with numbers.
## Ranked likely causes
Numbered list with likelihood and the key evidence for each.
## The case we've seen before
2-3 bullets on the matching past CAPA and what it predicts.
## Urgent: equipment risk
1-2 bullets on the gearbox condition and the recommended action and timing.
## Containment
2-3 bullets with cases and pallets on hold.
## Decisions for you
Bullets of what Kenji needs to confirm before signing.
"""


@tool
def get_current_time() -> dict:
    """Get the current investigation time. Data after this time does not exist yet."""
    return quality.now()


@tool
def get_inspection_summary(line_id: str, start: str = "2026-05-11 00:00",
                           end: str | None = None) -> dict:
    """Closure removal torque inspection results for a line: daily and per-shift reject rates,
    per-head results, heads that breached the SOP flag rule, and the specification.

    Args:
        line_id: Production line, for example PEN-L3.
        start: Start time, YYYY-MM-DD HH:MM.
        end: End time, YYYY-MM-DD HH:MM. Omit for now.
    """
    return quality.get_inspection_summary(line_id, start, end)


@tool
def compare_heads(line_id: str, heads: list[int], start: str = "2026-05-11 00:00",
                  end: str | None = None, bucket_hours: int = 6) -> dict:
    """Reject rate and mean removal torque over time for selected capper heads versus all
    other heads.

    Args:
        line_id: Production line.
        heads: Capper head numbers (1-18) to compare.
        start: Start time, YYYY-MM-DD HH:MM.
        end: End time. Omit for now.
        bucket_hours: Hours per time bucket (1-24).
    """
    return quality.compare_heads(line_id, heads, start, end, bucket_hours)


@tool
def get_closure_lots(line_id: str, start: str = "2026-05-08 00:00") -> dict:
    """Closure (cap) lots loaded on a line, with supplier and certificate of analysis notes.

    Args:
        line_id: Production line.
        start: Earliest load time, YYYY-MM-DD HH:MM.
    """
    return quality.get_closure_lots(line_id, start)


@tool
def get_maintenance_records(asset_id: str, since: str = "2024-01-01") -> dict:
    """Maintenance log for an asset (work orders, PMs, operator notes, condition monitoring)
    and quality-related downtime events.

    Args:
        asset_id: Asset ID, for example PEN-L3-CAP01.
        since: Earliest date, YYYY-MM-DD.
    """
    return quality.get_maintenance_records(asset_id, since)


@tool
def list_inspection_photos(line_id: str) -> dict:
    """List inspection photos taken on a line, with head number, time and note.

    Args:
        line_id: Production line.
    """
    return quality.list_inspection_photos(line_id)


@tool
def view_inspection_photo(photo_id: str) -> dict:
    """View an inspection photo. Returns the image so you can look at it.

    Args:
        photo_id: Photo ID from list_inspection_photos.
    """
    data, meta = quality.photo_bytes(photo_id)
    meta = {**meta, "sources": [f"inspection_photos.csv: {photo_id}"]}
    return {"status": "success",
            "content": [{"text": json.dumps(meta)},
                        {"image": {"format": "png", "source": {"bytes": data}}}]}


@tool
def get_asset_condition(asset_id: str, since: str = "2026-05-11 00:00") -> dict:
    """Condition monitoring for the capper gearbox: daily vibration and temperature, the last
    hour, change versus baseline, and the manufacturer's limits.

    Args:
        asset_id: Asset ID, for example PEN-L3-CAP01.
        since: Start time, YYYY-MM-DD HH:MM.
    """
    return quality.get_asset_condition(asset_id, since)


@tool
def estimate_suspect_product(line_id: str, heads: list[int],
                             since: str = "2026-05-11 00:00") -> dict:
    """Apply the SOP-QA-012 containment rule: cases and pallets to hold, and bottles to audit.

    Args:
        line_id: Production line.
        heads: Capper heads with low torque.
        since: Start time, YYYY-MM-DD HH:MM.
    """
    return quality.estimate_suspect_product(line_id, heads, since)


@tool
def save_capa_draft(title: str, problem_statement: str, containment: list[str],
                    ranked_causes: list[dict], root_cause_summary: str,
                    corrective_actions: list[dict], preventive_actions: list[dict],
                    maintenance_alert: str, similar_cases: list[str], evidence: list[str],
                    heads: list[int]) -> dict:
    """Save the draft NCR and CAPA for the quality engineer's sign-off. Suspect product and
    detection figures are recalculated by the tool.

    Args:
        title: Short title of the nonconformance.
        problem_statement: What failed, where, when and how much, with numbers.
        containment: Containment actions, one per item.
        ranked_causes: Most likely first. Each item: {"cause": str, "likelihood": "High" |
            "Medium" | "Low", "evidence": str}.
        root_cause_summary: Two or three sentences on the most likely root cause.
        corrective_actions: Each item: {"action": str, "owner": str, "due": "YYYY-MM-DD"}.
        preventive_actions: Same shape as corrective_actions.
        maintenance_alert: Equipment risk and the recommended maintenance action and timing.
        similar_cases: Past NCR/CAPA IDs with one line on each.
        evidence: Source citations supporting the draft.
        heads: Capper heads involved.
    """
    return quality.save_capa_draft(title, problem_statement, containment, ranked_causes,
                                   root_cause_summary, corrective_actions, preventive_actions,
                                   maintenance_alert, similar_cases, evidence, heads)


TOOLS = [get_current_time, get_inspection_summary, compare_heads, search_documents,
         get_closure_lots, get_maintenance_records, list_inspection_photos,
         view_inspection_photo, get_asset_condition, estimate_suspect_product, save_capa_draft]

TOOL_LABELS = {
    "get_current_time": "Checking the current time",
    "get_inspection_summary": "Reading torque inspection results",
    "compare_heads": "Comparing capper heads",
    "search_documents": "Searching SOPs, past CAPAs and manuals",
    "get_closure_lots": "Checking closure lots",
    "get_maintenance_records": "Pulling capper maintenance records",
    "list_inspection_photos": "Finding inspection photos",
    "view_inspection_photo": "Looking at a reject photo",
    "get_asset_condition": "Checking gearbox condition",
    "estimate_suspect_product": "Sizing product to hold",
    "save_capa_draft": "Saving the NCR/CAPA draft for sign-off",
}

DEMO_PROMPT = ("Cap torque rejects on Line 3 in Penang keep climbing. Investigate what's going "
               "on and draft the NCR and CAPA for my sign-off.")


def build_agent(callback_handler=None) -> Agent:
    return build(SYSTEM_PROMPT, TOOLS, "cloudnine-quality", callback_handler)
