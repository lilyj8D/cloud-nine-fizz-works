"""Pieces shared by every episode's agent: the Bedrock model and document search."""
from __future__ import annotations

from strands import Agent, tool
from strands.models import BedrockModel

from cloudnine import docsearch
from cloudnine.config import SETTINGS

COMMON_RULES = """
Rules for every answer:
- Never calculate numbers yourself. Use tool results and quote them exactly.
- Cite the source of each figure in square brackets, for example [jobs.csv: JOB-2025-0207]
  or [SOP-QA-012 section 3]. Use the `sources` field returned by tools.
- You prepare work for a person to review. You cannot release, sign, send or change anything
  in a system of record.
- If information is missing, say so and make a clearly labeled assumption. Never invent facts.
- Keep progress notes between tool calls to one short sentence.
"""


def build_model() -> BedrockModel:
    kwargs = dict(model_id=SETTINGS.model_id, region_name=SETTINGS.region,
                  max_tokens=SETTINGS.max_tokens)
    # Newer Claude models (e.g. Sonnet 5.5) reject `temperature`. Only send it if set in .env.
    if SETTINGS.temperature is not None:
        kwargs["temperature"] = SETTINGS.temperature
    if SETTINGS.guardrail_id:
        kwargs.update(guardrail_id=SETTINGS.guardrail_id,
                      guardrail_version=SETTINGS.guardrail_version)
    return BedrockModel(**kwargs)


def build(system_prompt: str, tools: list, name: str, callback_handler=None) -> Agent:
    return Agent(model=build_model(), system_prompt=system_prompt, tools=tools,
                 callback_handler=callback_handler, name=name)


@tool
def search_documents(query: str, top_k: int = 4) -> dict:
    """Search Cloud Nine SOPs, estimating guidelines, past quotes, post-job reviews, quality
    records (NCRs, CAPAs), equipment manuals and PM plans. Returns matching sections with
    their source document.

    Args:
        query: What to look for, in plain words.
        top_k: Number of sections to return (1-8).
    """
    hits = docsearch.search(query, max(1, min(int(top_k), 8)))
    return {"results": hits, "sources": [f"{h['source']} {h['section']}".strip() for h in hits]}
