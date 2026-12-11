"""Episode 1 agent: "Quote a new job", built with Strands Agents and Claude on Amazon Bedrock."""
from __future__ import annotations

from strands import Agent, tool

from cloudnine import docsearch, quoting
from cloudnine.agent_common import build

SYSTEM_PROMPT = """You are the estimating assistant at Cloud Nine Fizz Works, a contract
bottler headquartered in Singapore with plants in Penang (Malaysia), Chonburi (Thailand)
and Binh Duong (Vietnam). All prices are in USD. You work for Mei Lin Tan, the estimator.
Your job is to take a customer RFQ to a draft quote that Mei Lin can review and release.

Work through these steps, using tools for every fact and every number:
1. Read the RFQ (email and spec sheet). Identify the customer with find_customer.
2. Search the documents for the quote preparation checklist (SOP-SALES-004). Compare the RFQ
   against every required input. List what is missing, and list any conflicts between the
   email and the spec sheet.
3. Pull the customer record and history.
4. Find similar past jobs. Report how actual cost compared with estimate, by cost bucket, and
   what that did to realized margin.
5. Get the changeover plan for the flavors. Search for the changeover SOP if useful.
6. Check line capacity for the ship window using the changeover hours per week and the OEE
   that past jobs actually achieved. If the primary line is short, use the alternate lines
   the tool reports and size the volume to move.
7. Search for margin guidance for the customer segment. Run calculate_quote twice: once at the
   estimating standard (no adjustments) and once adjusted for what similar jobs actually cost.
8. Save the draft with save_quote_draft, using the adjusted inputs. Include assumptions for
   every missing item, the open questions, and a short clarification email to the customer.

Rules:
- Never calculate prices, costs or hours yourself. Use the tool results and quote them exactly.
- Cite the source of each figure in square brackets, for example [jobs.csv: JOB-2025-0207]
  or [SOP-SALES-004 section 2]. Use the `sources` field returned by tools.
- You cannot release a quote or contact the customer. Mei Lin reviews and releases.
- If an input is missing, make a reasonable, clearly labeled assumption and add it to the
  open questions. Do not invent customer facts.
- Keep progress notes between tool calls to one short sentence.

Final answer format (markdown, concise, written for Mei Lin):
## Draft quote ready for your review
One-line headline: price per case, contract value, margin, line plan.
## Missing or conflicting information
Numbered list.
## What similar jobs tell us
3-4 bullets with numbers and job IDs.
## Capacity
2-3 bullets.
## Price build
A small table: standard estimate versus adjusted (cost per case, price per case, margin).
## Decisions for you
Bullets of what Mei Lin needs to decide before release.
"""


@tool
def list_inbox() -> dict:
    """List RFQs waiting in the estimating inbox."""
    return quoting.list_inbox()


@tool
def read_rfq(rfq_id: str) -> dict:
    """Read the customer's RFQ email and attached spec sheet.

    Args:
        rfq_id: RFQ identifier, for example LBM-RFQ-2026-031.
    """
    return quoting.read_rfq(rfq_id)


@tool
def search_documents(query: str, top_k: int = 4) -> dict:
    """Search Cloud Nine SOPs, estimating guidelines, past quotes, post-job reviews and quality
    records. Returns matching sections with their source document.

    Args:
        query: What to look for, in plain words.
        top_k: Number of sections to return (1-8).
    """
    hits = docsearch.search(query, max(1, min(int(top_k), 8)))
    return {"results": hits, "sources": [f"{h['source']} {h['section']}".strip() for h in hits]}


@tool
def find_customer(name: str) -> dict:
    """Find a customer record by company name.

    Args:
        name: Customer company name or part of it.
    """
    return quoting.find_customer(name)


@tool
def get_customer(customer_id: str) -> dict:
    """Get a customer's master record and job history from the ERP.

    Args:
        customer_id: Customer ID, for example CUS-LBM.
    """
    return quoting.get_customer(customer_id)


@tool
def find_similar_jobs(format_code: str, carbonated: bool, sku_count: int, cases: int,
                      top_n: int = 5) -> dict:
    """Find the most similar closed jobs and compare actual cost with estimate by cost bucket.

    Args:
        format_code: Package format, for example PET350-24 (350 mL PET 24-pack).
        carbonated: True for sparkling products.
        sku_count: Number of flavors/SKUs in the request.
        cases: Total cases requested.
        top_n: Number of jobs to return (3-8).
    """
    return quoting.find_similar_jobs(format_code, carbonated, sku_count, cases,
                                     max(3, min(int(top_n), 8)))


@tool
def get_changeover_plan(flavors: list[str]) -> dict:
    """Apply the flavor changeover SOP to a flavor list: recommended run sequence, hours per
    changeover and hours per weekly cycle.

    Args:
        flavors: Flavor names exactly as in the RFQ.
    """
    return quoting.get_changeover_plan(flavors)


