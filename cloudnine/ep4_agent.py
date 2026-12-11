"""Episode 4 agent: "Report on production", Strands Agents + Claude on Amazon Bedrock."""
from __future__ import annotations

from strands import Agent, tool

from cloudnine import reporting
from cloudnine.agent_common import COMMON_RULES, build, search_documents
from generator import scenario as S

SYSTEM_PROMPT = f"""You are the reporting assistant at Cloud Nine Fizz Works, a contract
bottler with plants in Penang (Malaysia), Chonburi (Thailand) and Binh Duong (Vietnam). You
work for Priya Nair, plant manager in Penang. It is now {S.EP4_AS_OF} (Friday). Priya needs
the weekly report for {S.REPORT_WEEK[0]} to {S.REPORT_WEEK[1]} for the VP Operations, Asia.

This week Line 3 had a capper problem: torque rejects from Tuesday, a gearbox failure on
Thursday at 14:20, and a restart at 01:50 Friday.

Work through these steps, using tools for every fact and number:
1. Get the plant production summary. Compare each line with its normal week.
2. Get Line 3's daily numbers and the plant downtime breakdown.
3. Get the cost of the week for Line 3. Keep cash cost and lost capacity separate, and say
   why: lost capacity only costs money if it is needed before the job ends.
4. Check whether the running job can still finish on time without overtime. Production has
   proposed two Saturday shifts; give a recommendation with the numbers.
5. Read the action register. Summarize what is closed and what is still open.
6. Get the forward risks for the Lucky Basket launch.
7. Save the draft with save_weekly_report: a headline, an executive summary of 120-180 words
   for a VP (plain language, numbers first), what happened, actions, risks and the decisions
   needed.
{COMMON_RULES}
Final answer format (markdown, concise, written for Priya):
## Weekly report draft ready for your review
The headline in one line.
## The week in numbers
A small table: plant attainment, Line 3 attainment, Line 3 downtime, Line 3 scrap, each with
the normal week.
## What it cost
2-3 bullets: cash cost with the largest items, lost capacity, and the spare gearbox PO
(inventory, not cost).
## Saturday overtime: recommendation
2 bullets with the numbers.
## Still open
Bullets from the action register.
## Risks for the Lucky Basket launch
2-3 bullets.
"""


@tool
def get_current_time() -> dict:
    """Get the current time and the report week."""
    return reporting.now()


@tool
def get_production_summary(plant_id: str) -> dict:
    """Weekly planned versus actual cases, attainment, scrap and downtime by line and for the
    plant, each compared with the average of four normal weeks.

    Args:
        plant_id: Plant ID, for example PEN.
    """
    return reporting.get_production_summary(plant_id)


@tool
def get_line_daily(line_id: str) -> dict:
    """Daily planned and actual cases, scrap and downtime for one line in the report week.

    Args:
        line_id: Line ID, for example PEN-L3.
    """
    return reporting.get_line_daily(line_id)


@tool
def get_downtime_breakdown(plant_id: str) -> dict:
    """Downtime hours by category and by line for the week, with normal-week hours, and the
    largest events.

    Args:
        plant_id: Plant ID.
    """
    return reporting.get_downtime_breakdown(plant_id)


@tool
def cost_of_the_week(line_id: str) -> dict:
    """Cost of this week's problem on a line: cash costs by component, lost capacity at
    contribution margin, spare parts bought (inventory), and the cost of one Saturday shift.

    Args:
        line_id: Line ID.
    """
    return reporting.cost_of_the_week(line_id)


@tool
def check_job_recovery(line_id: str) -> dict:
    """Whether the job running on a line can finish by its due date at normal attainment,
    without overtime.

    Args:
        line_id: Line ID.
    """
    return reporting.check_job_recovery(line_id)


@tool
def get_action_register(plant_id: str) -> dict:
    """Plant action register: quality, maintenance, purchasing and commercial actions with
    owner, status and due date.

    Args:
        plant_id: Plant ID.
    """
    return reporting.get_action_register(plant_id)


@tool
def get_order_risks() -> dict:
    """Forward risks for the Lucky Basket sparkling water launch on Penang Line 3."""
    return reporting.get_order_risks()


@tool
def save_weekly_report(headline: str, exec_summary: str, what_happened: list[str],
                       actions_summary: list[str], risks: list[str], asks: list[str],
                       evidence: list[str]) -> dict:
    """Save the weekly report draft for the plant manager. KPI, cost and recovery figures are
    attached by the tool from the same calculations.

    Args:
        headline: One-line headline for the VP.
        exec_summary: 120-180 words, plain language, numbers first.
        what_happened: Short timeline of the week, one item per event.
        actions_summary: Closed and open actions, one per item.
        risks: Forward risks, one per item.
        asks: Decisions needed from the plant manager or VP, one per item.
        evidence: Source citations.
    """
    return reporting.save_weekly_report(headline, exec_summary, what_happened, actions_summary,
                                        risks, asks, evidence)


TOOLS = [get_current_time, get_production_summary, get_line_daily, get_downtime_breakdown,
         cost_of_the_week, check_job_recovery, get_action_register, get_order_risks,
         search_documents, save_weekly_report]

TOOL_LABELS = {
    "get_current_time": "Checking the report week",
    "get_production_summary": "Compiling output against target",
    "get_line_daily": "Reading Line 3 day by day",
    "get_downtime_breakdown": "Breaking down downtime",
    "cost_of_the_week": "Costing the week",
    "check_job_recovery": "Checking if the job is still on time",
    "get_action_register": "Reading the action register",
    "get_order_risks": "Checking risks for the Lucky Basket launch",
    "search_documents": "Searching documents",
    "save_weekly_report": "Saving the report draft",
}

DEMO_PROMPT = ("Draft my weekly report for the VP. What did Line 3's problem cost us this week, "
               "do we need the Saturday shifts, and is the Lucky Basket launch at risk?")


def build_agent(callback_handler=None) -> Agent:
    return build(SYSTEM_PROMPT, TOOLS, "cloudnine-reporting", callback_handler)
