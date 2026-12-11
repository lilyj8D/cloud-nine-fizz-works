"""Preflight check: AWS identity, Claude inference profiles in your region, and a test call.

    python -m scripts.check_bedrock
"""
from __future__ import annotations

import sys

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from cloudnine.config import SETTINGS


def main() -> int:
    region = SETTINGS.region
    print(f"Region in .env: {region}")
    try:
        ident = boto3.client("sts", region_name=region).get_caller_identity()
    except NoCredentialsError:
        print("FAIL  No AWS credentials found. See step 3 of the setup guide.")
        return 1
    except ClientError as e:
        print(f"FAIL  Credentials rejected (expired?): {e}")
        return 1
    print(f"OK    Account {ident['Account']} as {ident['Arn'].split(':', 5)[-1]}")

    br = boto3.client("bedrock", region_name=region)
    try:
        profiles = br.list_inference_profiles(typeEquals="SYSTEM_DEFINED", maxResults=1000)
        claude = sorted(p["inferenceProfileId"] for p in profiles["inferenceProfileSummaries"]
                        if "anthropic.claude" in p["inferenceProfileId"] and p["status"] == "ACTIVE")
        print("OK    Claude inference profiles you can call from this region:")
        for pid in claude:
            print("        " + pid + ("   <-- in .env" if pid == SETTINGS.model_id else ""))
        if SETTINGS.model_id not in claude:
            print(f"WARN  BEDROCK_MODEL_ID={SETTINGS.model_id} is not in that list. "
                  "Pick the newest us.anthropic.claude-sonnet-* ID above and put it in .env.")
    except ClientError as e:
        print(f"WARN  Could not list inference profiles ({e.response['Error']['Code']}). Continuing.")

    rt = boto3.client("bedrock-runtime", region_name=region)
    try:
        r = rt.converse(modelId=SETTINGS.model_id,
                        messages=[{"role": "user", "content": [{"text": "Reply with: Cloud Nine ready"}]}],
                        inferenceConfig={"maxTokens": 20})
        print(f"OK    Test call to {SETTINGS.model_id}: "
              f"{r['output']['message']['content'][0]['text'].strip()}")
    except ClientError as e:
        code, msg = e.response["Error"]["Code"], e.response["Error"]["Message"]
        print(f"FAIL  Test call: {code}: {msg}")
        if code == "AccessDeniedException":
            print("      Open the Bedrock console > Model catalog > this Claude model and complete the "
                  "Anthropic use-case form / request access. Also check your role allows bedrock:InvokeModel*.")
        elif code in ("ValidationException", "ResourceNotFoundException"):
            print("      The model ID is wrong for this region. Use one from the list above.")
        return 1
    print("\nAll checks passed. Next: python -m scripts.run_ep1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
