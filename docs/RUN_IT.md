# Run it yourself

[Back to the README](../README.md)

You need Python 3.12 or newer, an AWS account with access to a Claude model in Amazon Bedrock,
and AWS credentials available to your shell in the usual way (environment variables or a named
profile). It was developed and tested on Windows with PowerShell. The code is plain Python with no
Windows-specific calls, so it should also run on macOS and Linux, but that is **untested**.

1. In the Bedrock console, open the model catalog, choose a Claude Sonnet model and complete any
   one-time access steps. Note its inference profile ID.
2. Get the code, then install and configure (replace the repository name if you forked it):

   ```
   git clone https://github.com/lilyj8D/cloud-nine-fizz-works.git
   cd cloud-nine-fizz-works
   ```


   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   copy .env.example .env     # set AWS_REGION and BEDROCK_MODEL_ID
   python -m generator.generate
   python -m pytest -q
   python -m scripts.check_bedrock
   ```

   On macOS or Linux (untested), the equivalent is:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env     # set AWS_REGION and BEDROCK_MODEL_ID
   python -m generator.generate
   python -m pytest -q
   python -m scripts.check_bedrock
   ```

   The sample photographs use Arial, Segoe UI or DejaVu Sans. On a minimal Linux image, install
   `fonts-dejavu-core` if the captions look wrong.

3. Run an episode (one app at a time, they share a port):

   ```powershell
   streamlit run app/ep1_quote_app.py     # also ep2_quality_app.py, ep3_linedown_app.py, ep4_report_app.py
   ```

   Or dry-run in the terminal: `python -m scripts.run_ep1` (and `run_ep2`, `run_ep3`, `run_ep4`).

Click **Reset demo** in the sidebar before each run.

**Cost and safety notes**
- Each run calls Bedrock and is billed to your account. Check current Bedrock pricing. A run is
  roughly 100-200k tokens.
- The demo reads synthetic files and writes drafts under `out/`. It does not connect to any real
  ERP, QMS or equipment.
- Claude's wording changes from run to run. The numbers come from the tools and stay the same.
- Model IDs and service names change. Verify the model ID in your own Region.

## Repository layout

```
generator/   Synthetic data and documents (scenario.py is the storyline source of truth)
cloudnine/   Runtime: tools, data access, document search, one agent per episode
app/         Streamlit apps for each episode, with shared UI in ui_common.py
scripts/     Preflight check (check_bedrock) and terminal dry runs
infra/       setup_aws.py: loads the tables to S3 and Athena
tests/       Checks that the planted storyline holds, and that tools fail safely
slides/      Architecture and storyboard deck, and the code that draws it
docs/        Storyline and recording scripts
```

## Troubleshooting

| What you see | What to do |
|---|---|
| "AWS credentials are missing or expired" | Refresh your temporary credentials, then restart the app from the same terminal. Credentials only live in the window where you set them. |
| `AccessDeniedException` from Bedrock | Finish the one-time model access step in the Bedrock console, and check that your role allows `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream`. |
| "temperature is deprecated for this model" | Leave `BEDROCK_TEMPERATURE` unset in `.env`. Newer Claude models reject it. |
| Model ID error | Run `python -m scripts.check_bedrock`. It lists the inference profiles your Region offers. |
| Port 8501 in use | Another episode's app is still running. Stop it, or start this one with `--server.port 8502`. |
| Garbled characters in a text editor | Save the file as UTF-8. |