@tool
def check_line_capacity(line_id: str, format_code: str, cases: int, ship_start: str,
                        ship_end: str, changeover_hours_per_week: float,
                        oee: float | None = None) -> dict:
    """Check free hours on a line for each production week of the ship window, and list
    alternate lines at the same plant if any week is short.

    Args:
        line_id: Production line, for example PEN-L3.
        format_code: Package format code.
        cases: Total cases.
        ship_start: First ship date, YYYY-MM-DD.
        ship_end: Last ship date, YYYY-MM-DD.
        changeover_hours_per_week: Changeover hours per weekly flavor cycle.
        oee: OEE to plan with. Omit to use the line standard.
    """
    return quoting.check_line_capacity(line_id, format_code, cases, ship_start, ship_end,
                                       changeover_hours_per_week, oee)


@tool
def calculate_quote(format_code: str, line_id: str, cases: int, sku_count: int,
                    production_weeks: int, margin_pct: float, oee: float | None = None,
                    changeover_hrs_each: float | None = None,
                    bucket_adjust_pct: dict[str, float] | None = None,
                    alt_line_id: str | None = None, alt_line_cases: int = 0,
                    alt_line_oee: float | None = None) -> dict:
    """Deterministic cost and price calculation from material standards and line rates.
    Also returns the comparison with the plain estimating standard.

    Args:
        format_code: Package format code.
        line_id: Primary line.
        cases: Total cases.
        sku_count: Number of flavors/SKUs.
        production_weeks: Number of production weeks.
        margin_pct: Gross margin on price, percent.
        oee: OEE for the primary line. Omit for line standard.
        changeover_hrs_each: Average hours per changeover. Omit for the 0.5 h standard.
        bucket_adjust_pct: Percent adjustments by cost bucket, for example {"co2": 20}.
            Buckets: preform, closure, label, ingredients, co2, packaging, direct_labor,
            line_overhead, changeover, qa. Do not adjust labor or overhead for OEE; use oee.
        alt_line_id: Optional second line taking part of the volume.
        alt_line_cases: Cases on the second line.
        alt_line_oee: OEE for the second line. Omit for its standard.
    """
    return quoting.calculate_quote(format_code, line_id, cases, sku_count, production_weeks,
                                   margin_pct, oee, changeover_hrs_each, bucket_adjust_pct,
                                   alt_line_id, alt_line_cases, alt_line_oee)


@tool
def save_quote_draft(rfq_id: str, customer_id: str, product: str, calc_inputs: dict,
                     assumptions: list[str], open_questions: list[str],
                     clarification_email: str, risk_notes: list[str],
                     evidence: list[str]) -> dict:
    """Save the draft quote for the estimator's approval. Numbers are recalculated from
    calc_inputs, so pass the same inputs used in calculate_quote.

    Args:
        rfq_id: RFQ identifier.
        customer_id: Customer ID.
        product: Product name.
        calc_inputs: The calculate_quote arguments (format_code, line_id, cases, sku_count,
            production_weeks, margin_pct, oee, changeover_hrs_each, bucket_adjust_pct,
            alt_line_id, alt_line_cases, alt_line_oee).
        assumptions: Assumptions made, one per item.
        open_questions: Questions for the customer, one per item.
        clarification_email: Short email to the customer asking the open questions.
        risk_notes: Commercial or operational risks for the estimator.
        evidence: Source citations supporting the draft.
    """
    return quoting.save_quote_draft(rfq_id, customer_id, calc_inputs, product, assumptions,
                                    open_questions, clarification_email, risk_notes, evidence)


TOOLS = [list_inbox, read_rfq, search_documents, find_customer, get_customer, find_similar_jobs,
         get_changeover_plan, check_line_capacity, calculate_quote, save_quote_draft]

TOOL_LABELS = {
    "list_inbox": "Checking the RFQ inbox",
    "read_rfq": "Reading the RFQ email and spec sheet",
    "search_documents": "Searching SOPs and past records",
    "find_customer": "Looking up the customer",
    "get_customer": "Pulling customer history from ERP",
    "find_similar_jobs": "Comparing similar past jobs",
    "get_changeover_plan": "Applying the changeover SOP",
    "check_line_capacity": "Checking Q3 line capacity",
    "calculate_quote": "Calculating cost and price",
    "save_quote_draft": "Saving the draft for approval",
}

DEMO_PROMPT = ("A new RFQ from Lucky Basket Mart just came in (LBM-RFQ-2026-031). "
               "Prepare a draft quote for my review.")


def build_agent(callback_handler=None) -> Agent:
    return build(SYSTEM_PROMPT, TOOLS, "cloudnine-estimating", callback_handler)
