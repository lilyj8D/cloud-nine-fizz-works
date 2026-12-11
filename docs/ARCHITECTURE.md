# Architecture

[Back to the README](../README.md)

The design below is the target. The code in this repository runs it on a laptop, with Claude on
Amazon Bedrock as the only AWS dependency, and marks each stand-in clearly.

## Target architecture

![Architecture](images/architecture.png)

```mermaid
flowchart LR
  subgraph SRC["Plant and business systems"]
    ERP["ERP exports"]
    QMS["QMS: NCRs, CAPAs"]
    CMMS["CMMS: work orders"]
    TEL["Line telemetry"]
    DOC["SOPs, manuals, policies"]
    PH["Photos"]
  end
  subgraph DATA["Your AWS account: data"]
    S3["Amazon S3"]
    ATH["Amazon Athena + Glue"]
    KB["Bedrock Knowledge Bases"]
  end
  subgraph AGT["Agents and model"]
    AC["Strands agents (AgentCore Runtime)"]
    TOOLS["Deterministic tools"]
    CL["Claude on Amazon Bedrock"]
  end
  subgraph PPL["People and approvals"]
    APP["Web app with approval gates"]
    SF["AWS Step Functions"]
    QK["Amazon Quick"]
  end
  ERP --> S3
  QMS --> S3
  CMMS --> S3
  TEL --> S3
  PH --> S3
  DOC --> KB
  S3 --> ATH
  ATH --> TOOLS
  KB --> AC
  AC <--> CL
  AC --> TOOLS
  AC --> APP
  APP --> SF
  ATH --> QK
```

## What runs today, and what is a stand-in

The code runs on a laptop, with Claude on Amazon Bedrock as the only AWS dependency. Each AWS
service in the target design has a local stand-in that does the same job.

| Component | Target design | In this repo today |
|---|---|---|
| Model | Claude on Amazon Bedrock | **Live.** Claude Sonnet 5.5 through a US cross-Region inference profile |
| Agent framework | Strands Agents on Bedrock AgentCore Runtime | Strands Agents running inside the app process |
| Business tables | Amazon S3 + AWS Glue + Amazon Athena | Local CSV files queried with DuckDB. `infra/setup_aws.py` loads the same tables into S3 and Athena (switch with `DATA_MODE=aws`) |
| Documents | Amazon Bedrock Knowledge Bases | Local keyword search. Switch with `DOCS_MODE=kb` and a Knowledge Base ID |
| Telemetry | AWS IoT SiteWise | CSV files |
| Approved write-back | AWS Step Functions to the ERP | Approval records saved as local JSON files |
| Dashboard | Amazon Quick | A preview chart in the app, plus a KPI CSV to load into Quick |

The Athena and Knowledge Base switches are implemented but not yet verified end to end in a live
account. Treat `DATA_MODE=aws` and `DOCS_MODE=kb` as **experimental**: the local mode is the
tested path. If you try the AWS modes, please open an issue with what you find.

## How an episode is built

```mermaid
flowchart TB
  U["Person (Streamlit app)"] -->|asks| A["Strands agent"]
  A -->|plans and calls| T["Tools (plain Python)"]
  A <-->|Converse API| C["Claude on Amazon Bedrock"]
  T --> D[("Data: CSV or Athena")]
  T --> K[("Documents: local or Knowledge Base")]
  T --> P["Photos"]
  A -->|saves a draft| S["Draft file"]
  S --> G{{"Approval gate in the UI"}}
  U -->|reviews and approves| G
  G --> R["Released output (PDF, records)"]
```

Design choices that carry across all four episodes:

- **The model plans, the code calculates.** Costs, capacity, containment, repair options, bid
  scoring and downtime cost are Python functions. The model chooses which to call and writes the
  explanation.
- **Policy lives in code, not in the prompt.** For example, a supplier that is not qualified
  is removed from the RFQ by the save tool, and the purchase approval refuses it again.
- **The agent cannot take the final action.** Release, sign, send and approve are not agent
  tools. They are called only from the UI after a person ticks a review box.
- **Time-boxed data.** Every tool clamps what it returns to the episode's story clock.
- **Input handling.** Table and column names come from an allowlist, values are bound as
  query parameters, IDs are validated, and file paths are checked.
