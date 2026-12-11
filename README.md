# Cloud Nine Fizz Works: manufacturing agents on Amazon Bedrock

A four-episode demo series that rebuilds the skill patterns from Anthropic's *Claude for
Manufacturing* launch on **Claude in Amazon Bedrock**, using one fictional drinks plant and one
bad week.

> **Fictional company, people and data.** Everything here is synthetic. This is a pattern built
> on Amazon Bedrock. It is not Anthropic's Claude for Manufacturing plugin, and it is not
> affiliated with, sponsored by or endorsed by Anthropic. Any resemblance to real companies or
> people is coincidental. Provided as is, without warranty.

![One bubbly week at Cloud Nine Fizz Works](docs/images/storyboard.png)

## The idea

Each episode gives one person on a plant floor an assistant that gathers the records, does the
checking and drafts the work, then stops at a person's approval.

1. **Your data stays in your AWS account.** Claude runs in Amazon Bedrock next to the plant data.
2. **Every number is traceable.** Deterministic tools do the calculations, not the model, and
   every tool call and source is visible in the app.
3. **People approve.** The assistant can read and draft. It cannot release, sign, send or buy.

## One bubbly week in Penang

Cloud Nine Fizz Works is a fictional contract bottler headquartered in Singapore, with plants in
Penang, Chonburi and Binh Duong. The story follows Penang Line 3 from Monday to Friday. The
episodes are linked: a quality problem on Tuesday causes a breakdown on Thursday, which threatens
the order quoted on Monday, which the plant manager reports on Friday.

| Day | Episode | Who | What happens |
|---|---|---|---|
| Mon 08:12 | 1. The RFQ | Mei Lin, estimator | A Singapore grocery chain asks for 380,000 cases of private-label sparkling water |
| Thu 09:00 | 2. The Rejects | Kenji, quality engineer | Cap-torque rejects on two capper heads have climbed since Tuesday |
| Thu 14:20 | 3. Line Down | Arif, technician; Ji-woo, buyer | The capper gearbox seizes. Line 3 stops |
| Fri 22:30 | 4. The Friday Report | Priya, plant manager | The weekly report: what it cost, and whether the launch is at risk |

| Episode | Skill | Read more |
|---|---|---|
| 1. The RFQ | Quote a new job | [Episode 1](docs/episodes/01-the-rfq.md) |
| 2. The Rejects | Investigate a failed inspection | [Episode 2](docs/episodes/02-the-rejects.md) |
| 3. Line Down | Diagnose a breakdown, then source a spare | [Episode 3](docs/episodes/03-line-down.md) |
| 4. The Friday Report | Report on production | [Episode 4](docs/episodes/04-the-friday-report.md) |

## Architecture at a glance

![Architecture](docs/images/architecture.png)

Claude on Amazon Bedrock is live. The model plans which tools to call and writes the
explanation; plain Python functions do the costing, capacity, bid scoring and policy checks. The
data services are local stand-ins for their AWS equivalents (S3 and Athena, Bedrock Knowledge
Bases, Step Functions, Amazon Quick). See [Architecture](docs/ARCHITECTURE.md) for the full
design and what runs today.

## Quick start

You need Python 3.12 or newer, AWS credentials in your shell, and access to a Claude model in
Amazon Bedrock.

```powershell
git clone https://github.com/lilyj8D/cloud-nine-fizz-works.git
cd cloud-nine-fizz-works
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # set AWS_REGION and BEDROCK_MODEL_ID
python -m generator.generate
python -m scripts.check_bedrock
streamlit run app/ep1_quote_app.py
```

Running it calls Bedrock and is billed to your account. Full steps, costs and troubleshooting
are in [Run it yourself](docs/RUN_IT.md), which also has the macOS/Linux commands. The quick
start above uses Windows PowerShell.

## Good to know

- The data is synthetic and the cost models and policies are illustrative.
- It is a demonstration: no real ERP, quality system or equipment is connected.
- Only the tested parts are claimed as working. Details in
  [Limitations](docs/LIMITATIONS.md).

## License

Code and documentation: [MIT-0](LICENSE) (MIT No Attribution). The images in `docs/images/`
are not covered by this license.

Claude is a trademark of Anthropic. Amazon Web Services and Amazon Bedrock are trademarks of
Amazon.com, Inc. or its affiliates. Every other company and product name here is fictional. See
[Limitations, trademarks and disclaimer](docs/LIMITATIONS.md).
