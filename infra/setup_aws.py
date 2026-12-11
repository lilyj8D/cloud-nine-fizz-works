"""Load the Cloud Nine dataset into your AWS account: S3 data lake + Athena tables.

    python -m infra.setup_aws --bucket <your-unique-bucket-name>

What it does (all idempotent):
  1. Creates the S3 bucket if needed (public access blocked, SSE-S3 encryption).
  2. Writes each ERP/plant table as Parquet to s3://<bucket>/lake/<table>/.
  3. Uploads documents to s3://<bucket>/docs/ (Knowledge Base data source),
     plus PDFs and the RFQ inbox for reference.
  4. Creates the Athena database and external tables.
It does not create the Bedrock Knowledge Base. See README for the console steps.
"""
from __future__ import annotations

import argparse
import io
import time

import boto3
import pandas as pd
from botocore.exceptions import ClientError

from cloudnine.config import SETTINGS
from cloudnine.data_access import TABLES


def athena_type(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if pd.api.types.is_integer_dtype(s):
        return "bigint"
    if pd.api.types.is_float_dtype(s):
        return "double"
    return "string"


def ensure_bucket(s3, bucket: str, region: str) -> None:
    try:
        s3.head_bucket(Bucket=bucket)
        print(f"Bucket exists: {bucket}")
        return
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("404", "NoSuchBucket"):
            raise
    kw = {"Bucket": bucket}
    if region != "us-east-1":
        kw["CreateBucketConfiguration"] = {"LocationConstraint": region}
    s3.create_bucket(**kw)
    s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True,
        "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
    s3.put_bucket_encryption(Bucket=bucket, ServerSideEncryptionConfiguration={
        "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]})
    print(f"Created bucket: {bucket}")


def run_athena(ath, sql: str, output: str, database: str | None = None) -> None:
    kw = {"QueryString": sql, "ResultConfiguration": {"OutputLocation": output},
          "WorkGroup": SETTINGS.athena_workgroup}
    if database:
        kw["QueryExecutionContext"] = {"Database": database}
    qid = ath.start_query_execution(**kw)["QueryExecutionId"]
    while True:
        st = ath.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"]
        if st["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(0.5)
    if st["State"] != "SUCCEEDED":
        raise RuntimeError(f"{sql[:80]}... -> {st['State']}: {st.get('StateChangeReason')}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket", default=SETTINGS.s3_bucket, required=not SETTINGS.s3_bucket)
    ap.add_argument("--region", default=SETTINGS.region)
    ap.add_argument("--database", default=SETTINGS.athena_database)
    args = ap.parse_args()

    s3 = boto3.client("s3", region_name=args.region)
    ath = boto3.client("athena", region_name=args.region)
    print("Account:", boto3.client("sts", region_name=args.region).get_caller_identity()["Account"],
          "| Region:", args.region)
    ensure_bucket(s3, args.bucket, args.region)
    output = f"s3://{args.bucket}/athena-results/"

    # 1. Tables -> Parquet
    schemas = {}
    for table, folder in TABLES.items():
        df = pd.read_csv(SETTINGS.data_dir / folder / f"{table}.csv")
        buf = io.BytesIO()
        df.to_parquet(buf, index=False)
        s3.put_object(Bucket=args.bucket, Key=f"lake/{table}/{table}.parquet", Body=buf.getvalue())
        schemas[table] = [(c, athena_type(df[c])) for c in df.columns]
        print(f"  lake/{table}: {len(df):,} rows")

    # 2. Documents
    n = 0
    for sub in ("docs", "docs_pdf", "inbox"):
        for p in (SETTINGS.data_dir / sub).rglob("*"):
            if p.is_file():
                s3.upload_file(str(p), args.bucket, f"{sub}/{p.relative_to(SETTINGS.data_dir / sub).as_posix()}")
                n += 1
    print(f"  uploaded {n} documents")

    # 3. Athena catalog
    run_athena(ath, f"CREATE DATABASE IF NOT EXISTS {args.database}", output)
    for table, cols in schemas.items():
        run_athena(ath, f"DROP TABLE IF EXISTS {table}", output, args.database)
        coldefs = ",\n  ".join(f"`{c}` {t}" for c, t in cols)
        run_athena(ath, f"CREATE EXTERNAL TABLE {table} (\n  {coldefs}\n) STORED AS PARQUET "
                        f"LOCATION 's3://{args.bucket}/lake/{table}/'", output, args.database)
    print(f"  Athena database '{args.database}' with {len(schemas)} tables")

    print("\nAdd to .env to switch the demo to AWS mode:")
    print(f"  DATA_MODE=aws\n  ATHENA_DATABASE={args.database}\n  ATHENA_OUTPUT_S3={output}\n"
          f"  DEMO_S3_BUCKET={args.bucket}")
    print(f"\nKnowledge Base data source: s3://{args.bucket}/docs/  (then set DOCS_MODE=kb and BEDROCK_KB_ID)")


if __name__ == "__main__":
    main()
