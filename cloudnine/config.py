"""Runtime configuration from environment variables (.env supported)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    region: str = os.getenv("AWS_REGION", "us-west-2")
    model_id: str = os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-5-5")
    max_tokens: int = int(os.getenv("BEDROCK_MAX_TOKENS", "8000"))
    # Leave unset for models that don't accept temperature (Claude Sonnet 5.5 and newer).
    temperature: float | None = (float(os.environ["BEDROCK_TEMPERATURE"])
                                 if os.getenv("BEDROCK_TEMPERATURE") else None)
    # DATA_MODE: "local" reads ./data with DuckDB; "aws" queries Athena over S3.
    data_mode: str = os.getenv("DATA_MODE", "local").lower()
    # DOCS_MODE: "local" uses keyword search over ./data/docs; "kb" uses a Bedrock Knowledge Base.
    docs_mode: str = os.getenv("DOCS_MODE", "local").lower()
    kb_id: str = os.getenv("BEDROCK_KB_ID", "")
    athena_database: str = os.getenv("ATHENA_DATABASE", "cloudnine_plant")
    athena_workgroup: str = os.getenv("ATHENA_WORKGROUP", "primary")
    athena_output: str = os.getenv("ATHENA_OUTPUT_S3", "")  # s3://bucket/athena-results/
    s3_bucket: str = os.getenv("DEMO_S3_BUCKET", "")
    guardrail_id: str = os.getenv("BEDROCK_GUARDRAIL_ID", "")
    guardrail_version: str = os.getenv("BEDROCK_GUARDRAIL_VERSION", "DRAFT")
    data_dir: Path = ROOT / "data"
    out_dir: Path = ROOT / "out"


SETTINGS = Settings()
