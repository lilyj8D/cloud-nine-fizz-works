"""Run Episode 1 from the command line (no UI). Useful for dry runs before recording.

    python -m scripts.run_ep1
"""
from __future__ import annotations

import sys

from strands.handlers.callback_handler import PrintingCallbackHandler

from cloudnine.config import SETTINGS
from cloudnine.ep1_agent import DEMO_PROMPT, build_agent


def main() -> None:
    print(f"Model: {SETTINGS.model_id} | Region: {SETTINGS.region} | "
          f"Data: {SETTINGS.data_mode} | Docs: {SETTINGS.docs_mode}\n")
    agent = build_agent(callback_handler=PrintingCallbackHandler())
    agent(" ".join(sys.argv[1:]) or DEMO_PROMPT)
    print("\n\nDraft saved under out/quotes/. Open the Streamlit app to review and release.")


if __name__ == "__main__":
    main()
